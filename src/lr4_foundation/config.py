"""Конфигурация процессов из окружения без сохранения секретов в коде."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    app_host: str
    app_port: int
    worker_poll_seconds: float

    @classmethod
    def from_environment(cls) -> Settings:
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise RuntimeError("DATABASE_URL must be set")
        if not database_url.startswith(("postgresql://", "postgres://")):
            raise RuntimeError("DATABASE_URL must use PostgreSQL")
        return cls(
            database_url=database_url,
            app_host=os.environ.get("APP_HOST", "127.0.0.1"),
            app_port=_positive_int("APP_PORT", 8000),
            worker_poll_seconds=_positive_float("WORKER_POLL_SECONDS", 5),
        )


def _positive_int(name: str, default: int) -> int:
    value = int(os.environ.get(name, str(default)))
    if value < 1:
        raise RuntimeError(f"{name} must be a positive integer")
    return value


def _positive_float(name: str, default: float) -> float:
    value = float(os.environ.get(name, str(default)))
    if value <= 0:
        raise RuntimeError(f"{name} must be positive")
    return value
