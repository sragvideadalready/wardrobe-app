"""
Synthetic ClothingItem data generator for Milestone 6 verification.

Per explicit instruction: "The ClothingSelectionGrid should use synthetic
dummy ClothingItem objects generated in code for verification. Do not
insert test data into the SQLite database." These objects exist purely
in memory — id values are fake (negative, to make it visually obvious
they are not real database rows) and nothing here ever calls
ClothingRepository.create() or touches database/connection.py.
"""

from __future__ import annotations

from models.clothing_item import ClothingItem
from models.enums import BackgroundRemovalStatus

_NAMES = [
    "Floral Wrap Dress", "Linen Button-Up", "Pleated Midi Skirt",
    "Cropped Denim Jacket", "Silk Slip Dress", "Striped Cotton Tee",
    "Velvet Blazer", "High-Waist Trousers", "Knit Cardigan",
    "Satin Camisole", "Plaid Mini Skirt", "Oversized Hoodie",
]
_BRANDS = ["Zara", "H&M", "Mango", "Uniqlo", "& Other Stories", "COS", "Reformation"]
_SIZES = ["XS", "S", "M", "L", "XL"]


def generate_synthetic_clothing_items(count: int = 150) -> list[ClothingItem]:
    """
    Generate `count` in-memory ClothingItem objects with synthetic data,
    cycling through a small pool of names/brands/sizes for variety. Ids
    are negative and sequential (-1, -2, ...) so they can never collide
    with real database-assigned ids and are visually identifiable as
    synthetic if ever logged or inspected.
    """
    items: list[ClothingItem] = []
    for i in range(count):
        name = _NAMES[i % len(_NAMES)]
        brand = _BRANDS[i % len(_BRANDS)]
        size = _SIZES[i % len(_SIZES)]
        price = round(15.0 + (i % 12) * 7.5, 2)
        is_favorite = (i % 5 == 0)

        items.append(
            ClothingItem(
                id=-(i + 1),
                category_id=1,  # arbitrary; not written to the database
                name=f"{name} #{i + 1}",
                brand=brand,
                color=None,
                size=size,
                price=price,
                purchase_date=None,
                notes=None,
                original_image_path=None,
                processed_image_path=None,
                thumbnail_path=None,
                background_removal_status=BackgroundRemovalStatus.PENDING,
                is_favorite=is_favorite,
                wear_count=0,
                is_in_laundry=False,
                created_at=None,
                updated_at=None,
            )
        )
    return items
