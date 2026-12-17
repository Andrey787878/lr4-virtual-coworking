from lr4_foundation.application.readiness import CheckReadiness, ReadinessResult
from lr4_foundation.web import create_app


class StubReadinessPort:
    def __init__(self, result):
        self.result = result
        self.calls = 0

    def check(self):
        self.calls += 1
        return self.result


def test_web_readiness_uses_application_port_and_returns_schema_version():
    port = StubReadinessPort(ReadinessResult(ready=True, schema_version="0001_foundation"))
    client = create_app(CheckReadiness(port)).test_client()

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json["schema_version"] == "0001_foundation"
    assert response.json["ready"] is True
    assert port.calls == 1


def test_web_readiness_returns_service_unavailable_for_unready_database():
    port = StubReadinessPort(ReadinessResult(ready=False))
    client = create_app(CheckReadiness(port)).test_client()

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json["schema_version"] is None
