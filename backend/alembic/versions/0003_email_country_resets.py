"""users.email, users.country and the password_resets table

Fresh databases already get these from 0001 (it creates tables from the models), so every step checks first.
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    cols = {c["name"] for c in insp.get_columns("users")}
    with op.batch_alter_table("users") as b:
        if "email" not in cols:
            b.add_column(sa.Column("email", sa.String(254), nullable=True))
            b.create_unique_constraint("uq_users_email", ["email"])
        if "country" not in cols:
            b.add_column(sa.Column("country", sa.String(2), nullable=True))
    if "password_resets" not in insp.get_table_names():
        op.create_table(
            "password_resets",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("expires_at", sa.DateTime, nullable=False),
            sa.Column("created_at", sa.DateTime, nullable=False),
        )


def downgrade() -> None:
    op.drop_table("password_resets")
    with op.batch_alter_table("users") as b:
        b.drop_column("country")
        b.drop_column("email")
