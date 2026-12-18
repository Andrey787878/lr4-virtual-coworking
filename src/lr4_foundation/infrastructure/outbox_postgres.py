"""PostgreSQL адаптер очереди с атомарным захватом и fencing token."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import psycopg

from lr4_foundation.application.outbox import ClaimedJob


class PostgresOutboxRepository:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def claim(self, owner: str, lease_seconds: int = 30) -> ClaimedJob | None:
        token = uuid4()
        with psycopg.connect(self._database_url) as connection:
            row = connection.execute(
                """WITH candidate AS (
                    SELECT j.id FROM outbox_jobs j
                    WHERE (j.status = 'pending' AND j.available_at <= clock_timestamp())
                       OR (j.status = 'processing' AND j.lease_until < clock_timestamp())
                    ORDER BY j.available_at, j.created_at
                    LIMIT 1 FOR UPDATE SKIP LOCKED
                ), claimed AS (
                    UPDATE outbox_jobs j SET status = 'processing',
                        attempt_count = j.attempt_count + 1,
                        lease_owner = %s, lease_token = %s,
                        lease_until = clock_timestamp() + (%s * interval '1 second'),
                        updated_at = clock_timestamp()
                    FROM candidate c WHERE j.id = c.id
                    RETURNING j.id, j.event_id, j.consumer, j.payload, j.attempt_count,
                              j.lease_until
                ), attempts AS (
                    INSERT INTO outbox_attempts (job_id, attempt_no, lease_token, phase)
                    SELECT c.id, c.attempt_count, %s,
                        CASE WHEN EXISTS (
                            SELECT 1 FROM outbox_attempts a WHERE a.job_id = c.id
                              AND a.outcome IN ('unknown', 'processing', 'reconcile_unavailable')
                        ) THEN 'reconcile' ELSE 'send' END
                    FROM claimed c RETURNING job_id, phase
                )
                SELECT c.id, c.event_id, c.consumer, c.payload, c.attempt_count,
                       c.lease_until, a.phase
                FROM claimed c JOIN attempts a ON a.job_id = c.id""",
                (owner, token, lease_seconds, token),
            ).fetchone()
        if row is None:
            return None
        return ClaimedJob(
            id=row[0],
            event_id=row[1],
            consumer=row[2],
            payload=row[3],
            lease_owner=owner,
            lease_token=token,
            attempt_no=row[4],
            lease_until=row[5],
            phase=row[6],
        )

    def finish(
        self,
        job: ClaimedJob,
        outcome: str,
        *,
        delay_seconds: float = 0,
        detail: dict[str, Any] | None = None,
    ) -> bool:
        accepted = outcome == "accepted"
        with psycopg.connect(self._database_url) as connection:
            row = connection.execute(
                """UPDATE outbox_jobs SET status = %s,
                    accepted_at = CASE WHEN %s THEN clock_timestamp() ELSE accepted_at END,
                    available_at = clock_timestamp() + (%s * interval '1 second'),
                    lease_owner = NULL, lease_token = NULL, lease_until = NULL,
                    updated_at = clock_timestamp(), last_error = %s, result = %s
                WHERE id = %s AND status = 'processing' AND lease_token = %s
                RETURNING id""",
                (
                    "accepted" if accepted else "pending",
                    accepted,
                    delay_seconds,
                    None if accepted else outcome,
                    json.dumps(detail) if detail else None,
                    job.id,
                    job.lease_token,
                ),
            ).fetchone()
            if row is None:
                connection.execute(
                    "UPDATE outbox_attempts SET outcome = 'stale_lease', "
                    "finished_at = clock_timestamp() "
                    "WHERE job_id = %s AND lease_token = %s AND outcome = 'processing'",
                    (job.id, job.lease_token),
                )
                return False
            connection.execute(
                """UPDATE outbox_attempts
                   SET outcome = %s, finished_at = clock_timestamp(), detail = %s
                   WHERE job_id = %s AND lease_token = %s AND outcome = 'processing'""",
                (outcome, json.dumps(detail) if detail else None, job.id, job.lease_token),
            )
            return True
