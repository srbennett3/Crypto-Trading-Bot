from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

ISO8601 = '%Y-%m-%dT%H:%M:%S.%fZ'


class Topic(str, Enum):
	MARKET_TICKS = 'market.ticks'
	MARKET_CANDLES = 'market.candles'
	SIGNALS = 'signals.generated'
	RISK_APPROVED = 'risk.approved'
	ORDERS_REQUESTED = 'orders.requested'
	ORDERS_PLACED = 'orders.placed'
	ORDERS_FILLED = 'orders.filled'
	ORDERS_REJECTED = 'orders.rejected'
	POSITIONS_UPDATED = 'positions.updated'
	ALERTS = 'alerts.created'
	ANALYTICS = 'analytics.updated'


class TickEvent(BaseModel):
	symbol: str
	price: float
	timestamp: datetime


class CandleEvent(BaseModel):
	symbol: str
	timeframe: str
	opentime: datetime
	open: float
	high: float
	low: float
	close: float
	volume: float


class SignalEvent(BaseModel):
	strategy: str
	symbol: str
	action: str  # BUY/SELL/HOLD
	confidence: float = 0.0
	metadata: Dict[str, Any] = Field(default_factory=dict)
	timestamp: datetime


class OrderRequestEvent(BaseModel):
	client_order_id: str
	symbol: str
	side: str  # BUY/SELL
	order_type: str  # market/limit
	quantity: float
	price: Optional[float] = None
	params: Dict[str, Any] = Field(default_factory=dict)
	strategy: str
	timestamp: datetime


class OrderPlacedEvent(BaseModel):
	client_order_id: str
	exchange_order_id: Optional[str]
	status: str
	timestamp: datetime


class OrderFilledEvent(BaseModel):
	client_order_id: str
	price: float
	quantity: float
	fee: float = 0.0
	fill_time: datetime


class AlertEvent(BaseModel):
	level: str
	message: str
	context: Dict[str, Any] = Field(default_factory=dict)
	timestamp: datetime
