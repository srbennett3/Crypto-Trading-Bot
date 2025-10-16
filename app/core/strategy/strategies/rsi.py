from app.core.strategy.base import Strategy, StrategyContext, Signal
import pandas as pd
import pandas_ta as ta


class RSIMeanReversion(Strategy):
	name = 'rsi_mean_reversion'

	def required_lookback(self) -> int:
		return int(self._param('rsi_period', 14)) + 5

	def initialize(self, context: StrategyContext) -> None:
		return

	def on_candle(self, context: StrategyContext) -> Signal:
		df: pd.DataFrame = context.history.copy()
		period = int(self._param('rsi_period', 14))
		buy_th = float(self._param('rsi_buy_threshold', 30))
		sell_th = float(self._param('rsi_sell_threshold', 70))
		df['rsi'] = ta.rsi(df['close'], length=period)
		rsi = df['rsi'].iloc[-1]
		if pd.isna(rsi):
			return Signal(action='HOLD', confidence=0.0)
		if rsi < buy_th:
			return Signal(action='BUY', confidence=(buy_th - rsi) / buy_th)
		if rsi > sell_th:
			return Signal(action='SELL', confidence=(rsi - sell_th) / (100 - sell_th))
		return Signal(action='HOLD', confidence=0.0)

	def _param(self, key, default):
		return getattr(self, 'parameters', {}).get(key, default)
