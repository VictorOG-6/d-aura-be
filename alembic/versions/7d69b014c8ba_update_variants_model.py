"""update variants model

Revision ID: 7d69b014c8ba
Revises: 56b251667dab
Create Date: 2026-12-30 16:28:07.490183

ProductSize is enforced in application code; productvariant.size stays VARCHAR.
"""

from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "7d69b014c8ba"
down_revision: Union[str, Sequence[str], None] = "56b251667dab"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No-op: size column already matches models (string values xxs, s, m, ...)."""
    pass


def downgrade() -> None:
    pass