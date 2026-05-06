"""
ClothingItem — plain data model mirroring the clothing_items table.

Field set and types match database/schema.sql exactly. This is a pure
data container with no database access and no Qt dependency — repositories
(ClothingRepository) are responsible for converting between sqlite3.Row
objects and ClothingItem instances. No business logic lives here.
"""

from __future__ import annotations

from dataclasses import dataclass

from models.enums import BackgroundRemovalStatus


@dataclass
class ClothingItem:
    id: int | None  # None for an item not yet persisted
    category_id: int
    name: str
    brand: str | None = None
    color: str | None = None
    size: str | None = None
    price: float | None = None
    purchase_date: str | None = None
    notes: str | None = None
    original_image_path: str | None = None
    processed_image_path: str | None = None
    thumbnail_path: str | None = None
    background_removal_status: BackgroundRemovalStatus = BackgroundRemovalStatus.PENDING
    is_favorite: bool = False
    wear_count: int = 0
    is_in_laundry: bool = False
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row) -> "ClothingItem":
        """Build a ClothingItem from a sqlite3.Row (row_factory = sqlite3.Row)."""
        return cls(
            id=row["id"],
            category_id=row["category_id"],
            name=row["name"],
            brand=row["brand"],
            color=row["color"],
            size=row["size"],
            price=row["price"],
            purchase_date=row["purchase_date"],
            notes=row["notes"],
            original_image_path=row["original_image_path"],
            processed_image_path=row["processed_image_path"],
            thumbnail_path=row["thumbnail_path"],
            background_removal_status=BackgroundRemovalStatus(row["background_removal_status"]),
            is_favorite=bool(row["is_favorite"]),
            wear_count=row["wear_count"],
            is_in_laundry=bool(row["is_in_laundry"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
