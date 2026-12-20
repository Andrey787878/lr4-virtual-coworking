"""Сборка зависимостей процессов на границе поставки."""

from lr4_foundation.application.job_status import GetJobStatus
from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.job_status_postgres import PostgresJobStatusQuery
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter


def create_readiness(database_url: str) -> CheckReadiness:
    return CheckReadiness(PostgresReadinessAdapter(database_url))


def create_job_status(database_url: str) -> GetJobStatus:
    return GetJobStatus(PostgresJobStatusQuery(database_url))
