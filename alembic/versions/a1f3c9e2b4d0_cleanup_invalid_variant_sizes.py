"""cleanup invalid variant sizes

Revision ID: a1f3c9e2b4d0
Revises: 7d69b014c8ba
Create Date: 2026-12-30

Normalizes legacy size values (e.g. S -> s) and removes invalid rows such as
comma-separated 'S, M, L' that predate the ProductSize enum.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1f3c9e2b4d0"
down_revision: Union[str, Sequence[str], None] = "7d69b014c8ba"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VALID_SIZES: tuple[str, ...] = ("xxs", "xs", "s", "m", "l", "xl", "xxl", "xxxl")


def _split_comma_sizes(raw: str) -> list[str]:
    return [part.strip().lower() for part in raw.split(",") if part.strip()]


def upgrade() -> None:
    bind = op.get_bind()

    rows = bind.execute(
        sa.text(
            "SELECT id, product_id, size, quantity FROM productvariant ORDER BY product_id, id"
        )
    ).mappings().all()

    invalid_ids: list = []
    inserts: list[dict] = []

    for row in rows:
        size_raw = (row["size"] or "").strip()
        size_lower = size_raw.lower()
        variant_id = row["id"]
        product_id = row["product_id"]
        quantity = row["quantity"]

        if size_lower in VALID_SIZES:
            if size_raw != size_lower:
                bind.execute(
                    sa.text("UPDATE productvariant SET size = :size WHERE id = :id"),
                    {"size": size_lower, "id": variant_id},
                )
            continue

        if "," in size_raw:
            parts = _split_comma_sizes(size_raw)
            if parts and all(part in VALID_SIZES for part in parts):
                seen: set[str] = set()
                first_size = True
                for part in parts:
                    if part in seen:
                        continue
                    seen.add(part)
                    inserts.append(
                        {
                            "product_id": product_id,
                            "size": part,
                            # Keep stock on the first size; admin can rebalance others.
                            "quantity": quantity if first_size else 0,
                        }
                    )
                    first_size = False
            invalid_ids.append(variant_id)
            continue

        invalid_ids.append(variant_id)

    if invalid_ids:
        bind.execute(
            sa.text(
                "UPDATE cartitem SET product_variant_id = NULL "
                "WHERE product_variant_id = ANY(:ids)"
            ),
            {"ids": invalid_ids},
        )
        bind.execute(
            sa.text(
                "UPDATE orderitem SET product_variant_id = NULL "
                "WHERE product_variant_id = ANY(:ids)"
            ),
            {"ids": invalid_ids},
        )
        bind.execute(
            sa.text("DELETE FROM productvariant WHERE id = ANY(:ids)"),
            {"ids": invalid_ids},
        )

    for item in inserts:
        exists = bind.execute(
            sa.text(
                "SELECT 1 FROM productvariant "
                "WHERE product_id = :product_id AND size = :size"
            ),
            {"product_id": item["product_id"], "size": item["size"]},
        ).first()
        if exists:
            continue
        bind.execute(
            sa.text(
                "INSERT INTO productvariant (id, product_id, size, quantity) "
                "VALUES (gen_random_uuid(), :product_id, :size, :quantity)"
            ),
            item,
        )

    bind.execute(
        sa.text(
            """
            UPDATE product p
            SET quantity = COALESCE(
                (
                    SELECT SUM(pv.quantity)
                    FROM productvariant pv
                    WHERE pv.product_id = p.id
                ),
                0
            )
            """
        )
    )


def downgrade() -> None:
    """Data cleanup is not reversible."""
    pass