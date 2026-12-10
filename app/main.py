"""Точка входу: uvicorn app.main:create_app --factory"""
from __future__ import annotations

import os
from os import PathLike
from pathlib import Path

from fastapi import FastAPI

from app import db
from app.api import health, issues, users
from app.api.errors import register_error_handlers

ENV_DB_PATH = "DATABASE_PATH"
DEFAULT_DB_PATH = "data/app.db"


def resolve_db_path(db_path: str | PathLike[str] | None = None) -> Path:
    """Аргумент → змінна DATABASE_PATH → data/app.db."""
    return Path(db_path or os.environ.get(ENV_DB_PATH) or DEFAULT_DB_PATH)


def create_app(db_path: str | PathLike[str] | None = None) -> FastAPI:
    path = resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db.init_db(path)

    app = FastAPI(title="Mini Issue Tracker")
    app.state.db_path = path
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(users.router)
    app.include_router(issues.router)
    return app
