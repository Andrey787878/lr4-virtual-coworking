from datetime import UTC, datetime
from uuid import uuid4

from lr4_foundation.application.job_status import (
    AttemptView,
    GetJobStatus,
    JobStatusView,
)


def test_get_job_status_delegates_uuid_and_returns_view_unchanged():
    job_id = uuid4()
    view = JobStatusView(job_id, "processing", datetime.now(UTC), (
        AttemptView("send", "processing", datetime.now(UTC), None),
    ))

    class Query:
        requested = None

        def get(self, requested):
            self.requested = requested
            return view

    query = Query()
    assert GetJobStatus(query).execute(job_id) is view
    assert query.requested == job_id


def test_get_job_status_preserves_missing_result():
    class Query:
        def get(self, job_id):
            return None

    assert GetJobStatus(Query()).execute(uuid4()) is None
