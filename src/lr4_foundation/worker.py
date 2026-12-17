"""Отдельный процесс исполнителя; предметные задания здесь не реализуются."""

import logging
import signal
from threading import Event

from lr4_foundation.bootstrap import create_readiness
from lr4_foundation.config import Settings

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = Settings.from_environment()
    result = create_readiness(settings.database_url).execute()
    if not result.ready:
        raise SystemExit("Worker startup blocked: database is unavailable or schema is outdated")

    stop = Event()
    signal.signal(signal.SIGINT, lambda _signum, _frame: stop.set())
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda _signum, _frame: stop.set())
    logger.info("Worker ready; schema version %s", result.schema_version)
    stop.wait()
