# Deploy

## Option 1: Streamlit Community Cloud

1. Push the repo to GitHub.
2. Open https://share.streamlit.io and sign in with GitHub.
3. Click **New app** → **Deploy a public app from GitHub**.
4. Fill in:
   - Repository: `zerochillL/ecommerce-analyst-agent`
   - Branch: `main`
   - Main file path: `ui/streamlit_app.py`
5. Open **Advanced settings**:
   - Python version: `3.12`
   - Secrets:
     ```toml
     OPENAI_API_KEY = "sk-..."
     OPENAI_BASE_URL = "https://api.deepseek.com/v1"
     OPENAI_MODEL = "deepseek-chat"
     ```
6. Click **Deploy**.

The demo ships a 24 MB `data/retail.duckdb`, so the app should start without
building from Excel. If the file is missing (for example after a fork that
removes it), the app shows a **“下载并构建数据”** button; click it once and wait
1–3 minutes.

Notes:

- Streamlit Community Cloud containers are ephemeral. After a restart, the
  data button may appear again; this is expected for the free tier.
- Do not commit `.env` or `data/retail.duckdb`.
- If the app sleeps, the first request can take a few seconds.

## Option 2: Docker

```powershell
docker build -t ecommerce-agent .
docker run --rm -p 8501:8501 --env-file .env ecommerce-agent
```

Open http://localhost:8501.

The Dockerfile downloads the UCI dataset and builds DuckDB at image build time,
so the container does not need the data button.

## Screenshot / GIF

The demo is a local Streamlit page. A clean screenshot can be captured with
`Win + Shift + S`, saved as `docs/demo.png`, and referenced from the README.

Do not include API keys, `.env`, or the full 43MB dataset in screenshots.
