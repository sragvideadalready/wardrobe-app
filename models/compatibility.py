"""
Compatibility — plain data model mirroring the compatibility table.

The table stores one canonical row per pair with item_id_a < item_id_b.
The model reflects this exactly. CompatibilityRepository is responsible
for normalizing pair order before inserting or querying.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Compatibility:
    item_id_a: int      # always the smaller id
    item_id_b: int      # always the larger id
    created_at: str | None = None

    @classmethod
    def from_row(cls, row) -> "Compatibility":
        return cls(
            item_id_a=row["item_id_a"],
            item_id_b=row["item_id_b"],
            created_at=row["created_at"],
        )
