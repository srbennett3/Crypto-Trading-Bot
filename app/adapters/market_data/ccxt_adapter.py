import asyncio
from datetime import datetime, timezone
from typing import Callable, List, Optional

try:
	import ccxt
except Exception:  # pragma: no cover
	ccxt = None


class MarketDataAdapter:
	def __init__(self, exchange: str = 'kraken') -> None:
		assert ccxt is not None, 'ccxt is required for MarketDataAdapter'
		klass = getattr(ccxt, exchange)
		self.client = klass({'enableRateLimit': True})

	async def get_historical_ohlcv(self, symbol: str, timeframe: str, since_ms: Optional[int] = None, limit: int = 1000) -> List[List[float]]:
		symbol_ccxt = symbol.split(':')[0]
		return self.client.fetch_ohlcv(symbol_ccxt, timeframe=timeframe, since=since_ms, limit=limit)

	async def poll_candles(self, symbol: str, timeframe: str, callback: Callable[[dict], None], interval_sec: int = 10) -> None:
		while True:
			data = await asyncio.get_event_loop().run_in_executor(None, self.client.fetch_ohlcv, symbol.split(':')[0], timeframe, None, 2)
			if data:
				# Only latest candle
				ts, o, h, l, c, v = data[-1]
				callback({
					'symbol': symbol,
					'timeframe': timeframe,
					'opentime': datetime.fromtimestamp(ts / 1000, tz=timezone.utc),
					'open': o, 'high': h, 'low': l, 'close': c, 'volume': v
				})
			await asyncio.sleep(interval_sec)
