"""Версионируемая схема и команда миграции."""

from pathlib import Path

from alembic import command
from alembic.config import Config

from lr4_foundation.config import Settings


def upgrade_database(database_url: str, revision: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parent))
    sqlalchemy_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    sqlalchemy_url = sqlalchemy_url.replace("postgres://", "postgresql+psycopg://", 1)
    config.set_main_option("sqlalchemy.url", sqlalchemy_url.replace("%", "%%"))
    command.upgrade(config, revision)


def main() -> None:
    settings = Settings.from_environment()
    upgrade_database(settings.database_url)
