from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Boolean, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.infra.db import Base


class Exchange(Base):
	__tablename__ = 'exchanges'
	id = Column(Integer, primary_key=True)
	name = Column(String(50), unique=True, nullable=False)
	created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

	extra = Column(String)


class Symbol(Base):
	__tablename__ = 'symbols'
	id = Column(Integer, primary_key=True)
	exchange_id = Column(Integer, ForeignKey('exchanges.id'), nullable=False)
	base = Column(String(20), nullable=False)
	quote = Column(String(20), nullable=False)
	symbol = Column(String(50), nullable=False)  # e.g., BTC/USDT:binance
	active = Column(Boolean, default=True)
	created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

	exchange = relationship('Exchange')
	__table_args__ = (UniqueConstraint('exchange_id', 'symbol', name='uq_exchange_symbol'),)


class Candle(Base):
	__tablename__ = 'candles'
	id = Column(Integer, primary_key=True)
	symbol_id = Column(Integer, ForeignKey('symbols.id'), nullable=False)
	timeframe = Column(String(10), nullable=False)
	opentime = Column(DateTime(timezone=True), nullable=False)
	open = Column(Float, nullable=False)
	high = Column(Float, nullable=False)
	low = Column(Float, nullable=False)
	close = Column(Float, nullable=False)
	volume = Column(Float, nullable=False)

	symbol = relationship('Symbol')
	__table_args__ = (
		UniqueConstraint('symbol_id', 'timeframe', 'opentime', name='uq_candle_unique'),
		Index('ix_candles_symbol_time', 'symbol_id', 'opentime'),
	)


class Order(Base):
	__tablename__ = 'orders'
	id = Column(Integer, primary_key=True)
	client_order_id = Column(String(64), unique=True, nullable=False)
	symbol_id = Column(Integer, ForeignKey('symbols.id'), nullable=False)
	strategy = Column(String(50), nullable=False)
	side = Column(String(4), nullable=False)  # BUY/SELL
	order_type = Column(String(20), nullable=False)  # market/limit
	price = Column(Float)
	quantity = Column(Float, nullable=False)
	status = Column(String(20), default='requested')
	exchange_order_id = Column(String(128))
	created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
	updated_at = Column(DateTime(timezone=True), onupdate=func.now())

	symbol = relationship('Symbol')


class OrderFill(Base):
	__tablename__ = 'order_fills'
	id = Column(Integer, primary_key=True)
	order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
	price = Column(Float, nullable=False)
	quantity = Column(Float, nullable=False)
	fee = Column(Float, default=0.0)
	fill_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

	order = relationship('Order')


class Position(Base):
	__tablename__ = 'positions'
	id = Column(Integer, primary_key=True)
	symbol_id = Column(Integer, ForeignKey('symbols.id'), nullable=False)
	quantity = Column(Float, default=0.0)
	avg_price = Column(Float, default=0.0)
	unrealized_pnl = Column(Float, default=0.0)
	updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

	symbol = relationship('Symbol')
	__table_args__ = (UniqueConstraint('symbol_id', name='uq_position_symbol'),)


class Trade(Base):
	__tablename__ = 'trades'
	id = Column(Integer, primary_key=True)
	strategy = Column(String(50), nullable=False)
	symbol_id = Column(Integer, ForeignKey('symbols.id'), nullable=False)
	entry_time = Column(DateTime(timezone=True), nullable=False)
	entry_price = Column(Float, nullable=False)
	quantity = Column(Float, nullable=False)
	exit_time = Column(DateTime(timezone=True))
	exit_price = Column(Float)
	fees = Column(Float, default=0.0)
	profit = Column(Float)

	symbol = relationship('Symbol')
	Index('ix_trades_strategy_time', 'strategy', 'entry_time')


class Signal(Base):
	__tablename__ = 'signals'
	id = Column(Integer, primary_key=True)
	strategy = Column(String(50), nullable=False)
	symbol_id = Column(Integer, ForeignKey('symbols.id'), nullable=False)
	time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
	action = Column(String(10), nullable=False)  # BUY/SELL/HOLD
	confidence = Column(Float, default=0.0)
	meta = Column('metadata', String)

	symbol = relationship('Symbol')


class Alert(Base):
	__tablename__ = 'alerts'
	id = Column(Integer, primary_key=True)
	level = Column(String(10), nullable=False)  # INFO/WARN/ERROR
	message = Column(String, nullable=False)
	created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
	context = Column(String)
