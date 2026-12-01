"""Add CVSS and remediation tracking columns to findings.

Revision ID: 0002_add_cvss_and_remediation
Revises: 0001_initial_schema
Create Date: 2026-12-01 21:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_add_cvss_and_remediation"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("findings", schema=None) as batch_op:
        batch_op.add_column(sa.Column("cvss_vector", sa.String(length=128), nullable=True))
        batch_op.add_column(sa.Column("cvss_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("cvss_severity", sa.String(length=16), nullable=True))
        batch_op.add_column(sa.Column("remediation_status", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("remediation_note", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("resolved_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("findings", schema=None) as batch_op:
        batch_op.drop_column("resolved_at")
        batch_op.drop_column("remediation_note")
        batch_op.drop_column("remediation_status")
        batch_op.drop_column("cvss_severity")
        batch_op.drop_column("cvss_score")
        batch_op.drop_column("cvss_vector")
