"""Read-only PostgreSQL adapter scoped to consumer demo."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

import psycopg

from lr4_foundation.application.job_status import AttemptView, JobStatusView

if TYPE_CHECKING:
    from psycopg_pool import ConnectionPool


class PostgresJobStatusQuery:
    def __init__(self, database_url: str, pool: ConnectionPool | None = None) -> None:
        self._database_url = database_url
        self._pool = pool

    def get(self, job_id: UUID) -> JobStatusView | None:
        connection_context = (
            self._pool.connection()
            if self._pool is not None
            else psycopg.connect(self._database_url)
        )
        with connection_context as connection:
            with connection.transaction():
                connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                connection.execute("SET LOCAL TIME ZONE 'UTC'")
                row = connection.execute(
                    "SELECT id, status, created_at FROM outbox_jobs "
                    "WHERE id = %s AND consumer = 'demo'",
                    (job_id,),
                ).fetchone()
                if row is None:
                    return None
                attempts = connection.execute(
                    "SELECT a.phase, a.outcome, a.started_at, a.finished_at "
                    "FROM outbox_attempts AS a "
                    "JOIN outbox_jobs AS j ON j.id = a.job_id "
                    "WHERE a.job_id = %s AND j.consumer = 'demo' "
                    "ORDER BY a.attempt_no",
                    (job_id,),
                ).fetchall()
        return JobStatusView(
            row[0], row[1], row[2], tuple(AttemptView(*attempt) for attempt in attempts)
        )
