import asyncio
from datetime import datetime, timezone
import uuid
from typing import Dict, List, Optional
import pandas as pd
import json
import re

from app.adapters.market_data.ccxt_adapter import MarketDataAdapter
from app.core.strategy.strategies.rsi import RSIMeanReversion
from app.core.strategy.strategies.ema_crossover import EMACrossover
from app.core.strategy.strategies.breakout import Breakout
from app.core.strategy.strategies.bar_flip import BarFlip
from app.core.strategy.base import StrategyContext
from app.core.risk.manager import RiskManager, RiskParams
from app.core.execution.order_router import OrderRouter
from app.infra.db import get_db_session
from app.infra import models as m


STRATEGIES = {
	'rsi_mean_reversion': RSIMeanReversion,
	'ema_crossover': EMACrossover,
	'breakout': Breakout,
	'bar_flip': BarFlip,
}

# Global active runner reference for simple control-plane queries
ACTIVE_RUNNER: Optional['StrategyRunner'] = None


def _parse_interval_seconds(timeframe: str) -> int:
	m = re.match(r'^(\d+)([smhd])$', timeframe)
	if not m:
		return 10
	value = int(m.group(1))
	unit = m.group(2)
	mult = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}[unit]
	sec = max(1, int(value * mult))
	return max(1, min(sec, 300))


def _map_timeframe_for_exchange(timeframe: str, exchange: str) -> str:
	# Many exchanges (e.g., Kraken) do not support sub-minute timeframes; fallback to 1m
	if timeframe.endswith('s'):
		return '1m'
	return timeframe


