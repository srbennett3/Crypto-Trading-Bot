from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config.settings import get_settings
import os

settings = get_settings()

# Ensure SQLite directory exists and set SQLite-specific connect args
connect_args = {}
if settings.database_url.startswith('sqlite:///') or settings.database_url.startswith('sqlite:////'):
	# Extract filesystem path
	if settings.database_url.startswith('sqlite:////'):
		db_path = settings.database_url.replace('sqlite:////', '/', 1)
	else:
		db_path = settings.database_url.replace('sqlite:///', '', 1)
	# Resolve to absolute path for reliability
	db_path = os.path.abspath(db_path)
	os.makedirs(os.path.dirname(db_path), exist_ok=True)
	# For SQLite, allow usage across threads if needed
	connect_args['check_same_thread'] = False

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def init_db() -> None:
	# Import models to register metadata, then create tables
	from app.infra import models  # noqa: F401
	Base.metadata.create_all(bind=engine)


def get_db_session():
	from contextlib import contextmanager

	@contextmanager
	def _session_scope():
		session = SessionLocal()
		try:
			yield session
			session.commit()
		except Exception:
			session.rollback()
			raise
		finally:
			session.close()

	return _session_scope()
