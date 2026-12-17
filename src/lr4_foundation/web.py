"""Flask-адаптер веб-процесса."""

from flask import Flask, jsonify

from lr4_foundation import __version__
from lr4_foundation.application.readiness import CheckReadiness


def create_app(readiness: CheckReadiness) -> Flask:
    app = Flask(__name__)

    @app.get("/health/ready")
    def ready():
        result = readiness.execute()
        status = 200 if result.ready else 503
        return jsonify(
            ready=result.ready,
            application_version=__version__,
            schema_version=result.schema_version,
        ), status

    return app


def main() -> None:
    from lr4_foundation.bootstrap import create_readiness
    from lr4_foundation.config import Settings

    settings = Settings.from_environment()
    create_app(create_readiness(settings.database_url)).run(
        host=settings.app_host,
        port=settings.app_port,
        debug=False,
        use_reloader=False,
    )
