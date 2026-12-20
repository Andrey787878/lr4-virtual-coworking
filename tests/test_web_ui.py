from datetime import UTC, datetime
from uuid import uuid4

import pytest

from lr4_foundation.application.job_status import AttemptView, JobStatusView
from lr4_foundation.application.readiness import ReadinessResult
from lr4_foundation.web import create_app


class Ready:
    def execute(self):
        return ReadinessResult(True, "schema")


class Status:
    def __init__(self, view=None):
        self.view = view
        self.ids = []

    def execute(self, job_id):
        self.ids.append(job_id)
        return self.view


def make_view(job_id, status="pending"):
    return JobStatusView(job_id, status, datetime.now(UTC), (
        AttemptView("send", "accepted", datetime.now(UTC), datetime.now(UTC)),
        AttemptView("reconcile", "accepted", datetime.now(UTC), datetime.now(UTC)),
    ))


def test_home_and_status_form_use_full_navigation_contract():
    job_id = uuid4()
    status = Status(make_view(job_id))
    client = create_app(Ready(), status).test_client()

    home = client.get("/", base_url="https://localhost")
    assert home.status_code == 200
    assert b"/static/style.css" in home.data
    assert b"/status" in home.data

    response = client.post("/status", data={"job_id": str(job_id)}, base_url="https://localhost")
    assert response.status_code == 303
    assert response.headers["Location"].endswith(f"/status/{job_id}")


def test_status_page_and_api_are_separate_and_api_has_no_payload():
    job_id = uuid4()
    status = Status(make_view(job_id, "accepted"))
    client = create_app(Ready(), status).test_client()

    page = client.get(f"/status/{job_id}", base_url="https://localhost")
    assert page.status_code == 200
    assert "application/json" not in page.content_type
    api = client.get(f"/api/jobs/{job_id}", base_url="https://localhost")
    assert api.status_code == 200
    assert api.is_json
    assert api.json["id"] == str(job_id)
    assert "payload" not in api.get_data(as_text=True).lower()


@pytest.mark.parametrize("status_code", [400, 404, 405, 503])
def test_errors_render_error_page(status_code):
    client = create_app(Ready(), Status()).test_client()
    if status_code == 400:
        response = client.post(
            "/status", data={"job_id": "invalid"}, base_url="https://localhost"
        )
    elif status_code == 404:
        response = client.get(f"/status/{uuid4()}", base_url="https://localhost")
    elif status_code == 405:
        response = client.put("/health/ready", base_url="https://localhost")
    else:
        class Down:
            def execute(self, job_id):
                raise RuntimeError("database unavailable")

        response = create_app(Ready(), Down()).test_client().get(
            f"/status/{uuid4()}", base_url="https://localhost"
        )
    assert response.status_code == status_code
    assert response.data
    assert response.is_json is False


def test_readiness_remains_http_json_exception_for_get_and_head():
    client = create_app(Ready()).test_client()
    assert client.get("/health/ready").status_code == 200
    assert client.head("/health/ready").status_code == 200


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_http_navigation_redirects_to_configured_https_origin(method):
    client = create_app(Ready(), https_origin="https://service.example:9443").test_client()
    response = client.open("/", method=method)
    assert response.status_code in (301, 302, 307, 308)
    assert response.headers["Location"].startswith("https://service.example:9443/")


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_non_get_http_requests_are_forbidden_without_redirect(method):
    client = create_app(Ready()).test_client()
    response = client.open("/", method=method, data={"job_id": str(uuid4())})
    assert response.status_code == 403
    assert "Location" not in response.headers


@pytest.mark.parametrize("state", ["pending", "processing"])
def test_unfinished_status_page_schedules_full_reload(state):
    job_id = uuid4()
    page = create_app(Ready(), Status(make_view(job_id, state))).test_client().get(
        f"/status/{job_id}", base_url="https://localhost"
    )
    assert page.status_code == 200
    assert b"setTimeout" in page.data
    assert b"3000" in page.data


def test_finished_status_page_does_not_schedule_reload():
    job_id = uuid4()
    page = create_app(Ready(), Status(make_view(job_id, "accepted"))).test_client().get(
        f"/status/{job_id}", base_url="https://localhost"
    )
    assert page.status_code == 200
    assert "Принято" in page.get_data(as_text=True)
    assert "Отправка задания" in page.get_data(as_text=True)
    assert "Сверка результата" in page.get_data(as_text=True)
    assert b"setTimeout" not in page.data


@pytest.mark.parametrize("status_code", [404, 503])
def test_api_errors_remain_json(status_code):
    class BrokenStatus:
        def execute(self, job_id):
            if status_code == 503:
                raise RuntimeError("database unavailable")
            return None

    job_id = uuid4()
    client = create_app(Ready(), BrokenStatus()).test_client()
    response = client.get(f"/api/jobs/{job_id}", base_url="https://localhost")
    assert response.status_code == status_code
    assert response.is_json
    expected_message = (
        "Задание не найдено."
        if status_code == 404
        else "Сервис временно недоступен."
    )
    assert response.json == {"error": expected_message, "code": status_code}
