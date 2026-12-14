"""Add education.is_pending_review and education.source (item 105).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-13

A résumé import kept roles and skills and dropped education: the extraction call was
told to ignore it and nothing stored it (`docs/dev/diagnosis/education-import.md`). The
import now stores what it finds as rows waiting for review, which needs the review flag
the other corpus entities already carry, and a `source` to say where a row came from.

Existing rows: every one comes up accepted (`is_pending_review=0`), because every one was
either typed by the person or seeded from the text they typed in Settings. `source` is
`'manual'`, except the rows the config import wrote, which carry that import's own note
and are marked `'imported'`. That note is the only signature on a row that says where it
came from; a row without it is left `'manual'` and nothing is inferred.

Native ADD COLUMN, guarded on `PRAGMA table_info`, as 0016: revision 0001 builds a new
database from the live models, so there the columns already exist and the guard skips.
No CHECK constraint on `source`: adding one to an existing SQLite table means rebuilding
it (see docs/dev/blast-radius/education-import-review.md, Deferred 1).

`server_default`: SQLite needs one to add a NOT NULL column to a table with rows. The
models declare a Python-side default only, so, as 0016 notes for its own column, a raw
INSERT that omits these columns succeeds on an upgraded database and fails on a new one.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CONFIG_IMPORT_NOTE = "Imported from legacy education_summary%"


def _education_columns(bind: sa.engine.Connection) -> set[str]:
    return {row[1] for row in bind.execute(sa.text("PRAGMA table_info(education)"))}


def upgrade() -> None:
    """Add the two columns (native ADD COLUMN; idempotent) and mark the config-imported rows."""
    bind = op.get_bind()
    columns = _education_columns(bind)
    if "is_pending_review" not in columns:
        op.add_column(
            "education",
            sa.Column("is_pending_review", sa.Integer(), nullable=False, server_default="0"),
        )
    if "source" not in columns:
        op.add_column(
            "education",
            sa.Column("source", sa.String(), nullable=False, server_default="manual"),
        )
        bind.execute(
            sa.text("UPDATE education SET source = 'imported' WHERE notes LIKE :note"),
            {"note": _CONFIG_IMPORT_NOTE},
        )


def downgrade() -> None:
    """Drop the two columns (native DROP COLUMN). Pending rows become ordinary rows."""
    bind = op.get_bind()
    columns = _education_columns(bind)
    if "source" in columns:
        op.drop_column("education", "source")
    if "is_pending_review" in columns:
        op.drop_column("education", "is_pending_review")
