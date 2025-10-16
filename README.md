# Crypto Trading Bot

A modular, extensible cryptocurrency trading bot written in Python 3.11 with FastAPI and Streamlit. Supports paper trading, basic live execution via ccxt, backtesting, risk management, and analytics.

## Quickstart

1. Create venv and install deps:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp .env.example .env
mkdir -p data
```

3. Run API (control plane):
```bash
uvicorn app.services.api.main:app --reload --host 0.0.0.0 --port 8000
```

4. Run UI:
```bash
streamlit run ui/streamlit_app.py
```

5. Backtest from CLI (example):
```bash
python -m app.services.backtest.engine --symbol BTC/USD:kraken --strategy rsi_mean_reversion --timeframe 1h --start 2023-01-01 --end 2023-06-01
```

## Notes
- Defaults to SQLite for local development; set `DB_URL` to Postgres for production.
- Paper mode requires no exchange keys. For live trading provide API keys in `.env`.
- Default symbols use Kraken (e.g., `BTC/USD:kraken`).
- This is not financial advice. Use at your own risk.