class StrategyRunner:
	def __init__(self, symbols: List[str], timeframe: str, strategy_name: str, mode: str = 'paper', starting_equity: float = 10000.0) -> None:
		self.symbols = symbols
		self.timeframe = timeframe
		self.strategy_name = strategy_name
		self.mode = mode
		self.starting_equity = float(starting_equity)
		self.cash_usd = float(starting_equity)
		self._stop = asyncio.Event()
		self.is_running: bool = False
		self._adapter_cache: Dict[str, MarketDataAdapter] = {}
		self._buffers: Dict[str, pd.DataFrame] = {}
		self._last_price: Dict[str, float] = {}
		self._positions: Dict[str, float] = {}
		self._router = OrderRouter(mode='paper' if mode != 'live' else 'live', exchange='kraken')
		self._risk = RiskManager(equity=self.cash_usd, params=RiskParams())
		self.total_deposits: float = 0.0

	async def start(self) -> None:
		self.is_running = True
		try:
			await self._ensure_db_symbols()
			tasks = [asyncio.create_task(self._run_symbol(symbol)) for symbol in self.symbols]
			await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
		finally:
			self.is_running = False

	def stop(self) -> None:
		self._stop.set()
		self.is_running = False

	def add_funds(self, amount: float) -> None:
		amt = max(0.0, float(amount))
		self.cash_usd += amt
		self.total_deposits += amt

	def get_portfolio(self) -> Dict[str, float]:
		invested = 0.0
		for sym, qty in self._positions.items():
			price = self._last_price.get(sym, 0.0)
			invested += max(qty, 0.0) * price
		equity = self.cash_usd + invested
		baseline = self.starting_equity + self.total_deposits
		profit = equity - baseline
		return {
			'starting_equity': round(self.starting_equity, 2),
			'cash': round(self.cash_usd, 2),
			'invested': round(invested, 2),
			'equity': round(equity, 2),
			'profit': round(profit, 2),
		}

	async def _run_symbol(self, symbol: str) -> None:
		exchange_id = symbol.split(':')[1] if ':' in symbol else 'kraken'
		adapter = self._adapter_cache.setdefault(exchange_id, MarketDataAdapter(exchange=exchange_id))
		interval_sec = _parse_interval_seconds(self.timeframe)
		fetch_tf = _map_timeframe_for_exchange(self.timeframe, exchange_id)

		def _on_candle(candle: dict):
			if self._stop.is_set():
				return
			asyncio.create_task(self._handle_candle(symbol, candle))

		await adapter.poll_candles(symbol, fetch_tf, _on_candle, interval_sec=interval_sec)

	async def _handle_candle(self, symbol: str, candle: dict) -> None:
		if self._stop.is_set():
			return
		df = self._buffers.get(symbol)
		new_row = {
			'time': pd.to_datetime(candle['opentime']),
			'open': candle['open'],
			'high': candle['high'],
			'low': candle['low'],
			'close': candle['close'],
			'volume': candle['volume'],
		}
		self._last_price[symbol] = float(candle['close'])
		if df is None:
			df = pd.DataFrame([new_row])
			self._buffers[symbol] = df
		else:
			# Append or replace last by time
			if not df.empty and df['time'].iloc[-1] == new_row['time']:
				df.iloc[-1] = list(new_row.values())
			else:
				self._buffers[symbol] = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
			df = self._buffers[symbol]

		# Require sufficient history
		klass = STRATEGIES[self.strategy_name]
		strategy = klass()
		lookback = strategy.required_lookback()
		if len(df) < lookback:
			return
		ctx = StrategyContext(symbol=symbol, timeframe=self.timeframe, history=df.copy(), parameters={}, state={})
		signal = strategy.on_candle(ctx)
		price = float(df['close'].iloc[-1])
		qty_held = self._positions.get(symbol, 0.0)

		# Persist decision (including HOLD)
		with get_db_session() as s:
			parts = symbol.split(':')
			ccxt_symbol = parts[0]
			exch = parts[1] if len(parts) > 1 else 'kraken'
			ex = s.query(m.Exchange).filter_by(name=exch).one()
			sym_row = s.query(m.Symbol).filter_by(exchange_id=ex.id, symbol=symbol).one()
			s.add(m.Signal(
				strategy=self.strategy_name,
				symbol_id=sym_row.id,
				action=signal.action,
				confidence=float(getattr(signal, 'confidence', 0.0) or 0.0),
				meta=json.dumps({'timeframe': self.timeframe}),
			))

		# Update risk equity snapshot before sizing
		self._risk.equity = self.cash_usd + (qty_held * price)

		if signal.action == 'BUY' and qty_held <= 0 and self.cash_usd > 0:
			qty = self._risk.size_position(price)
			qty = max(qty, 0.0)
			cost = qty * price
			if cost > self.cash_usd:
				qty = self.cash_usd / max(price, 1e-9)
				cost = qty * price
			if qty > 0:
				await self._execute_order(symbol, 'BUY', price, qty)
				self._positions[symbol] = qty
				self.cash_usd -= cost
		elif signal.action == 'SELL' and qty_held > 0:
			qty = qty_held
			recv = qty * price
			await self._execute_order(symbol, 'SELL', price, qty)
			self._positions[symbol] = 0.0
			self.cash_usd += recv

	async def _ensure_db_symbols(self) -> None:
		with get_db_session() as s:
			ex_cache: Dict[str, int] = {}
			for sym in self.symbols:
				parts = sym.split(':')
				ccxt_symbol = parts[0]
				exch = parts[1] if len(parts) > 1 else 'binance'
				ex = s.query(m.Exchange).filter_by(name=exch).one_or_none()
				if not ex:
					ex = m.Exchange(name=exch)
					s.add(ex)
					s.flush()
				ex_cache[exch] = ex.id
				base, quote = ccxt_symbol.split('/')
				existing = s.query(m.Symbol).filter_by(exchange_id=ex.id, symbol=sym).one_or_none()
				if not existing:
					s.add(m.Symbol(exchange_id=ex.id, base=base, quote=quote, symbol=sym, active=True))

	async def _execute_order(self, symbol: str, side: str, price: float, quantity: float) -> None:
		client_order_id = f"cid-{uuid.uuid4().hex[:12]}"
		result = self._router.place_order(symbol=symbol, side=side, order_type='market', quantity=quantity, price=price, client_order_id=client_order_id)
		with get_db_session() as s:
			# Fetch symbol id
			parts = symbol.split(':')
			ccxt_symbol = parts[0]
			exch = parts[1] if len(parts) > 1 else 'binance'
			ex = s.query(m.Exchange).filter_by(name=exch).one()
			sym_row = s.query(m.Symbol).filter_by(exchange_id=ex.id, symbol=symbol).one()
			order = m.Order(
				client_order_id=client_order_id,
				symbol_id=sym_row.id,
				strategy=self.strategy_name,
				side=side,
				order_type='market',
				price=price,
				quantity=quantity,
				status='filled' if result.get('status') == 'filled' else 'placed',
				exchange_order_id=result.get('id'),
			)
			s.add(order)
			s.flush()
			fill = m.OrderFill(
				order_id=order.id,
				price=float(result.get('price') or price),
				quantity=float(result.get('amount') or quantity),
				fee=0.0,
			)
			s.add(fill)
