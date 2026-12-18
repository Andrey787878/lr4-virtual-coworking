"""Прикладные контракты транзакционной очереди и обработчиков."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID, uuid4

import psycopg


class DeliveryResult(StrEnum):
    ACCEPTED = "accepted"
    NOT_ACCEPTED = "not_accepted"
    UNKNOWN = "unknown"


class ReconcileResult(StrEnum):
    ACCEPTED = "accepted"
    ABSENT = "absent"
    UNAVAILABLE = "unavailable"


class JobAdapter(Protocol):
    def send(self, job_id: UUID, payload: dict[str, Any]) -> DeliveryResult: ...

    def reconcile(self, job_id: UUID) -> ReconcileResult: ...


@dataclass(frozen=True, slots=True)
class ClaimedJob:
    id: UUID
    event_id: UUID
    consumer: str
    payload: dict[str, Any]
    lease_owner: str
    lease_token: UUID
    attempt_no: int
    phase: str
    lease_until: datetime


class OutboxRepository(Protocol):
    def claim(self, owner: str, lease_seconds: int = 30) -> ClaimedJob | None: ...

    def finish(
        self,
        job: ClaimedJob,
        outcome: str,
        *,
        delay_seconds: float = 0,
        detail: dict[str, Any] | None = None,
    ) -> bool: ...


def enqueue(
    connection: psycopg.Connection,
    *,
    event_type: str,
    event_payload: dict[str, Any],
    consumer: str,
    job_payload: dict[str, Any],
    event_id: UUID | None = None,
    job_id: UUID | None = None,
) -> tuple[UUID, UUID]:
    """Записывает событие и задание в переданной транзакции; commit не выполняется."""
    import json

    event_id = event_id or uuid4()
    job_id = job_id or uuid4()
    connection.execute(
        "INSERT INTO outbox_events (id, event_type, payload) VALUES (%s, %s, %s)",
        (event_id, event_type, json.dumps(event_payload)),
    )
    connection.execute(
        "INSERT INTO outbox_jobs (id, event_id, consumer, payload) VALUES (%s, %s, %s, %s)",
        (job_id, event_id, consumer, json.dumps(job_payload)),
    )
    return event_id, job_id


class ProcessOne:
    """Обрабатывает ровно одно задание через порт адаптера."""

    def __init__(self, repository: OutboxRepository, adapters: dict[str, JobAdapter]) -> None:
        self._repository = repository
        self._adapters = adapters

    def execute(self, owner: str) -> bool:
        job = self._repository.claim(owner)
        if job is None:
            return False
        adapter = self._adapters.get(job.consumer)
        if adapter is None:
            self._repository.finish(
                job, "not_accepted", delay_seconds=30, detail={"error": "no adapter registered"}
            )
            return True
        try:
            if job.phase == "reconcile":
                result = adapter.reconcile(job.id)
                if result == ReconcileResult.ACCEPTED:
                    self._repository.finish(job, "accepted", detail={"source": "reconciled"})
                elif result == ReconcileResult.ABSENT:
                    self._send(job, adapter)
                else:
                    self._repository.finish(job, "reconcile_unavailable", delay_seconds=2)
            else:
                self._send(job, adapter)
        except Exception as error:  # provider outcome is unknown unless adapter says otherwise
            self._repository.finish(
                job,
                "unknown",
                delay_seconds=2,
                detail={"error_type": type(error).__name__},
            )
        return True

    def _send(self, job: ClaimedJob, adapter: JobAdapter) -> None:
        result = adapter.send(job.id, job.payload)
        if result == DeliveryResult.ACCEPTED:
            self._repository.finish(job, "accepted", detail={"source": "send"})
        elif result == DeliveryResult.NOT_ACCEPTED:
            self._repository.finish(job, "not_accepted", delay_seconds=0)
        else:
            self._repository.finish(job, "unknown", delay_seconds=2)
