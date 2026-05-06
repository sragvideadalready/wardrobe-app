"""
ClothingRepository — full CRUD against clothing_items, with signals.

Per architecture Section 3: "Repositories emit signals whenever underlying
data changes (e.g. item_added, item_updated, item_deleted,
favorite_changed)." No UI code references SQL directly, ever — this
repository is the only place that does.

No business logic beyond straightforward CRUD lives here. Anything
business-level (e.g. wear_count delta math, compatibility bidirectional
sync) belongs in a Service (Milestone 12A+/14B), not in this repository.
"""

from __future__ import annotations

from PySide6.QtCore import Signal

from models.clothing_item import ClothingItem
from repositories.base_repository import BaseRepository


class ClothingRepository(BaseRepository):
    """CRUD operations on clothing_items, emitting signals on every mutation."""

    item_added = Signal(int)        # emits the new item's id
    item_updated = Signal(int)      # emits the updated item's id
    item_deleted = Signal(int)      # emits the deleted item's id
    favorite_changed = Signal(int, bool)  # emits (item_id, new_is_favorite)

    def create(self, item: ClothingItem) -> int:
        """
        Insert a new clothing item. Returns the new row's id.
        item.id is ignored on input (AUTOINCREMENT assigns it).
        """
        connection = self._get_connection()
        try:
            cursor = connection.execute(
                """
                INSERT INTO clothing_items (
                    category_id, name, brand, color, size, price,
                    purchase_date, notes, original_image_path,
                    processed_image_path, thumbnail_path,
                    background_removal_status, is_favorite, wear_count,
                    is_in_laundry
                ) VALUES (
                    :category_id, :name, :brand, :color, :size, :price,
                    :purchase_date, :notes, :original_image_path,
                    :processed_image_path, :thumbnail_path,
                    :background_removal_status, :is_favorite, :wear_count,
                    :is_in_laundry
                );
                """,
                {
                    "category_id": item.category_id,
                    "name": item.name,
                    "brand": item.brand,
                    "color": item.color,
                    "size": item.size,
                    "price": item.price,
                    "purchase_date": item.purchase_date,
                    "notes": item.notes,
                    "original_image_path": item.original_image_path,
                    "processed_image_path": item.processed_image_path,
                    "thumbnail_path": item.thumbnail_path,
                    "background_removal_status": item.background_removal_status.value,
                    "is_favorite": int(item.is_favorite),
                    "wear_count": item.wear_count,
                    "is_in_laundry": int(item.is_in_laundry),
                },
            )
            connection.commit()
            new_id = cursor.lastrowid
        finally:
            connection.close()

        self.item_added.emit(new_id)
        return new_id

    def get_by_id(self, item_id: int) -> ClothingItem | None:
        connection = self._get_connection()
        try:
            row = connection.execute(
                "SELECT * FROM clothing_items WHERE id = ?;", (item_id,)
            ).fetchone()
        finally:
            connection.close()

        return ClothingItem.from_row(row) if row is not None else None

    def increment_wear_count(self, item_id: int) -> None:
        """
        Increment wear_count by 1 for the given item. wear_count is a
        stored, authoritative column incremented only by OutfitService
        (architecture Section 6.1). Emits item_updated so any displaying
        widget can react. Silently no-ops if the item does not exist.
        """
        connection = self._get_connection()
        try:
            connection.execute(
                "UPDATE clothing_items SET wear_count = wear_count + 1, "
                "updated_at = datetime('now') WHERE id = ?;",
                (item_id,),
            )
            connection.commit()
        finally:
            connection.close()
        self.item_updated.emit(item_id)

    def decrement_wear_count(self, item_id: int) -> None:
        """
        Decrement wear_count by 1 (floor 0) for the given item. Same rules
        as increment_wear_count. The MAX(0, ...) guard prevents wear_count
        going negative if data is inconsistent.
        """
        connection = self._get_connection()
        try:
            connection.execute(
                "UPDATE clothing_items SET "
                "wear_count = MAX(0, wear_count - 1), "
                "updated_at = datetime('now') WHERE id = ?;",
                (item_id,),
            )
            connection.commit()
        finally:
            connection.close()
        self.item_updated.emit(item_id)

    def get_in_laundry(self) -> list[ClothingItem]:
        """Return all items where is_in_laundry = 1, ordered by created_at."""
        connection = self._get_connection()
        try:
            rows = connection.execute(
                "SELECT * FROM clothing_items WHERE is_in_laundry = 1 ORDER BY created_at;"
            ).fetchall()
        finally:
            connection.close()
        return [ClothingItem.from_row(row) for row in rows]

    def set_in_laundry(self, item_id: int, is_in_laundry: bool) -> None:
        """
        Toggle is_in_laundry for a single item without touching any other
        field. Emits item_updated so LaundryPage and any other subscriber
        can react immediately without polling.
        """
        connection = self._get_connection()
        try:
            connection.execute(
                "UPDATE clothing_items SET is_in_laundry = ?, updated_at = datetime('now') WHERE id = ?;",
                (int(is_in_laundry), item_id),
            )
            connection.commit()
        finally:
            connection.close()
        self.item_updated.emit(item_id)

    def get_favorites(self) -> list[ClothingItem]:
        """Return all items where is_favorite = 1, ordered by created_at."""
        connection = self._get_connection()
        try:
            rows = connection.execute(
                "SELECT * FROM clothing_items WHERE is_favorite = 1 ORDER BY created_at;"
            ).fetchall()
        finally:
            connection.close()
        return [ClothingItem.from_row(row) for row in rows]

    def get_by_category(self, category_id: int) -> list[ClothingItem]:
        connection = self._get_connection()
        try:
            rows = connection.execute(
                "SELECT * FROM clothing_items WHERE category_id = ? ORDER BY created_at;",
                (category_id,),
            ).fetchall()
        finally:
            connection.close()

        return [ClothingItem.from_row(row) for row in rows]

    def get_all(self) -> list[ClothingItem]:
        connection = self._get_connection()
        try:
            rows = connection.execute(
                "SELECT * FROM clothing_items ORDER BY created_at;"
            ).fetchall()
        finally:
            connection.close()

        return [ClothingItem.from_row(row) for row in rows]

    def update(self, item: ClothingItem) -> None:
        """
        Update an existing clothing item by id. item.id must be set.
        Always bumps updated_at to the current time.
        """
        if item.id is None:
            raise ValueError("Cannot update a ClothingItem with id=None")

        connection = self._get_connection()
        try:
            connection.execute(
                """
                UPDATE clothing_items SET
                    category_id = :category_id,
                    name = :name,
                    brand = :brand,
                    color = :color,
                    size = :size,
                    price = :price,
                    purchase_date = :purchase_date,
                    notes = :notes,
                    original_image_path = :original_image_path,
                    processed_image_path = :processed_image_path,
                    thumbnail_path = :thumbnail_path,
                    background_removal_status = :background_removal_status,
                    is_favorite = :is_favorite,
                    wear_count = :wear_count,
                    is_in_laundry = :is_in_laundry,
                    updated_at = datetime('now')
                WHERE id = :id;
                """,
                {
                    "id": item.id,
                    "category_id": item.category_id,
                    "name": item.name,
                    "brand": item.brand,
                    "color": item.color,
                    "size": item.size,
                    "price": item.price,
                    "purchase_date": item.purchase_date,
                    "notes": item.notes,
                    "original_image_path": item.original_image_path,
                    "processed_image_path": item.processed_image_path,
                    "thumbnail_path": item.thumbnail_path,
                    "background_removal_status": item.background_removal_status.value,
                    "is_favorite": int(item.is_favorite),
                    "wear_count": item.wear_count,
                    "is_in_laundry": int(item.is_in_laundry),
                },
            )
            connection.commit()
        finally:
            connection.close()

        self.item_updated.emit(item.id)

    def delete(self, item_id: int) -> None:
        """
        Delete a clothing item by id. Cascades into compatibility per
        ON DELETE CASCADE (database/schema.sql); sets outfit_log
        references to NULL per ON DELETE SET NULL. Both are enforced at
        the schema level, not duplicated here.
        """
        connection = self._get_connection()
        try:
            connection.execute("DELETE FROM clothing_items WHERE id = ?;", (item_id,))
            connection.commit()
        finally:
            connection.close()

        self.item_deleted.emit(item_id)

    def set_favorite(self, item_id: int, is_favorite: bool) -> None:
        """
        Toggle is_favorite for a single item without touching any other
        field. Emits favorite_changed in addition to item_updated, since
        UI consumers (e.g. a Favorites page) care specifically about this
        change without needing to re-derive it from a generic update.
        """
        connection = self._get_connection()
        try:
            connection.execute(
                "UPDATE clothing_items SET is_favorite = ?, updated_at = datetime('now') WHERE id = ?;",
                (int(is_favorite), item_id),
            )
            connection.commit()
        finally:
            connection.close()

        self.favorite_changed.emit(item_id, is_favorite)
        self.item_updated.emit(item_id)
