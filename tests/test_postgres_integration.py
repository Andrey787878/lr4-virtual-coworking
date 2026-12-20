"""Сквозные проверки миграций, транзакционной очереди и отдельных worker-процессов."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import psycopg
import pytest

from lr4_foundation.application.outbox import (
    DeliveryResult,
    ProcessOne,
    ReconcileResult,
    enqueue,
)
from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.outbox_postgres import PostgresOutboxRepository
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter
from lr4_foundation.migrations import upgrade_database

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
UPGRADE_DATABASE_URL = os.environ.get("UPGRADE_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL must point to a dedicated disposable PostgreSQL database",
)


def test_fresh_migration_repeat_upgrade_and_readiness():
    assert TEST_DATABASE_URL is not None
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.alembic_version')")
            assert cursor.fetchone()[0] is None

    readiness = CheckReadiness(PostgresReadinessAdapter(TEST_DATABASE_URL))
    assert readiness.execute().ready is False

    upgrade_database(TEST_DATABASE_URL)
    first = readiness.execute()
    assert first.ready is True
    assert first.schema_version == "0002_durable_outbox"

    upgrade_database(TEST_DATABASE_URL)
    second = readiness.execute()
    assert second == first

    with psycopg.connect(TEST_DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE alembic_version SET version_num = 'old_revision'")
    assert readiness.execute().ready is False

    with psycopg.connect(TEST_DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE alembic_version SET version_num = '0002_durable_outbox'")


def test_job_status_adapter_exposes_only_demo_consumer_jobs():
    from lr4_foundation.infrastructure.job_status_postgres import PostgresJobStatusQuery

    assert TEST_DATABASE_URL is not None
    upgrade_database(TEST_DATABASE_URL)
    demo_id, other_id = uuid4(), uuid4()
    demo_event_id, other_event_id = uuid4(), uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute(
            "INSERT INTO outbox_events (id, event_type, payload) "
            "VALUES (%s, %s, '{}'::jsonb), (%s, %s, '{}'::jsonb)",
            (demo_event_id, "demo-test", other_event_id, "other-test"),
        )
        connection.execute(
            "INSERT INTO outbox_jobs (id, event_id, consumer, payload) "
            "VALUES (%s, %s, 'demo', '{}'::jsonb), "
            "(%s, %s, 'another-consumer', '{}'::jsonb)",
            (demo_id, demo_event_id, other_id, other_event_id),
        )

    query = PostgresJobStatusQuery(TEST_DATABASE_URL)
    assert query.get(demo_id) is not None
    assert query.get(other_id) is None


def test_upgrade_from_task001_foundation():
    assert UPGRADE_DATABASE_URL is not None
    with psycopg.connect(UPGRADE_DATABASE_URL) as connection:
        assert (
            connection.execute("SELECT to_regclass('public.alembic_version')").fetchone()[0] is None
        )
    upgrade_database(UPGRADE_DATABASE_URL, "0001_foundation")
    assert CheckReadiness(PostgresReadinessAdapter(UPGRADE_DATABASE_URL)).execute().ready is False
    upgrade_database(UPGRADE_DATABASE_URL)
    with psycopg.connect(UPGRADE_DATABASE_URL) as connection:
        assert (
            connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            == "0002_durable_outbox"
        )
        assert (
            connection.execute("SELECT to_regclass('public.outbox_jobs')").fetchone()[0]
            == "outbox_jobs"
        )


def test_outbox_transaction_restart_reconcile_retry_and_lease_fencing():
    assert TEST_DATABASE_URL is not None
    upgrade_database(TEST_DATABASE_URL)
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS subject_fixture (id integer PRIMARY KEY)")
        connection.execute("""CREATE TABLE IF NOT EXISTS demo_adapter_effects (
            operation_id uuid PRIMARY KEY, payload jsonb NOT NULL,
            applied_at timestamptz NOT NULL DEFAULT clock_timestamp())""")
        connection.execute(
            "TRUNCATE outbox_attempts, outbox_jobs, outbox_events, "
            "demo_adapter_effects, subject_fixture"
        )
    event_id, rolled_back_job = uuid4(), uuid4()
    with pytest.raises(RuntimeError):
        with psycopg.connect(TEST_DATABASE_URL) as connection:
            connection.execute("INSERT INTO subject_fixture (id) VALUES (1)")
            enqueue(
                connection,
                event_type="demo.event",
                event_payload={"n": 1},
                consumer="demo",
                job_payload={"value": "rollback"},
                event_id=event_id,
                job_id=rolled_back_job,
            )
            raise RuntimeError("rollback fixture")
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        assert (
            connection.execute("SELECT 1 FROM outbox_events WHERE id=%s", (event_id,)).fetchone()
            is None
        )
        assert (
            connection.execute(
                "SELECT 1 FROM outbox_jobs WHERE id=%s", (rolled_back_job,)
            ).fetchone()
            is None
        )

    event_id, job_id = uuid4(), uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute("INSERT INTO subject_fixture (id) VALUES (1)")
        enqueue(
            connection,
            event_type="demo.event",
            event_payload={"n": 2},
            consumer="demo",
            job_payload={"value": "survive restart"},
            event_id=event_id,
            job_id=job_id,
        )
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        assert (
            connection.execute("SELECT status FROM outbox_jobs WHERE id=%s", (job_id,)).fetchone()[
                0
            ]
            == "pending"
        )
    # First independent worker process commits its effect and loses its response.
    env = os.environ.copy()
    env["DATABASE_URL"] = TEST_DATABASE_URL
    env["LR4_DEMO_DROP_ACK_ONCE"] = "1"
    first = subprocess.run(
        [sys.executable, "-m", "lr4_foundation.worker", "--demo", "--once"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert first.returncode == 0, first.stderr
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        effect_count = connection.execute(
            "SELECT count(*) FROM demo_adapter_effects WHERE operation_id=%s", (job_id,)
        ).fetchone()[0]
        job_state = connection.execute(
            "SELECT status, last_error FROM outbox_jobs WHERE id=%s", (job_id,)
        ).fetchone()
        attempt = connection.execute(
            "SELECT outcome, detail FROM outbox_attempts WHERE job_id=%s", (job_id,)
        ).fetchone()
        assert effect_count == 1, (job_state, attempt, first.stdout, first.stderr)
        attempt = connection.execute(
            "SELECT outcome FROM outbox_attempts WHERE job_id=%s", (job_id,)
        ).fetchone()
        assert attempt[0] == "unknown"
        connection.execute(
            "UPDATE outbox_jobs SET available_at=clock_timestamp() WHERE id=%s", (job_id,)
        )
    # New OS process sees unknown outcome, reconciles the same ID, and accepts it.
    env.pop("LR4_DEMO_DROP_ACK_ONCE")
    second = subprocess.run(
        [sys.executable, "-m", "lr4_foundation.worker", "--demo", "--once"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert second.returncode == 0, second.stderr
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        assert (
            connection.execute("SELECT status FROM outbox_jobs WHERE id=%s", (job_id,)).fetchone()[
                0
            ]
            == "accepted"
        )
        assert (
            connection.execute(
                "SELECT count(*) FROM demo_adapter_effects WHERE operation_id=%s", (job_id,)
            ).fetchone()[0]
            == 1
        )
        assert [
            row[0]
            for row in connection.execute(
                "SELECT outcome FROM outbox_attempts WHERE job_id=%s ORDER BY attempt_no", (job_id,)
            )
        ] == ["unknown", "accepted"]
    # Accepted jobs are not claimed again.
    assert PostgresOutboxRepository(TEST_DATABASE_URL).claim("repeat") is None

    # A normal worker pass does not initialize the demo adapter or its table.
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute("DROP TABLE demo_adapter_effects")
    normal = subprocess.run(
        [sys.executable, "-m", "lr4_foundation.worker", "--once"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert normal.returncode == 0, normal.stderr
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        table = connection.execute(
            "SELECT to_regclass('public.demo_adapter_effects')"
        ).fetchone()[0]
        assert table is None

    # A non-accepted result is resent with the exact same ID.
    retry_id = uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        enqueue(
            connection,
            event_type="demo.event",
            event_payload={},
            consumer="scripted",
            job_payload={},
            job_id=retry_id,
        )
    repo = PostgresOutboxRepository(TEST_DATABASE_URL)

    class RejectOnce:
        sent_ids = []

        def send(self, operation_id, payload):
            self.sent_ids.append(operation_id)
            return (
                DeliveryResult.NOT_ACCEPTED if len(self.sent_ids) == 1 else DeliveryResult.ACCEPTED
            )

        def reconcile(self, operation_id):
            return ReconcileResult.ABSENT

    adapter = RejectOnce()
    processor = ProcessOne(repo, {"scripted": adapter})
    assert processor.execute("retry-worker") is True
    assert processor.execute("retry-worker") is True
    assert adapter.sent_ids == [retry_id, retry_id]

    # Simulate lease expiry/reclaim; stale worker token cannot complete the job.
    fence_id = uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        enqueue(
            connection,
            event_type="demo.event",
            event_payload={},
            consumer="scripted",
            job_payload={},
            job_id=fence_id,
        )
    stale_claim = repo.claim("stale-worker")
    assert stale_claim is not None and stale_claim.id == fence_id
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute(
            "UPDATE outbox_jobs SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",
            (fence_id,),
        )
    replacement = repo.claim("replacement")
    assert replacement is not None and replacement.id == fence_id
    assert repo.finish(stale_claim, "accepted") is False
    assert repo.finish(replacement, "accepted") is True


def test_two_workers_claim_distinct_jobs_and_reconciliation_outage_is_deferred():
    assert TEST_DATABASE_URL is not None
    upgrade_database(TEST_DATABASE_URL)
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute("TRUNCATE outbox_attempts, outbox_jobs, outbox_events")
        for _ in range(2):
            enqueue(
                connection,
                event_type="demo.event",
                event_payload={},
                consumer="demo",
                job_payload={},
            )
    repo = PostgresOutboxRepository(TEST_DATABASE_URL)
    gate = Barrier(2)

    def claim_together(owner):
        gate.wait(timeout=5)
        return repo.claim(owner)

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(claim_together, ("worker-a", "worker-b")))
    assert all(claims)
    assert claims[0].id != claims[1].id
    for claim in claims:
        repo.finish(claim, "accepted")

    unknown_id = uuid4()
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        enqueue(
            connection,
            event_type="demo.event",
            event_payload={},
            consumer="demo",
            job_payload={},
            job_id=unknown_id,
        )
    claim = repo.claim("worker-c")
    assert claim is not None
    repo.finish(claim, "unknown", delay_seconds=0)
    # Mark retry immediately eligible to test the down reconciliation path.
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        connection.execute(
            "UPDATE outbox_jobs SET available_at=clock_timestamp() WHERE id=%s", (unknown_id,)
        )

    class Unavailable:
        def send(self, job_id, payload):
            raise AssertionError("must reconcile before send")

        def reconcile(self, job_id):
            return ReconcileResult.UNAVAILABLE

    assert ProcessOne(repo, {"demo": Unavailable()}).execute("worker-c") is True
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        assert (
            connection.execute(
                "SELECT status FROM outbox_jobs WHERE id=%s", (unknown_id,)
            ).fetchone()[0]
            == "pending"
        )
        assert (
            connection.execute(
                "SELECT outcome FROM outbox_attempts WHERE job_id=%s "
                "ORDER BY attempt_no DESC LIMIT 1",
                (unknown_id,),
            ).fetchone()[0]
            == "reconcile_unavailable"
        )
