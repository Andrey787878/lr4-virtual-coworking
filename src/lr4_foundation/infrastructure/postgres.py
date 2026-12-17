"""Адаптер прикладного порта готовности для PostgreSQL."""

import psycopg

from lr4_foundation.application.readiness import ReadinessResult
from lr4_foundation.schema import SCHEMA_REVISION


class PostgresReadinessAdapter:
    def __init__(self, database_url: str, timeout_seconds: float = 2.0) -> None:
        self._database_url = database_url
        self._timeout_seconds = timeout_seconds

    def check(self) -> ReadinessResult:
        try:
            with psycopg.connect(
                self._database_url,
                connect_timeout=self._timeout_seconds,
                autocommit=True,
            ) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT version_num FROM alembic_version")
                    row = cursor.fetchone()
        except psycopg.Error:
            return ReadinessResult(ready=False)
        if row is None or row[0] != SCHEMA_REVISION:
            return ReadinessResult(ready=False)
        return ReadinessResult(ready=True, schema_version=row[0])
