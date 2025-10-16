import time
import uuid
from typing import Optional, Dict, Any
from datetime import datetime, timezone

try:
	import ccxt
except Exception:  # pragma: no cover
	ccxt = None


class OrderRouter:
	def __init__(self, mode: str = 'paper', exchange: Optional[str] = None, api_key: Optional[str] = None, api_secret: Optional[str] = None):
		self.mode = mode
		self.exchange_id = exchange or 'kraken'
		self.client = None
		if mode == 'live' and ccxt and self.exchange_id:
			klass = getattr(ccxt, self.exchange_id)
			self.client = klass({'apiKey': api_key or '', 'secret': api_secret or '', 'enableRateLimit': True})
			if hasattr(self.client, 'set_sandbox_mode'):
				self.client.set_sandbox_mode(True)
		self.paper_positions: Dict[str, Dict[str, float]] = {}

	def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: Optional[float] = None, params: Optional[Dict[str, Any]] = None, client_order_id: Optional[str] = None) -> Dict[str, Any]:
		client_order_id = client_order_id or f"cid-{uuid.uuid4().hex[:12]}"
		if self.mode == 'paper' or not self.client:
			# Simulate immediate fill
			fill_price = price if order_type == 'limit' and price else price or self._get_last_price(symbol)
			result = {
				'clientOrderId': client_order_id,
				'id': f'paper-{uuid.uuid4().hex[:10]}',
				'status': 'filled',
				'price': float(fill_price),
				'amount': float(quantity),
				'timestamp': int(time.time() * 1000),
			}
			self._update_paper_positions(symbol, side, float(fill_price), float(quantity))
			return result
		# live via ccxt
		order_fn = self.client.create_order if order_type in ('market', 'limit') else self.client.create_order
		kwargs = {
			'symbol': symbol.split(':')[0],
			'type': order_type,
			'side': side.lower(),
			'amount': quantity,
			'params': {'clientOrderId': client_order_id, **(params or {})}
		}
		if order_type == 'limit' and price is not None:
			kwargs['price'] = price
		return order_fn(**kwargs)

	def _get_last_price(self, symbol: str) -> float:
		# In paper mode without a price feed, fallback to price=1.0
		return 1.0

	def _update_paper_positions(self, symbol: str, side: str, price: float, qty: float) -> None:
		pos = self.paper_positions.setdefault(symbol, {'qty': 0.0, 'avg_price': 0.0})
		if side == 'BUY':
			total_cost = pos['avg_price'] * pos['qty'] + price * qty
			pos['qty'] += qty
			pos['avg_price'] = 0.0 if pos['qty'] == 0 else total_cost / pos['qty']
		else:
			pos['qty'] -= qty
			if pos['qty'] <= 0:
				pos['avg_price'] = 0.0
