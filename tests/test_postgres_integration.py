"""Проверки чистой и повторной миграции на отдельной тестовой PostgreSQL."""

import os

import psycopg
import pytest

from lr4_foundation.application.readiness import CheckReadiness
from lr4_foundation.infrastructure.postgres import PostgresReadinessAdapter
from lr4_foundation.migrations import upgrade_database

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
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
    assert first.schema_version == "0001_foundation"

    upgrade_database(TEST_DATABASE_URL)
    second = readiness.execute()
    assert second == first

    with psycopg.connect(TEST_DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE alembic_version SET version_num = 'old_revision'")
    assert readiness.execute().ready is False

    with psycopg.connect(TEST_DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE alembic_version SET version_num = '0001_foundation'")
