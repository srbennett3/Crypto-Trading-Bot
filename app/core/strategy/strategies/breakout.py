from app.core.strategy.base import Strategy, StrategyContext, Signal
import pandas as pd


class Breakout(Strategy):
	name = 'breakout'

	def required_lookback(self) -> int:
		return int(self._param('lookback', 20)) + 2

	def initialize(self, context: StrategyContext) -> None:
		return

	def on_candle(self, context: StrategyContext) -> Signal:
		df: pd.DataFrame = context.history.copy()
		lb = int(self._param('lookback', 20))
		high_n = df['high'].rolling(lb).max().iloc[-2]
		low_n = df['low'].rolling(lb).min().iloc[-2]
		close = df['close'].iloc[-1]
		if pd.isna(high_n) or pd.isna(low_n):
			return Signal(action='HOLD', confidence=0.0)
		if close > high_n:
			return Signal(action='BUY', confidence=0.7)
		if close < low_n:
			return Signal(action='SELL', confidence=0.7)
		return Signal(action='HOLD', confidence=0.0)

	def _param(self, key, default):
		return getattr(self, 'parameters', {}).get(key, default)
