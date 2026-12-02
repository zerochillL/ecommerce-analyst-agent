# Demo data

`retail.duckdb` (about 24 MB) is committed so Streamlit Community Cloud does not
need to download and parse the 43 MB Excel file at first run.

- Source: UCI Online Retail II, Chen (2012), CC BY 4.0, DOI 10.24432/C5CG6D.
- Rebuild from raw data:
  ```powershell
  python scripts/download_data.py
  python scripts/build_db.py --force
  ```
- The raw Excel and Parquet are gitignored; only this derived DuckDB is committed.
