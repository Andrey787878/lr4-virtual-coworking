"""Отдельно обозначенный PostgreSQL адаптер для воспроизводимой демонстрации."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from lr4_foundation.application.outbox import DeliveryResult, ReconcileResult


class PostgresDemoAdapter:
    """Сторонний для очереди эффект: commit эффекта предшествует возможной потере ответа."""

    def __init__(self, database_url: str, *, drop_ack_once: bool = False) -> None:
        self._database_url = database_url
        self._drop_ack_once = drop_ack_once
        with psycopg.connect(database_url) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS demo_adapter_effects (
                    operation_id uuid PRIMARY KEY,
                    payload jsonb NOT NULL,
                    applied_at timestamptz NOT NULL DEFAULT clock_timestamp()
                )"""
            )

    def send(self, job_id: UUID, payload: dict[str, Any]) -> DeliveryResult:
        with psycopg.connect(self._database_url) as connection:
            row = connection.execute(
                "INSERT INTO demo_adapter_effects (operation_id, payload) VALUES (%s, %s) "
                "ON CONFLICT (operation_id) DO NOTHING RETURNING operation_id",
                (job_id, Jsonb(payload)),
            ).fetchone()
        if row is not None and self._drop_ack_once:
            raise TimeoutError(
                "demonstration: committed effect, acknowledgement intentionally lost"
            )
        return DeliveryResult.ACCEPTED

    def reconcile(self, job_id: UUID) -> ReconcileResult:
        try:
            with psycopg.connect(self._database_url) as connection:
                found = connection.execute(
                    "SELECT 1 FROM demo_adapter_effects WHERE operation_id = %s", (job_id,)
                ).fetchone()
        except psycopg.Error:
            return ReconcileResult.UNAVAILABLE
        return ReconcileResult.ACCEPTED if found else ReconcileResult.ABSENT
