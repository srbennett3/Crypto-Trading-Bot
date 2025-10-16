from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class RiskParams:
	position_sizing: str = 'fixed_fraction'
	fraction_of_equity: float = 0.02
	stop_loss_pct: float = 0.01
	take_profit_pct: float = 0.02
	trailing_stop_pct: Optional[float] = None
	max_exposure_pct: float = 1.0


class RiskManager:
	def __init__(self, equity: float, params: Optional[RiskParams] = None) -> None:
		self.equity = equity
		self.params = params or RiskParams()

	def size_position(self, price: float) -> float:
		if self.params.position_sizing == 'fixed_fraction':
			capital = self.equity * self.params.fraction_of_equity
			quantity = max(capital / max(price, 1e-9), 0.0)
			return quantity
		return 0.0

	def stops(self, entry_price: float, side: str) -> Dict[str, Any]:
		sl = None
		tp = None
		if side == 'BUY':
			sl = entry_price * (1 - self.params.stop_loss_pct)
			tp = entry_price * (1 + self.params.take_profit_pct)
		else:
			sl = entry_price * (1 + self.params.stop_loss_pct)
			tp = entry_price * (1 - self.params.take_profit_pct)
		return {'stop_loss': sl, 'take_profit': tp, 'trailing': self.params.trailing_stop_pct}
