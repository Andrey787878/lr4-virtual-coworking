"""Отдельный процесс обработки устойчивой очереди."""

import argparse
import logging
import os
import signal
from threading import Event
from uuid import uuid4

from lr4_foundation.application.outbox import ProcessOne
from lr4_foundation.bootstrap import create_readiness
from lr4_foundation.config import Settings
from lr4_foundation.infrastructure.demo_adapter import PostgresDemoAdapter
from lr4_foundation.infrastructure.outbox_postgres import PostgresOutboxRepository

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
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="process at most one available job")
    parser.add_argument("--demo", action="store_true", help="enable the demonstration adapter")
    args = parser.parse_args()
    consumers = {}
    if args.demo:
        consumers["demo"] = PostgresDemoAdapter(
            settings.database_url,
            drop_ack_once=os.environ.get("LR4_DEMO_DROP_ACK_ONCE") == "1",
        )
    runner = ProcessOne(
        PostgresOutboxRepository(settings.database_url),
        consumers,
    )
    logger.info("Worker ready; schema version %s", result.schema_version)
    owner = f"worker-{uuid4()}"
    if args.once:
        processed = runner.execute(owner)
        logger.info("Worker pass complete; processed=%s", processed)
        return
    while not stop.is_set():
        if not runner.execute(owner):
            stop.wait(settings.worker_poll_seconds)


if __name__ == "__main__":
    main()
