from app.core.strategy.base import Strategy, StrategyContext, Signal
import pandas as pd


class BarFlip(Strategy):
	name = 'bar_flip'

	def required_lookback(self) -> int:
		return 1

	def initialize(self, context: StrategyContext) -> None:
		return

	def on_candle(self, context: StrategyContext) -> Signal:
		df: pd.DataFrame = context.history
		# Alternate each closed bar: even index -> BUY, odd -> SELL
		bar_index = len(df)
		if bar_index % 2 == 0:
			return Signal(action='BUY', confidence=0.5)
		return Signal(action='SELL', confidence=0.5)
