"""Flask-адаптер веб-процесса."""

from __future__ import annotations

import asyncio
import os
from urllib.parse import urlsplit
from uuid import UUID

from flask import Flask, abort, jsonify, redirect, render_template, request
from hypercorn.asyncio import serve
from hypercorn.config import Config

from lr4_foundation import __version__
from lr4_foundation.application.job_status import GetJobStatus, JobStatusView
from lr4_foundation.application.readiness import CheckReadiness


def create_app(
    readiness: CheckReadiness,
    job_status: GetJobStatus | None = None,
    *,
    https_origin: str = "https://localhost:8443",
) -> Flask:
    origin = _validate_https_origin(https_origin)
    app = Flask(__name__)

    @app.before_request
    def require_https():
        if request.path == "/health/ready" and request.method in {"GET", "HEAD"}:
            return None
        if request.is_secure:
            return None
        if request.method not in {"GET", "HEAD"}:
            abort(403)
        suffix = request.full_path
        if suffix.endswith("?"):
            suffix = suffix[:-1]
        return redirect(f"{origin}{suffix}", code=308)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/status")
    def submit_status():
        value = request.form.get("job_id", "")
        try:
            job_id = UUID(value)
        except (ValueError, AttributeError):
            abort(400)
        return redirect(f"/status/{job_id}", code=303)

    @app.get("/status/<uuid:job_id>")
    def status_page(job_id: UUID):
        job = _get_job(job_status, job_id)
        response = app.make_response(render_template("status.html", job=job))
        _disable_cache(response)
        return response

    @app.get("/api/jobs/<uuid:job_id>")
    def job_json(job_id: UUID):
        job = _get_job(job_status, job_id)
        response = app.make_response(jsonify(_serialize_job(job)))
        _disable_cache(response)
        return response

    @app.get("/health/ready")
    def ready():
        result = readiness.execute()
        status = 200 if result.ready else 503
        return jsonify(
            ready=result.ready,
            application_version=__version__,
            schema_version=result.schema_version,
        ), status

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(405)
    @app.errorhandler(503)
    def http_error(error):
        code = error.code
        messages = {
            400: "Некорректный идентификатор задания.",
            403: "Для этого запроса требуется HTTPS.",
            404: "Задание не найдено.",
            405: "Метод запроса не поддерживается.",
            503: "Сервис временно недоступен.",
        }
        message = messages.get(code, "Произошла ошибка запроса.")
        if request.path.startswith("/api/"):
            response = app.make_response((jsonify(error=message, code=code), code))
            _disable_cache(response)
            return response
        return render_template("error.html", code=code, message=message), code

    return app


def _validate_https_origin(value: str) -> str:
    parsed = urlsplit(value)
    try:
        _ = parsed.port
    except ValueError as error:
        raise ValueError("HTTPS_ORIGIN must contain a valid port") from error
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("HTTPS_ORIGIN must be an HTTPS origin without a path")
    return f"https://{parsed.netloc}"


def _disable_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"


def _get_job(job_status: GetJobStatus | None, job_id: UUID) -> JobStatusView:
    if job_status is None:
        abort(404)
    try:
        job = job_status.execute(job_id)
    except Exception:
        abort(503)
    if job is None:
        abort(404)
    return job


def _serialize_job(job: JobStatusView) -> dict[str, object]:
    return {
        "id": str(job.id),
        "status": job.status,
        "attempts": [
            {
                "phase": attempt.phase,
                "outcome": attempt.outcome,
                "started_at": attempt.started_at.isoformat(),
                "finished_at": (
                    attempt.finished_at.isoformat() if attempt.finished_at is not None else None
                ),
            }
            for attempt in job.attempts
        ],
    }


def main() -> None:
    from lr4_foundation.bootstrap import create_readiness, pooled_job_status
    from lr4_foundation.config import Settings

    settings = Settings.from_environment()
    https_origin = os.environ.get("HTTPS_ORIGIN", "https://localhost:8443")
    tls_cert_file = os.environ.get("TLS_CERT_FILE")
    tls_key_file = os.environ.get("TLS_KEY_FILE")
    if not tls_cert_file or not tls_key_file:
        raise RuntimeError("TLS_CERT_FILE and TLS_KEY_FILE are required")
    parsed_origin = urlsplit(https_origin)
    https_port = parsed_origin.port or 443
    with pooled_job_status(settings.database_url) as job_status:
        app = create_app(
            create_readiness(settings.database_url),
            job_status,
            https_origin=https_origin,
        )
        config = Config()
        config.bind = [f"{settings.app_host}:{https_port}"]
        config.insecure_bind = [f"{settings.app_host}:{settings.app_port}"]
        config.certfile = tls_cert_file
        config.keyfile = tls_key_file
        config.backlog = 1024
        config.max_app_queue_size = 10
        config.graceful_timeout = 30
        asyncio.run(serve(app, config, mode="wsgi"))


if __name__ == "__main__":
    main()
