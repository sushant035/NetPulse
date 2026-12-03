import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base


DATABASE_URL = os.getenv("SAGA_DATABASE_URL", "sqlite:///./netpulse_saga.db")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def create_saga_tables(database_url: str | None = None) -> None:
    target_engine = engine
    if database_url is not None:
        target_engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(target_engine)
