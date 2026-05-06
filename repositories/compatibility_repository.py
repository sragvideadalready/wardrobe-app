"""
CompatibilityRepository — CRUD against the compatibility table.

Per architecture Section 5 and the schema comment:
"CompatibilityRepository always normalizes pair order before insert/query
and queries both directions (WHERE item_id_a = ? OR item_id_b = ?)."

The table enforces uniqueness via PRIMARY KEY (item_id_a, item_id_b) and
CHECK (item_id_a < item_id_b). This repository normalizes order before
every operation so callers never need to think about which id is smaller.

Emits compatibility_changed(item_id_a, item_id_b, is_linked) on every
mutation, per architecture Section 3: "Repositories emit signals whenever
underlying data changes ... compatibility_changed." Subscribers (notably
CompatibilitySection) use this to update live without polling.
"""

from __future__ import annotations

from PySide6.QtCore import Signal

from models.clothing_item import ClothingItem
from repositories.base_repository import BaseRepository


class CompatibilityRepository(BaseRepository):
    """CRUD for compatibility pairs, emitting compatibility_changed on every write."""

    # Emits (item_id_a, item_id_b, is_linked) where item_id_a < item_id_b always.
    compatibility_changed = Signal(int, int, bool)

    @staticmethod
    def _normalize(a: int, b: int) -> tuple[int, int]:
        """Return (smaller, larger) so the CHECK constraint is always satisfied."""
        return (a, b) if a < b else (b, a)

    def add_link(self, item_id_a: int, item_id_b: int) -> None:
        """
        Create a compatibility link between two items. Uses INSERT OR IGNORE
        for idempotency at the DB level. Business-layer duplicate/self-link
        prevention is in CompatibilityService.
        """
        a, b = self._normalize(item_id_a, item_id_b)
        connection = self._get_connection()
        try:
            connection.execute(
                "INSERT OR IGNORE INTO compatibility (item_id_a, item_id_b) VALUES (?, ?);",
                (a, b),
            )
            connection.commit()
        finally:
            connection.close()
        self.compatibility_changed.emit(a, b, True)

    def remove_link(self, item_id_a: int, item_id_b: int) -> None:
        """Remove the compatibility link between two items, if it exists."""
        a, b = self._normalize(item_id_a, item_id_b)
        connection = self._get_connection()
        try:
            connection.execute(
                "DELETE FROM compatibility WHERE item_id_a = ? AND item_id_b = ?;",
                (a, b),
            )
            connection.commit()
        finally:
            connection.close()
        self.compatibility_changed.emit(a, b, False)

    def are_linked(self, item_id_a: int, item_id_b: int) -> bool:
        """Return True if these two items share a compatibility link."""
        a, b = self._normalize(item_id_a, item_id_b)
        connection = self._get_connection()
        try:
            row = connection.execute(
                "SELECT 1 FROM compatibility WHERE item_id_a = ? AND item_id_b = ?;",
                (a, b),
            ).fetchone()
        finally:
            connection.close()
        return row is not None

    def get_compatible_item_ids(self, item_id: int) -> list[int]:
        """
        Return the ids of all items linked to item_id, querying both
        directions (item_id may appear as item_id_a or item_id_b).
        """
        connection = self._get_connection()
        try:
            rows = connection.execute(
                """
                SELECT item_id_a, item_id_b FROM compatibility
                WHERE item_id_a = ? OR item_id_b = ?;
                """,
                (item_id, item_id),
            ).fetchall()
        finally:
            connection.close()

        result = []
        for row in rows:
            other = row["item_id_b"] if row["item_id_a"] == item_id else row["item_id_a"]
            result.append(other)
        return result

    def get_compatible_items(
        self, item_id: int, clothing_repository
    ) -> list[ClothingItem]:
        """
        Return full ClothingItem objects for all items compatible with
        item_id. Takes a ClothingRepository reference to fetch items by id
        rather than performing a JOIN — keeps each repository focused on
        its own table.
        """
        ids = self.get_compatible_item_ids(item_id)
        items = []
        for iid in ids:
            item = clothing_repository.get_by_id(iid)
            if item is not None:
                items.append(item)
        return items
