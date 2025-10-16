from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
from datetime import datetime


@dataclass
class StrategyContext:
	symbol: str
	timeframe: str
	history: 'pandas.DataFrame'  # type: ignore
	parameters: Dict[str, Any]
	state: Dict[str, Any]


@dataclass
class Signal:
	action: str  # BUY/SELL/HOLD
	confidence: float = 0.0
	target_position: Optional[float] = None
	metadata: Dict[str, Any] = None


class Strategy(ABC):
	name: str

	@abstractmethod
	def required_lookback(self) -> int:
		...

	@abstractmethod
	def initialize(self, context: StrategyContext) -> None:
		...

	@abstractmethod
	def on_candle(self, context: StrategyContext) -> Signal:
		...

	def on_order_fill(self, event: Dict[str, Any], context: StrategyContext) -> None:
		return

	def shutdown(self, context: StrategyContext) -> None:
		return
