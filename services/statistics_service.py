"""
StatisticsService -- computes all 8 statistics metrics defined in
architecture Section 6.5.

Each method performs a SQL aggregation query and returns plain Python
data. No Qt, no UI, independently testable. Results are computed
on-demand (not cached) so they always reflect current database state.

Metrics (Section 6.5):
    1. Most Worn Items
    2. Least Worn Items
    3. Favorite Colors
    4. Number of Clothes per Category
    5. Favorite Items Count
    6. Laundry Count
    7. Recently Added (last 10, sorted by created_at)
    8. Most Worn Category
"""

from __future__ import annotations

from dataclasses import dataclass

from database.connection import get_connection


@dataclass
class NamedCount:
    """Generic name + integer count pair used by multiple metrics."""
    name: str
    count: int


@dataclass
class WornItem:
    """Item with wear count, for Most/Least Worn metrics."""
    item_id: int
    name: str
    category_name: str
    wear_count: int


@dataclass
class RecentItem:
    """Clothing item with category, for Recently Added metric."""
    item_id: int
    name: str
    category_name: str
    created_at: str


class StatisticsService:
    """Computes all 8 statistics metrics from the existing schema."""

    def get_most_worn_items(self, limit: int = 10) -> list[WornItem]:
        """Top items by wear_count (> 0), descending."""
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT ci.id, ci.name, ci.wear_count, c.display_name AS category_name
                FROM clothing_items ci
                JOIN categories c ON ci.category_id = c.id
                WHERE ci.wear_count > 0
                ORDER BY ci.wear_count DESC
                LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        finally:
            connection.close()
        return [
            WornItem(item_id=r["id"], name=r["name"],
                     category_name=r["category_name"], wear_count=r["wear_count"])
            for r in rows
        ]

    def get_least_worn_items(self, limit: int = 10) -> list[WornItem]:
        """Bottom items by wear_count, ascending (includes never-worn)."""
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT ci.id, ci.name, ci.wear_count, c.display_name AS category_name
                FROM clothing_items ci
                JOIN categories c ON ci.category_id = c.id
                ORDER BY ci.wear_count ASC
                LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        finally:
            connection.close()
        return [
            WornItem(item_id=r["id"], name=r["name"],
                     category_name=r["category_name"], wear_count=r["wear_count"])
            for r in rows
        ]

    def get_favorite_colors(self) -> list[NamedCount]:
        """Colors ranked by item count, descending. NULL/empty colors excluded."""
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT color, COUNT(*) AS cnt
                FROM clothing_items
                WHERE color IS NOT NULL AND color != ''
                GROUP BY color
                ORDER BY cnt DESC;
                """
            ).fetchall()
        finally:
            connection.close()
        return [NamedCount(name=r["color"], count=r["cnt"]) for r in rows]

    def get_clothes_per_category(self) -> list[NamedCount]:
        """All 12 categories with item count, in fixed sort_order."""
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT c.display_name, COUNT(ci.id) AS cnt
                FROM categories c
                LEFT JOIN clothing_items ci ON ci.category_id = c.id
                GROUP BY c.id, c.display_name
                ORDER BY c.sort_order;
                """
            ).fetchall()
        finally:
            connection.close()
        return [NamedCount(name=r["display_name"], count=r["cnt"]) for r in rows]

    def get_favorite_count(self) -> int:
        connection = get_connection()
        try:
            return connection.execute(
                "SELECT COUNT(*) FROM clothing_items WHERE is_favorite = 1;"
            ).fetchone()[0]
        finally:
            connection.close()

    def get_laundry_count(self) -> int:
        connection = get_connection()
        try:
            return connection.execute(
                "SELECT COUNT(*) FROM clothing_items WHERE is_in_laundry = 1;"
            ).fetchone()[0]
        finally:
            connection.close()

    def get_recently_added(self, limit: int = 10) -> list[RecentItem]:
        """Last `limit` clothing items by created_at, most recent first."""
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT ci.id, ci.name, ci.created_at, c.display_name AS category_name
                FROM clothing_items ci
                JOIN categories c ON ci.category_id = c.id
                ORDER BY ci.created_at DESC
                LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        finally:
            connection.close()
        return [
            RecentItem(item_id=r["id"], name=r["name"],
                       category_name=r["category_name"], created_at=r["created_at"])
            for r in rows
        ]

    def get_most_worn_category(self) -> NamedCount | None:
        """Category with highest total wear_count sum. None if nothing worn."""
        connection = get_connection()
        try:
            row = connection.execute(
                """
                SELECT c.display_name, SUM(ci.wear_count) AS total_wear
                FROM clothing_items ci
                JOIN categories c ON ci.category_id = c.id
                GROUP BY c.id, c.display_name
                HAVING SUM(ci.wear_count) > 0
                ORDER BY total_wear DESC
                LIMIT 1;
                """
            ).fetchone()
        finally:
            connection.close()
        return NamedCount(name=row["display_name"], count=row["total_wear"]) if row else None

    def get_total_count(self) -> int:
        """Total number of clothing items."""
        connection = get_connection()
        try:
            return connection.execute(
                "SELECT COUNT(*) FROM clothing_items;"
            ).fetchone()[0]
        finally:
            connection.close()
