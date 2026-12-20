"""Сборка зависимостей процессов на границе поставки."""

from collections.abc import Iterator
from contextlib import contextmanager

from lr4_foundation.application.job_status import GetJobStatus
from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.job_status_postgres import PostgresJobStatusQuery
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter


def create_readiness(database_url: str) -> CheckReadiness:
    return CheckReadiness(PostgresReadinessAdapter(database_url))


def create_job_status(database_url: str) -> GetJobStatus:
    return GetJobStatus(PostgresJobStatusQuery(database_url))


@contextmanager
def pooled_job_status(database_url: str) -> Iterator[GetJobStatus]:
    """Provide a bounded status query pool without blocking process startup."""
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        conninfo=database_url,
        min_size=2,
        max_size=12,
        timeout=1.0,
        max_waiting=48,
        kwargs={"connect_timeout": 3},
        open=False,
    )
    try:
        pool.open(wait=False)
        yield GetJobStatus(PostgresJobStatusQuery(database_url, pool=pool))
    finally:
        pool.close()
