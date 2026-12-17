"""Проверяет отказ readiness при реальном отклонении PostgreSQL-соединения."""

import socket

import pytest

from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter
from lr4_foundation.web import create_app
from lr4_foundation.worker import main as worker_main


def test_real_postgres_connection_refusal_blocks_web_and_worker(monkeypatch):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
        database_url = f"postgresql://postgres@127.0.0.1:{port}/postgres?connect_timeout=1"

        readiness = CheckReadiness(PostgresReadinessAdapter(database_url))
        response = create_app(readiness).test_client().get("/health/ready")
        assert response.status_code == 503
        assert response.json["ready"] is False

        monkeypatch.setenv("DATABASE_URL", database_url)
        with pytest.raises(
            SystemExit,
            match="Worker startup blocked: database is unavailable or schema is outdated",
        ):
            worker_main()
