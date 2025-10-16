### 1. Overview and Assumptions

- Spot assets initially; derivatives can be added via adapter extensions.
- Order types: market, limit; stop/take-profit are client-side in MVP and can be mapped to exchange-native when supported.
- Exchanges: Binance, Coinbase Advanced, Kraken via ccxt; historical via exchange REST (ccxt). UTC timestamps (ISO 8601 with milliseconds where applicable).

Requirements:
1) Support spot trading on major exchanges via ccxt.
2) Use UTC timestamps, ISO 8601 serialization.
3) Provide paper mode by default; live mode with API keys.

### 2. High-Level Architecture

```mermaid
flowchart LR
	A[Market Data Adapter] --> B[Feature/Indicators]
	B --> C[Strategy Engine]
	C --> D[Risk Manager]
	D --> E[Order Router]
	E --> F[Exchange Adapter]
	E --> G[Execution Monitor]
	F --> H[(DB)]
	G --> H
	C --> I[Signals -> Alerts]
	H --> J[Analytics]
	J --> K[Dashboard/UI]
```

Requirements:
1) Event topics: market.ticks, market.candles, signals.generated, risk.approved, orders.requested, orders.placed, orders.filled, orders.rejected, positions.updated, alerts.created, analytics.updated.
2) Async boundaries at data ingestion and order placement.
3) At-least-once with idempotent consumers using clientOrderId.

### 3. Component Specifications

- Market Data Service: ccxt REST polling, candle aggregation; symbol normalization `BASE/QUOTE:exchange`.
- Feature Service: indicators via pandas-ta; rolling windows.
- Strategy Engine: pluggable strategies with lifecycle hooks.
- Risk Manager: position sizing and stops.
- Order Router: paper and live via ccxt with idempotency.
- Execution Monitor: tracks order fills (MVP: immediate fill in paper).
- Portfolio Service: simple in-memory for paper; DB persisted positions.
- Backtest Engine: event-driven loop over historical OHLCV.
- Analytics Service: compute PnL, win rate; extend with Sharpe/Sortino.
- Notification Service: Slack webhook.
- API Gateway: FastAPI for control.
- Persistence Layer: SQLAlchemy ORM; SQLite default; Postgres recommended for prod.

Requirements:
1) Define clear interfaces for adapters and services.
2) Provide configuration per strategy and risk.
3) Ensure thread-safe/order-safe operations.

### 4. Data Sources and APIs

- ccxt for exchanges: `fetch_ohlcv(symbol, timeframe, since, limit)`. Rate limits via enableRateLimit.
- Reconnect/backoff handled by ccxt; additional retry policies added where necessary.

Requirements:
1) Normalize symbols with `BASE/QUOTE:exchange`.
2) Candle builder retains last candle and publishes updates.

### 5. Strategy Framework and Configuration

- Interface with hooks: initialize, on_candle, on_tick (future), on_order_fill, shutdown.
- Strategies declare lookback and parameters.

Example YAML:
```yaml
strategy:
  name: rsi_mean_reversion
  parameters:
    rsi_period: 14
    rsi_buy_threshold: 30
    rsi_sell_threshold: 70
    base_timeframe: 1m
risk:
  position_sizing: fixed_fraction
  fraction_of_equity: 0.02
  stop_loss_pct: 0.01
  take_profit_pct: 0.02
  trailing_stop_pct: 0.015
execution:
  order_type: limit
  time_in_force: GTC
  slippage_bps: 2
symbols:
  - BTC/USDT:binance
mode: paper
```

Requirements:
1) Provide strategy registry and validation.

### 6. Order Execution and Error Handling

- `place_order(symbol, side, type, size, price?, params) -> Order`
- Live via ccxt with `clientOrderId`.
- Retries: exponential backoff (100ms base, 5 attempts, jitter 0-100ms). Circuit breaker after consecutive 10 failures.

Requirements:
1) Idempotency: clientOrderId used across all writes.
2) Reconcile orders periodically from exchange in live mode.

### 7. Risk Management Design

- Fixed-fraction sizing; stop-loss/take-profit/trailing optional.

Requirements:
1) Gate orders exceeding max exposure.
2) Enforce daily loss limit (extend in future).

### 8. Data Storage and Schemas

- See ORM in `app/infra/models.py`.

Requirements:
1) Unique constraints on candles and positions.
2) Indexes for query performance.

### 9. Real-Time Alerts and Notifications

- Slack webhook for signals and fills.

Requirements:
1) Throttle duplicate alerts within 60 seconds (future enhancement).

### 10. Backtesting and Simulation

- Event-driven loop over OHLCV with strategy evaluation at each bar close.
- Outputs equity and trade list; metrics computed by analytics service.

Requirements:
1) Deterministic runs using fixed parameters and datasets.

### 11. Performance Analytics and Metrics

- Metrics: PnL, return, win rate; extend to Sharpe/Sortino.

Requirements:
1) Store metrics snapshots for dashboards (future).

### 12. User Interface and UX Considerations

- Streamlit control panel for run params and health.

Requirements:
1) WebSocket charts future; current uses polling via API.

### 13. Security, Compliance, and Secrets Management

- Secrets via env variables; never commit keys.

Requirements:
1) Paper mode default; explicit opt-in for live mode.

### 14. Deployment, Observability, and Operations

- Dockerizable; logs to stdout; health endpoint.

Requirements:
1) Configured via `.env` and environment.

### 15. Testing Strategy and Test Harnesses

- Unit tests for strategies and adapters; integration with paper mode.

Requirements:
1) Mocks for ccxt client.

### 16. Extensibility and Plugin Architecture

- Registry for strategies and adapters.

Requirements:
1) New strategy by subclassing base and registering name.

### 17. Detailed Implementation Plan and Directory Structure

```
/app
  /adapters
    /exchanges
    /market_data
  /core
    /events
    /models
    /risk
    /strategy
    /execution
    /portfolio
  /services
    /backtest
    /analytics
    /notifications
    /api
  /infra
    /db
/ui
/config
```

Steps:
1) Config, DB, models.
2) Strategies and adapters.
3) Router and risk.
4) Backtest and API.
5) UI and notifications.

### 18. Configuration Schemas (JSON/YAML) and Validation

- Use Pydantic models; YAML parsed and validated (future enhancement).

Requirements:
1) Validate strategy parameters and timeframes.

### 19. Edge Cases, Failure Modes, and Recovery

- Exchange rate limits, downtime, network errors handled with retries.

Requirements:
1) Restartable tasks without data corruption.

### 20. Acceptance Criteria and Definition of Done

- Real-time data polling, signal generation, paper trade order creation, backtest metrics, UI controls working.

Requirements:
1) Health endpoint returns OK.
2) Streamlit can start a run and receive a response.
3) Backtest CLI prints results.
