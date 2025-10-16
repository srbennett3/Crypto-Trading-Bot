import argparse
from datetime import datetime, timezone
import pandas as pd
import numpy as np

try:
	import ccxt
except Exception:  # pragma: no cover
	ccxt = None

from app.core.strategy.strategies.rsi import RSIMeanReversion
from app.core.strategy.strategies.ema_crossover import EMACrossover
from app.core.strategy.strategies.breakout import Breakout
from app.core.strategy.base import StrategyContext


STRATEGIES = {
	'rsi_mean_reversion': RSIMeanReversion,
	'ema_crossover': EMACrossover,
	'breakout': Breakout,
}


def fetch_ohlcv(symbol: str, timeframe: str, start: str, end: str):
	assert ccxt is not None, 'ccxt required for backtesting'
	# Default to Kraken if no exchange suffix
	parts = symbol.split(':')
	ccxt_symbol = parts[0]
	exchange = parts[1] if len(parts) > 1 else 'kraken'
	ex = getattr(ccxt, exchange)({'enableRateLimit': True})
	ms_start = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp() * 1000)
	ms_end = int(datetime.fromisoformat(end).replace(tzinfo=timezone.utc).timestamp() * 1000)
	rows = []
	cursor = ms_start
	while cursor < ms_end:
		batch = ex.fetch_ohlcv(ccxt_symbol, timeframe=timeframe, since=cursor, limit=1000)
		if not batch:
			break
		rows.extend(batch)
		cursor = batch[-1][0] + 1
		if len(batch) < 1000:
			break
	df = pd.DataFrame(rows, columns=['time', 'open', 'high', 'low', 'close', 'volume'])
	df['time'] = pd.to_datetime(df['time'], unit='ms', utc=True)
	return df


def simulate(df: pd.DataFrame, strategy_name: str) -> dict:
	klass = STRATEGIES[strategy_name]
	strategy = klass()
	cash = 10000.0
	position_qty = 0.0
	entry_price = 0.0
	trades = []
	params = {}
	for i in range(strategy.required_lookback(), len(df)):
		window = df.iloc[: i + 1].copy()
		ctx = StrategyContext(symbol='DOGE/USD:kraken', timeframe='1h', history=window, parameters=params, state={})
		signal = strategy.on_candle(ctx)
		price = window['close'].iloc[-1]
		if signal.action == 'BUY' and cash > 0:
			position_qty = cash / price
			entry_price = price
			cash = 0.0
			trades.append({'time': window['time'].iloc[-1], 'side': 'BUY', 'price': price})
		elif signal.action == 'SELL' and position_qty > 0:
			cash = position_qty * price
			trades.append({'time': window['time'].iloc[-1], 'side': 'SELL', 'price': price})
			position_qty = 0.0
			entry_price = 0.0
		equity = cash + position_qty * price
	
	final_price = df['close'].iloc[-1]
	final_equity = cash + position_qty * final_price
	ret = final_equity / 10000.0 - 1.0
	return {'initial_equity': 10000.0, 'final_equity': final_equity, 'return': ret, 'trades': trades}


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--symbol', required=True)
	parser.add_argument('--strategy', required=True, choices=list(STRATEGIES.keys()))
	parser.add_argument('--timeframe', default='1h')
	parser.add_argument('--start', required=True)
	parser.add_argument('--end', required=True)
	args = parser.parse_args()

	df = fetch_ohlcv(args.symbol, args.timeframe, args.start, args.end)
	result = simulate(df, args.strategy)
	print(result)


if __name__ == '__main__':
	main()
