from app.core.strategy.base import Strategy, StrategyContext, Signal
import pandas as pd
import pandas_ta as ta


class EMACrossover(Strategy):
	name = 'ema_crossover'

	def required_lookback(self) -> int:
		fast = int(self._param('fast', 12))
		slow = int(self._param('slow', 26))
		return max(fast, slow) + 5

	def initialize(self, context: StrategyContext) -> None:
		return

	def on_candle(self, context: StrategyContext) -> Signal:
		df: pd.DataFrame = context.history.copy()
		fast = int(self._param('fast', 12))
		slow = int(self._param('slow', 26))
		df['ema_fast'] = ta.ema(df['close'], length=fast)
		df['ema_slow'] = ta.ema(df['close'], length=slow)
		if df[['ema_fast', 'ema_slow']].isna().any().any():
			return Signal(action='HOLD', confidence=0.0)
		if df['ema_fast'].iloc[-1] > df['ema_slow'].iloc[-1] and df['ema_fast'].iloc[-2] <= df['ema_slow'].iloc[-2]:
			return Signal(action='BUY', confidence=0.6)
		if df['ema_fast'].iloc[-1] < df['ema_slow'].iloc[-1] and df['ema_fast'].iloc[-2] >= df['ema_slow'].iloc[-2]:
			return Signal(action='SELL', confidence=0.6)
		return Signal(action='HOLD', confidence=0.0)

	def _param(self, key, default):
		return getattr(self, 'parameters', {}).get(key, default)
