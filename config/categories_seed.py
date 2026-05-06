"""
Fixed category seed data for WardrobeOS.

Per the architecture (Section 5 — categories table) and explicit user
confirmation during Milestone 1 scoping: categories are fixed at the
database level. Users cannot create, rename, delete, or reorder them
through the application. Names are display labels chosen by the user
and must be stored/displayed verbatim — never sanitized, renamed, or
alphabetically reordered.

CATEGORY_SEED order below IS the canonical sort_order. Do not reorder
this list to "tidy" it — the order is intentional and approved.
"""

from __future__ import annotations

from typing import TypedDict


class CategorySeed(TypedDict):
    slug: str
    display_name: str
    sort_order: int
    icon_path: str | None


# (slug, display_name) — display_name is verbatim, exactly as approved.
# slug is a stable internal key derived from display_name, used for lookups
# that must survive any future display-name edits (display names are fixed
# for V1, but the slug/display split future-proofs this without requiring
# a schema change).
_CATEGORY_NAMES: list[str] = [
    "Oversized Tops",
    "Crop Tops",
    "OMG Tops",
    "Shirts",
    "Short Kurtis",
    "Long Kurtis",
    "Bottoms",
    "Dresses",
    "Sweaters",
    "Footwear",
    "Handbags",
    "Lingerie",
]


def _slugify(display_name: str) -> str:
    """Stable internal key, e.g. 'OMG Tops' -> 'omg_tops'."""
    return display_name.strip().lower().replace(" ", "_")


CATEGORY_SEED: list[CategorySeed] = [
    {
        "slug": _slugify(name),
        "display_name": name,
        "sort_order": index,
        "icon_path": None,
    }
    for index, name in enumerate(_CATEGORY_NAMES)
]
