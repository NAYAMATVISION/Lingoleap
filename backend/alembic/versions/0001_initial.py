"""initial schema (all tables of dossier section 5.2 plus tutor_cache)

The first revision builds the tables from the model metadata so the migration
can never drift from the models. Later revisions should be explicit.
"""
from alembic import op

import app.models  # noqa: F401
from app.core.db import Base

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
