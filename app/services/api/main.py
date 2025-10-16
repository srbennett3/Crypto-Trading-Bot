import asyncio
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timedelta

from app.config.settings import get_settings
from app.services.api.runner import StrategyRunner, ACTIVE_RUNNER
from app.infra.db import get_db_session
from app.infra import models as m

try:
	import ccxt
except Exception:  # pragma: no cover
	ccxt = None

app = FastAPI(title='Crypto Trading Bot API')
settings = get_settings()


class RunRequest(BaseModel):
	mode: str = 'paper'
	symbols: List[str] = []
	timeframe: str = '1m'
	strategy: str = 'rsi_mean_reversion'
	starting_equity: float = 10000.0


@app.get('/health')
async def health():
	return {'status': 'ok', 'time': datetime.utcnow().isoformat() + 'Z', 'running': bool(ACTIVE_RUNNER and ACTIVE_RUNNER.is_running)}


@app.post('/run')
async def run(req: RunRequest):
	global ACTIVE_RUNNER
	if ACTIVE_RUNNER is not None and ACTIVE_RUNNER.is_running:
		return {'status': 'already_running'}
	symbols = req.symbols or settings.default_symbols
	ACTIVE_RUNNER = StrategyRunner(symbols=symbols, timeframe=req.timeframe, strategy_name=req.strategy, mode=req.mode, starting_equity=req.starting_equity)
	# Launch long-lived background task without blocking request lifecycle
	asyncio.create_task(ACTIVE_RUNNER.start())
	return {'status': 'started', 'mode': req.mode, 'symbols': symbols, 'timeframe': req.timeframe, 'strategy': req.strategy, 'starting_equity': req.starting_equity}


@app.post('/stop')
async def stop():
	global ACTIVE_RUNNER
	if ACTIVE_RUNNER is not None and ACTIVE_RUNNER.is_running:
		ACTIVE_RUNNER.stop()
		return {'status': 'stopping'}
	return {'status': 'idle'}


class FillsResponse(BaseModel):
	order_id: int
	symbol: str
	side: str
	price: float
	quantity: float
	fill_time: str
	strategy: str


@app.get('/fills', response_model=List[FillsResponse])
async def get_fills(limit: int = 20):
	with get_db_session() as s:
		rows = (
			s.query(m.OrderFill, m.Order, m.Symbol)
			.join(m.Order, m.OrderFill.order_id == m.Order.id)
			.join(m.Symbol, m.Order.symbol_id == m.Symbol.id)
			.order_by(m.OrderFill.id.desc())
			.limit(limit)
			.all()
		)
		resp: List[FillsResponse] = []
		for fill, order, sym in rows:
			resp.append(FillsResponse(
				order_id=order.id,
				symbol=sym.symbol,
				side=order.side,
				price=fill.price,
				quantity=fill.quantity,
				fill_time=fill.fill_time.isoformat() if fill.fill_time else datetime.utcnow().isoformat(),
				strategy=order.strategy,
			))
		return resp


class BacktestRequest(BaseModel):
	symbol: str
	strategy: str
	timeframe: str = '1h'
	start: str
	end: str


@app.post('/backtest')
async def backtest(req: BacktestRequest):
	# Stub: This would call the backtest engine and return metrics
	return {'status': 'queued', 'params': req.dict()}


@app.get('/portfolio')
async def portfolio() -> Dict[str, float]:
	if ACTIVE_RUNNER is None:
		return {'starting_equity': 0.0, 'cash': 0.0, 'invested': 0.0, 'equity': 0.0, 'profit': 0.0}
	return ACTIVE_RUNNER.get_portfolio()


class DecisionResponse(BaseModel):
	strategy: str
	symbol: str
	action: str
	confidence: float
	timestamp: str


@app.get('/decisions', response_model=List[DecisionResponse])
async def decisions(limit: int = 50):
	with get_db_session() as s:
		rows = (
			s.query(m.Signal, m.Symbol)
			.join(m.Symbol, m.Signal.symbol_id == m.Symbol.id)
			.order_by(m.Signal.id.desc())
			.limit(limit)
			.all()
		)
		resp: List[DecisionResponse] = []
		for sig, sym in rows:
			resp.append(DecisionResponse(
				strategy=sig.strategy,
				symbol=sym.symbol,
				action=sig.action,
				confidence=sig.confidence or 0.0,
				timestamp=sig.time.isoformat() if sig.time else datetime.utcnow().isoformat(),
			))
		return resp


@app.get('/prices')
async def prices() -> Dict[str, float]:
	# Prefer live cache from runner
	if ACTIVE_RUNNER is not None and getattr(ACTIVE_RUNNER, '_last_price', {}):
		return {k: float(v) for k, v in ACTIVE_RUNNER._last_price.items()}
	# Fallback: direct fetch via ccxt for active or default symbols
	if ccxt is None:
		return {}
	symbols = ACTIVE_RUNNER.symbols if ACTIVE_RUNNER is not None else settings.default_symbols
	out: Dict[str, float] = {}
	for sym in symbols:
		parts = sym.split(':')
		ccxt_symbol = parts[0]
		exch = parts[1] if len(parts) > 1 else 'kraken'
		try:
			klass = getattr(ccxt, exch)
			ex = klass({'enableRateLimit': True})
			t = ex.fetch_ticker(ccxt_symbol)
			price = float(t.get('last') or t.get('close') or 0.0)
			if price:
				out[sym] = price
		except Exception:
			continue
	return out


class AddFundsRequest(BaseModel):
	amount: float


@app.post('/add_funds')
async def add_funds(req: AddFundsRequest) -> Dict[str, float]:
	if ACTIVE_RUNNER is None:
		return {'starting_equity': 0.0, 'cash': 0.0, 'invested': 0.0, 'equity': 0.0, 'profit': 0.0}
	ACTIVE_RUNNER.add_funds(req.amount)
	return ACTIVE_RUNNER.get_portfolio()
