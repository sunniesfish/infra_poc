"""create canvas"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "stamps",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("nickname", sa.String(20), nullable=False),
        sa.Column("shape", sa.String(20), nullable=False),
        sa.Column("text", sa.String(12)),
        sa.Column("x", sa.SmallInteger, nullable=False),
        sa.Column("y", sa.SmallInteger, nullable=False),
        sa.Column("color", sa.SmallInteger, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "pixels",
        sa.Column("x", sa.SmallInteger, primary_key=True),
        sa.Column("y", sa.SmallInteger, primary_key=True),
        sa.Column("color", sa.SmallInteger, nullable=False, server_default="0"),
        sa.Column("stamp_id", sa.BigInteger),
    )
    op.execute(
        "INSERT INTO pixels (x, y) SELECT x, y FROM generate_series(0, 199) AS x, generate_series(0, 199) AS y"
    )


def downgrade() -> None:
    op.drop_table("pixels")
    op.drop_table("stamps")
