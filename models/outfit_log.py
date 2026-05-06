"""
OutfitLog — plain data model mirroring the outfit_log table.

One entry per calendar day (enforced by UNIQUE INDEX on logged_date).
All four item slots are nullable: top_id, bottom_id, shoes_id are
expected to be filled; handbag_id is explicitly optional.

ON DELETE SET NULL means any slot may be None after its clothing item
was deleted — consumers must handle None gracefully (Section 6.3).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class OutfitLog:
    id: int | None
    logged_date: str           # ISO date string: YYYY-MM-DD
    top_id: int | None = None
    bottom_id: int | None = None
    shoes_id: int | None = None
    handbag_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row) -> "OutfitLog":
        return cls(
            id=row["id"],
            logged_date=row["logged_date"],
            top_id=row["top_id"],
            bottom_id=row["bottom_id"],
            shoes_id=row["shoes_id"],
            handbag_id=row["handbag_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
