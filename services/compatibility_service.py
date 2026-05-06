"""
CompatibilityService — all bidirectional link business logic.

Per architecture: "All business logic for creating/removing bidirectional
links lives in CompatibilityService, never duplicated in the UI."

The database schema stores only one canonical row per pair (item_id_a <
item_id_b) and CompatibilityRepository queries both directions — so
bidirectionality at the data level is handled by the repository. The
service's responsibility is the business rules:
- Prevent self-links (item linked to itself).
- Prevent duplicate links (link already exists).
- Provide single methods for adding/removing that enforce these rules
  before touching the repository.

No Qt widgets here — pure business logic, independently testable.
"""

from __future__ import annotations

from repositories.clothing_repository import ClothingRepository
from repositories.compatibility_repository import CompatibilityRepository


class CompatibilityService:
    """Business rules for creating and removing compatibility links."""

    def __init__(
        self,
        compatibility_repository: CompatibilityRepository,
        clothing_repository: ClothingRepository,
    ) -> None:
        self._compat_repo = compatibility_repository
        self._clothing_repo = clothing_repository

    def add_link(self, item_id_a: int, item_id_b: int) -> None:
        """
        Create a bidirectional compatibility link between two items.
        Raises ValueError on self-link or duplicate.
        Raises LookupError if either item does not exist.
        """
        if item_id_a == item_id_b:
            raise ValueError("An item cannot be compatible with itself.")

        if self._clothing_repo.get_by_id(item_id_a) is None:
            raise LookupError(f"Clothing item {item_id_a} does not exist.")
        if self._clothing_repo.get_by_id(item_id_b) is None:
            raise LookupError(f"Clothing item {item_id_b} does not exist.")

        if self._compat_repo.are_linked(item_id_a, item_id_b):
            raise ValueError("These items are already linked.")

        self._compat_repo.add_link(item_id_a, item_id_b)

    def remove_link(self, item_id_a: int, item_id_b: int) -> None:
        """Remove a compatibility link. No error if it does not exist."""
        self._compat_repo.remove_link(item_id_a, item_id_b)

    def get_compatible_items(self, item_id: int):
        """Return all ClothingItem objects compatible with item_id."""
        return self._compat_repo.get_compatible_items(item_id, self._clothing_repo)

    def get_compatible_item_ids(self, item_id: int) -> list[int]:
        """Return the ids of all items compatible with item_id."""
        return self._compat_repo.get_compatible_item_ids(item_id)

    # ------------------------------------------------------------------
    # Assisted Outfit Builder — category-aware slot suggestions
    # ------------------------------------------------------------------

    # Categories that act as "tops" (can pair with a bottom, shoes, handbag)
    _TOP_CATEGORIES = frozenset({
        "Oversized Tops", "Crop Tops", "OMG Tops", "Shirts",
        "Short Kurtis", "Long Kurtis", "Sweaters",
    })
    # Categories where no bottom is needed (full-length garments)
    _DRESS_CATEGORIES = frozenset({"Dresses"})
    _BOTTOM_CATEGORIES = frozenset({"Bottoms"})
    _FOOTWEAR_CATEGORIES = frozenset({"Footwear"})
    _HANDBAG_CATEGORIES = frozenset({"Handbags"})

    def get_slot_candidates(
        self,
        seed_item,           # ClothingItem
        clothing_repository, # ClothingRepository
    ) -> "dict[str, list]":
        """
        Return ALL compatible items per slot key, filtered to the correct
        category for each slot — not just the first one. Used by the
        Shuffle feature in OutfitBuilderPage to cycle through options.

        Returns a dict with the same keys as get_assisted_outfit_slots():
            {"top_id": [...], "bottom_id": [...], "shoes_id": [...], "handbag_id": [...]}

        Each value is a list of ClothingItem objects (may be empty).
        The seed item's own slot key maps to an empty list — the seed is
        fixed and should never be shuffled.

        Category rules are identical to get_assisted_outfit_slots() so
        shuffle never picks from the wrong category.
        """
        seed_category = self._get_category_name(seed_item.category_id)
        compatible_items = self._compat_repo.get_compatible_items(
            seed_item.id, clothing_repository
        )

        def all_from_categories(allowed_categories: frozenset) -> list:
            return [
                item for item in compatible_items
                if self._get_category_name(item.category_id) in allowed_categories
            ]

        candidates: dict = {
            "top_id": [], "bottom_id": [], "shoes_id": [], "handbag_id": []
        }

        if seed_category in self._TOP_CATEGORIES:
            candidates["bottom_id"]  = all_from_categories(self._BOTTOM_CATEGORIES)
            candidates["shoes_id"]   = all_from_categories(self._FOOTWEAR_CATEGORIES)
            candidates["handbag_id"] = all_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._DRESS_CATEGORIES:
            candidates["shoes_id"]   = all_from_categories(self._FOOTWEAR_CATEGORIES)
            candidates["handbag_id"] = all_from_categories(self._HANDBAG_CATEGORIES)
            # bottom_id stays [] — Dress never gets a bottom

        elif seed_category in self._BOTTOM_CATEGORIES:
            candidates["top_id"]     = all_from_categories(self._TOP_CATEGORIES)
            candidates["shoes_id"]   = all_from_categories(self._FOOTWEAR_CATEGORIES)
            candidates["handbag_id"] = all_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._FOOTWEAR_CATEGORIES:
            candidates["top_id"]     = all_from_categories(self._TOP_CATEGORIES)
            candidates["bottom_id"]  = all_from_categories(self._BOTTOM_CATEGORIES)
            candidates["handbag_id"] = all_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._HANDBAG_CATEGORIES:
            candidates["top_id"]     = all_from_categories(self._TOP_CATEGORIES)
            candidates["bottom_id"]  = all_from_categories(self._BOTTOM_CATEGORIES)
            candidates["shoes_id"]   = all_from_categories(self._FOOTWEAR_CATEGORIES)

        # For any other category (e.g. Lingerie): all lists stay empty.

        return candidates

    def get_assisted_outfit_slots(
        self,
        seed_item,                  # ClothingItem
        clothing_repository,        # ClothingRepository
    ) -> dict[str, "ClothingItem | None"]:
        """
        Given a seed ClothingItem, return a dict of suggested slot fills
        using ONLY manually-created compatibility links and ONLY items from
        the category appropriate for each slot:

            {"top_id": item_or_None, "bottom_id": item_or_None,
             "shoes_id": item_or_None, "handbag_id": item_or_None}

        The seed item's own slot is not returned (the caller already has it).
        Slots that shouldn't be filled (e.g. Bottom when seed is a Dress)
        are returned as None.

        Selection rule when multiple compatible items exist in the required
        category: the first one in the compatibility list order (which is
        insertion order from the repository). This is deterministic and
        simple — no randomness, no ranking.
        """
        seed_category = self._get_category_name(seed_item.category_id)
        compatible_items = self._compat_repo.get_compatible_items(
            seed_item.id, clothing_repository
        )

        def first_from_categories(allowed_categories: frozenset) -> "ClothingItem | None":
            """Return first compatible item whose category is in allowed_categories."""
            for item in compatible_items:
                cat = self._get_category_name(item.category_id)
                if cat in allowed_categories:
                    return item
            return None

        slots: dict = {"top_id": None, "bottom_id": None,
                       "shoes_id": None, "handbag_id": None}

        if seed_category in self._TOP_CATEGORIES:
            # Seed is a top → suggest bottom, shoes, handbag
            slots["bottom_id"] = first_from_categories(self._BOTTOM_CATEGORIES)
            slots["shoes_id"] = first_from_categories(self._FOOTWEAR_CATEGORIES)
            slots["handbag_id"] = first_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._DRESS_CATEGORIES:
            # Dress → no bottom (dress covers it), suggest shoes + handbag
            slots["bottom_id"] = None   # explicitly no bottom
            slots["shoes_id"] = first_from_categories(self._FOOTWEAR_CATEGORIES)
            slots["handbag_id"] = first_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._BOTTOM_CATEGORIES:
            # Seed is a bottom → suggest top, shoes, handbag
            slots["top_id"] = first_from_categories(self._TOP_CATEGORIES)
            slots["shoes_id"] = first_from_categories(self._FOOTWEAR_CATEGORIES)
            slots["handbag_id"] = first_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._FOOTWEAR_CATEGORIES:
            # Seed is footwear → suggest top, bottom, handbag
            slots["top_id"] = first_from_categories(self._TOP_CATEGORIES)
            slots["bottom_id"] = first_from_categories(self._BOTTOM_CATEGORIES)
            slots["handbag_id"] = first_from_categories(self._HANDBAG_CATEGORIES)

        elif seed_category in self._HANDBAG_CATEGORIES:
            # Seed is a handbag → suggest top, bottom, footwear
            slots["top_id"] = first_from_categories(self._TOP_CATEGORIES)
            slots["bottom_id"] = first_from_categories(self._BOTTOM_CATEGORIES)
            slots["shoes_id"] = first_from_categories(self._FOOTWEAR_CATEGORIES)

        # For any other category (e.g. Lingerie), return all None —
        # no category-aware rule applies.

        return slots

    def _get_category_name(self, category_id: int) -> str:
        """Fetch the display_name for a category id. Ad-hoc query, same
        pattern used throughout the codebase for category reads."""
        from database.connection import get_connection
        connection = get_connection()
        try:
            row = connection.execute(
                "SELECT display_name FROM categories WHERE id = ?;",
                (category_id,),
            ).fetchone()
        finally:
            connection.close()
        return row["display_name"] if row else ""
