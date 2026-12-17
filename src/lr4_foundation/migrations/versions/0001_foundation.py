"""Начальная служебная схема каркаса приложения."""

from alembic import op

from lr4_foundation.schema import SCHEMA_REVISION

revision = SCHEMA_REVISION
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("SELECT 1")


def downgrade() -> None:
    pass
