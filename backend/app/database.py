"""Database engine and session.

DB_HOST set   -> MySQL on Amazon RDS
DB_HOST empty -> a local SQLite file (myapp.db) for development
"""
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import config

if config.DB_HOST:
    # RDS endpoint looks like: myapp-db.xxxxxxxx.ap-south-1.rds.amazonaws.com
    # quote_plus keeps passwords with special characters (@, :, /) working.
    DATABASE_URL = (
        f"mysql+pymysql://{config.DB_USER}:{quote_plus(config.DB_PASSWORD)}"
        f"@{config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}"
    )
    # pool_pre_ping checks each connection before use, so the app recovers
    # when RDS closes connections that sat idle for a long time.
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
else:
    DATABASE_URL = "sqlite:///./myapp.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: one database session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
