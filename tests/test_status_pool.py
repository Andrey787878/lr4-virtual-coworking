"""Integration checks for the pooled read-only status adapter."""

import os
from time import monotonic
from uuid import uuid4

import psycopg
import psycopg_pool
import pytest
from psycopg_pool import PoolTimeout

from lr4_foundation.bootstrap import pooled_job_status
from lr4_foundation.migrations import upgrade_database

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL must point to a dedicated disposable PostgreSQL database",
)


def test_pool_reuses_connections_filters_jobs_and_recovers_after_failure(monkeypatch):
    assert TEST_DATABASE_URL is not None
    upgrade_database(TEST_DATABASE_URL)
    connection_pool = psycopg_pool.ConnectionPool

    def create_two_connection_pool(**kwargs):
        kwargs.update(min_size=2, max_size=2)
        return connection_pool(**kwargs)

    monkeypatch.setattr(psycopg_pool, "ConnectionPool", create_two_connection_pool)
    demo_id, other_id = uuid4(), uuid4()
    demo_event, other_event = uuid4(), uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute(
            "INSERT INTO outbox_events (id, event_type, payload) "
            "VALUES (%s, 'pool-test', '{}'::jsonb), (%s, 'pool-test', '{}'::jsonb)",
            (demo_event, other_event),
        )
        connection.execute(
            "INSERT INTO outbox_jobs (id, event_id, consumer, payload) "
            "VALUES (%s, %s, 'demo', '{}'::jsonb), (%s, %s, 'other', '{}'::jsonb)",
            (demo_id, demo_event, other_id, other_event),
        )

    try:
        with pooled_job_status(TEST_DATABASE_URL) as status:
            query = status._query
            pool = query._pool
            pool.wait()
            with pool.connection() as first:
                with pool.connection() as second:
                    initial_pids = {
                        first.execute("SELECT pg_backend_pid()").fetchone()[0],
                        second.execute("SELECT pg_backend_pid()").fetchone()[0],
                    }
            assert len(initial_pids) == 2

            with pool.connection() as connection:
                with pytest.raises(RuntimeError):
                    with connection.transaction():
                        connection.execute("SELECT 1")
                        raise RuntimeError("forced failure")
                assert connection.execute("SELECT 1").fetchone()[0] == 1
            assert status.execute(demo_id) is not None
            assert status.execute(other_id) is None
            with pool.connection() as first:
                with pool.connection() as second:
                    final_pids = {
                        first.execute("SELECT pg_backend_pid()").fetchone()[0],
                        second.execute("SELECT pg_backend_pid()").fetchone()[0],
                    }
            assert final_pids == initial_pids
    finally:
        with psycopg.connect(TEST_DATABASE_URL) as connection:
            connection.execute("DELETE FROM outbox_jobs WHERE id IN (%s, %s)", (demo_id, other_id))
            connection.execute(
                "DELETE FROM outbox_events WHERE id IN (%s, %s)", (demo_event, other_event)
            )


def test_unavailable_database_does_not_block_pool_startup():
    started = monotonic()
    with pooled_job_status("postgresql://nobody:bad@127.0.0.1:1/unavailable") as status:
        assert status is not None
        assert monotonic() - started < 1
        with pytest.raises(PoolTimeout):
            status.execute(uuid4())
