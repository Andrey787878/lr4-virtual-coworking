"""Read-only query port for explicitly scoped demonstration jobs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AttemptView:
    phase: str
    outcome: str
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True, slots=True)
class JobStatusView:
    id: UUID
    status: str
    created_at: datetime
    attempts: tuple[AttemptView, ...]


class JobStatusQuery(Protocol):
    """Fetch one job and its attempts as a consistent snapshot."""

    def get(self, job_id: UUID) -> JobStatusView | None: ...


class GetJobStatus:
    """Application query for a job status view."""

    def __init__(self, query: JobStatusQuery) -> None:
        self._query = query

    def execute(self, job_id: UUID) -> JobStatusView | None:
        return self._query.get(job_id)
