from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional


class AppSettings(BaseSettings):
	model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', case_sensitive=False)

	app_env: str = Field(default='dev', alias='APP_ENV')
	api_host: str = Field(default='0.0.0.0', alias='API_HOST')
	api_port: int = Field(default=8000, alias='API_PORT')
	database_url: str = Field(default='sqlite:///./data/bot.db', alias='DB_URL')
	redis_url: str = Field(default='redis://localhost:6379/0', alias='REDIS_URL')
	log_level: str = Field(default='INFO', alias='LOG_LEVEL')

	# default runtime (Kraken DOGE)
	default_symbols: List[str] = Field(default_factory=lambda: ['DOGE/USD:kraken'], alias='DEFAULT_SYMBOLS')
	default_timeframe: str = Field(default='1m', alias='DEFAULT_TIMEFRAME')

	# notifications
	slack_webhook_url: Optional[str] = Field(default=None, alias='SLACK_WEBHOOK_URL')

	# exchange credentials
	binance_key: Optional[str] = Field(default=None, alias='BINANCE_KEY')
	binance_secret: Optional[str] = Field(default=None, alias='BINANCE_SECRET')
	coinbase_key: Optional[str] = Field(default=None, alias='COINBASE_KEY')
	coinbase_secret: Optional[str] = Field(default=None, alias='COINBASE_SECRET')
	kraken_key: Optional[str] = Field(default=None, alias='KRAKEN_KEY')
	kraken_secret: Optional[str] = Field(default=None, alias='KRAKEN_SECRET')

	@field_validator('default_symbols', mode='before')
	@classmethod
	def _parse_default_symbols(cls, v):
		if v is None:
			return ['DOGE/USD:kraken']
		if isinstance(v, str):
			return [s.strip() for s in v.split(',') if s.strip()]
		return v


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
	return AppSettings()
