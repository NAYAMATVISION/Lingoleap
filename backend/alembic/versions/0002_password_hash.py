"""users.password_hash for real accounts

A database created by 0001 after this column was added to the model already has it, so check first.
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}
    if "password_hash" not in cols:
        with op.batch_alter_table("users") as b:
            b.add_column(sa.Column("password_hash", sa.String(256), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as b:
        b.drop_column("password_hash")
