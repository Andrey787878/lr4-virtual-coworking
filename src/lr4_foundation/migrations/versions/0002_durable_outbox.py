"""Транзакционная очередь событий и заданий с журналом попыток."""

from alembic import op

revision = "0002_durable_outbox"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE outbox_events (
            id uuid PRIMARY KEY,
            event_type text NOT NULL,
            payload jsonb NOT NULL,
            occurred_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )"""
    )
    op.execute(
        """CREATE TABLE outbox_jobs (
            id uuid PRIMARY KEY,
            event_id uuid NOT NULL REFERENCES outbox_events(id),
            consumer text NOT NULL,
            payload jsonb NOT NULL,
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'processing', 'accepted')),
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            accepted_at timestamptz,
            attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
            lease_owner text,
            lease_token uuid,
            lease_until timestamptz,
            last_error text,
            result jsonb,
            CHECK ((status = 'processing') = (lease_token IS NOT NULL)),
            CHECK ((status = 'processing') = (lease_until IS NOT NULL))
        )"""
    )
    op.execute(
        "CREATE INDEX outbox_jobs_ready_idx ON outbox_jobs (available_at, created_at) "
        "WHERE status = 'pending'"
    )
    op.execute(
        "CREATE INDEX outbox_jobs_lease_idx ON outbox_jobs (lease_until) "
        "WHERE status = 'processing'"
    )
    op.execute(
        """CREATE TABLE outbox_attempts (
            id bigserial PRIMARY KEY,
            job_id uuid NOT NULL REFERENCES outbox_jobs(id),
            attempt_no integer NOT NULL,
            lease_token uuid NOT NULL,
            phase text NOT NULL CHECK (phase IN ('send', 'reconcile')),
            outcome text NOT NULL DEFAULT 'processing'
                CHECK (outcome IN ('processing', 'accepted', 'not_accepted', 'unknown',
                                   'reconcile_unavailable', 'stale_lease')),
            started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            finished_at timestamptz,
            detail jsonb,
            UNIQUE (job_id, attempt_no)
        )"""
    )
    op.execute("CREATE INDEX outbox_attempts_job_idx ON outbox_attempts (job_id, attempt_no)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS outbox_attempts")
    op.execute("DROP TABLE IF EXISTS outbox_jobs")
    op.execute("DROP TABLE IF EXISTS outbox_events")
