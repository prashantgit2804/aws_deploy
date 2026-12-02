"""FastAPI application entry point.

Run locally:   uvicorn app.main:app --reload --port 8001
Run on EC2:    by systemd (deploy/myapp-backend.service), behind Nginx
"""
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from . import config
from .database import Base, engine
from .routes import router


def create_tables():
    """No migration tool: create the tables if they don't exist yet (SQLite or RDS MySQL).

    On EC2 we run 2 workers. On the very first start both try to create the
    tables at the same moment, and one gets "Table already exists".
    So we simply try again: the second time it sees the tables and skips them.
    """
    for attempt in range(3):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            if attempt == 2:
                raise  # a real problem (e.g. database unreachable) - show it
            time.sleep(1)


create_tables()

app = FastAPI(title="MyApp Demo")

# CORS is only for local development (React on :5173, API on :8001).
# In production Nginx serves the app and /api from ONE origin, so leave CORS_ORIGINS empty.
if config.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(router)
