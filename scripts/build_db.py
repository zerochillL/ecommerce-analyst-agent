r"""Build the e-commerce DuckDB from the UCI Online Retail II Excel file.

Run from the project root:
    .\.venv\Scripts\python.exe scripts\build_db.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "online_retail_II.xlsx"
PARQUET = ROOT / "data" / "online_retail_II.parquet"
DB = ROOT / "data" / "retail.duckdb"
REPORT = ROOT / "reports" / "profile.md"


def load_transactions() -> pd.DataFrame:
    if not RAW.exists():
        raise FileNotFoundError(f"Raw file not found: {RAW}")

    sheets = pd.read_excel(RAW, sheet_name=None)
    frames: list[pd.DataFrame] = []
    for sheet_name, frame in sheets.items():
        frame = frame.copy()
        frame["source_sheet"] = sheet_name
        frames.append(frame)

    df = pd.concat(frames, ignore_index=True)
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(
        columns={
            # UCI's current Excel export uses "Invoice" and "Price".
            "invoice": "invoice_no",
            "price": "unit_price",
            # Keep the older spellings too, in case the file changes back.
            "invoiceno": "invoice_no",
            "stockcode": "stock_code",
            "invoicedate": "invoice_date",
            "unitprice": "unit_price",
        }
    )

    required = {
        "invoice_no",
        "stock_code",
        "description",
        "quantity",
        "invoice_date",
        "unit_price",
        "customer_id",
        "country",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}; got {sorted(df.columns)}")

    df["invoice_no"] = df["invoice_no"].astype(str)
    df["stock_code"] = df["stock_code"].astype(str)
    df["description"] = df["description"].astype("string")
    df["country"] = df["country"].astype("string")
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce").astype("Int64")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype("int64")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)

    df["revenue"] = df["quantity"] * df["unit_price"]
    df["is_cancellation"] = df["invoice_no"].str.startswith("C", na=False)
    df["is_return"] = df["quantity"] < 0
    df["is_missing_customer"] = df["customer_id"].isna()
    return df


def load_dataframe(force: bool = False) -> pd.DataFrame:
    """Use the cached parquet unless a rebuild from Excel is requested."""
    PARQUET.parent.mkdir(parents=True, exist_ok=True)
    if PARQUET.exists() and not force:
        print(f"Loading cached parquet {PARQUET} ...")
        return pd.read_parquet(PARQUET)

    print(f"Reading {RAW} ...")
    df = load_transactions()
    print(f"Saving parquet {PARQUET} ...")
    df.to_parquet(PARQUET, index=False)
    return df


def build_db(df: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    if DB.exists():
        DB.unlink()

    con = duckdb.connect(str(DB))
    con.register("df_view", df)
    con.execute("CREATE TABLE transactions AS SELECT * FROM df_view")
    con.unregister("df_view")
    con.execute(
        """
        CREATE OR REPLACE VIEW sales AS
        SELECT *
        FROM transactions
        WHERE NOT is_cancellation AND quantity > 0 AND unit_price > 0
        """
    )
    con.execute("CREATE INDEX idx_transactions_date ON transactions(invoice_date)")
    con.execute("CREATE INDEX idx_transactions_customer ON transactions(customer_id)")
    return con


def write_profile(con: duckdb.DuckDBPyConnection) -> str:
    def one(sql: str):
        # DuckDB 2.x Relation objects no longer expose fetchone().
        return con.sql(sql).fetchall()[0][0]

    rows = one("SELECT count(*) FROM transactions")
    date_min, date_max = con.sql(
        "SELECT min(invoice_date), max(invoice_date) FROM transactions"
    ).fetchall()[0]
    invoices = one("SELECT count(DISTINCT invoice_no) FROM transactions")
    customers = one("SELECT count(DISTINCT customer_id) FROM transactions")
    stock_codes = one("SELECT count(DISTINCT stock_code) FROM transactions")
    missing_pct = one(
        "SELECT avg(CASE WHEN is_missing_customer THEN 1 ELSE 0 END) * 100 FROM transactions"
    )
    cancel_pct = one(
        "SELECT avg(CASE WHEN is_cancellation THEN 1 ELSE 0 END) * 100 FROM transactions"
    )
    return_pct = one(
        "SELECT avg(CASE WHEN is_return THEN 1 ELSE 0 END) * 100 FROM transactions"
    )
    positive_sales = one(
        """
        SELECT sum(revenue)
        FROM transactions
        WHERE NOT is_cancellation AND quantity > 0 AND unit_price > 0
        """
    )
    cancellation_amount = one(
        "SELECT sum(revenue) FROM transactions WHERE is_cancellation"
    )
    return_amount = one(
        "SELECT sum(revenue) FROM transactions WHERE is_return AND NOT is_cancellation"
    )
    net_revenue = one("SELECT sum(revenue) FROM transactions")
    zero_price_pct = one(
        "SELECT avg(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) * 100 FROM transactions"
    )

    top_countries = con.sql(
        """
        SELECT country, count(*) AS rows, round(sum(revenue), 2) AS revenue
        FROM transactions
        GROUP BY country
        ORDER BY revenue DESC
        NULLS LAST
        LIMIT 10
        """
    ).fetchall()

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Online Retail II - Data Profile",
        "",
        "## Overview",
        "",
        f"- Rows: **{rows:,}**",
        f"- Date range: **{date_min}** to **{date_max}**",
        f"- Distinct invoices: **{invoices:,}**",
        f"- Distinct customers: **{customers:,}**",
        f"- Distinct stock codes: **{stock_codes:,}**",
        "",
        "## Data quality",
        "",
        f"- Missing customer_id: **{missing_pct:.2f}%**",
        f"- Cancellation invoices (invoice_no starts with C): **{cancel_pct:.2f}%**",
        f"- Return rows (quantity < 0): **{return_pct:.2f}%**",
        f"- Zero or negative unit price: **{zero_price_pct:.2f}%**",
        "",
        "## Revenue",
        "",
        f"- Positive sales (exclude cancellations/returns/zero price): **{positive_sales:,.2f}**",
        f"- Cancellation amount: **{cancellation_amount:,.2f}**",
        f"- Return amount (excluding cancellations): **{return_amount:,.2f}**",
        f"- Net revenue (all rows, including negative adjustments): **{net_revenue:,.2f}**",
        "",
        "## Top countries by revenue",
        "",
        "| Country | Rows | Revenue |",
        "|---|---:|---:|",
    ]
    for country, count, revenue in top_countries:
        lines.append(f"| {country} | {count:,} | {revenue:,.2f} |")

    lines += [
        "",
        "## Notes for analysis",
        "",
        "- `revenue = quantity * unit_price` is the raw line amount, not net revenue.",
        "- Cancellations and returns should be excluded or handled explicitly.",
        "- Missing `customer_id` rows cannot be used for customer-level analysis.",
        "- The two source sheets cover 2009-2010 and 2010-2011.",
        "",
    ]
    report = "\n".join(lines)
    REPORT.write_text(report, encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-read the 43MB Excel file instead of the cached parquet",
    )
    args = parser.parse_args()

    df = load_dataframe(force=args.force)
    print(f"Loaded {len(df):,} rows, {len(df.columns)} columns")

    print("Writing DuckDB ...")
    con = build_db(df)

    print("Building profile ...")
    report = write_profile(con)
    con.close()

    print(f"Done. DB: {DB}")
    print(f"Profile: {REPORT}")
    print()
    print(report)


if __name__ == "__main__":
    main()
