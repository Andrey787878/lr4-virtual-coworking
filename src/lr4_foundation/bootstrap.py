"""Сборка зависимостей процессов на границе поставки."""

from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter


def create_readiness(database_url: str) -> CheckReadiness:
    return CheckReadiness(PostgresReadinessAdapter(database_url))
