"""
OutfitLogRepository — read/write against the outfit_log table.

Per architecture: emits outfit_logged(date_str) on every successful
upsert. Only OutfitService should call upsert() — no other layer writes
to outfit_log (Section 6.2: "Only Today's Outfit logging affects
wear_count and history").

The UNIQUE INDEX on logged_date enforces one entry per day at the DB
level. The upsert uses INSERT OR REPLACE so editing today's outfit never
creates a duplicate row.
"""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Signal

from models.outfit_log import OutfitLog
from repositories.base_repository import BaseRepository


class OutfitLogRepository(BaseRepository):
    """Read/write for outfit_log. Emits outfit_logged on every upsert."""

    outfit_logged = Signal(str)   # emits the logged_date string (YYYY-MM-DD)

    def get_today(self) -> OutfitLog | None:
        """Return today's OutfitLog entry, or None if not yet logged."""
        return self.get_by_date(date.today().isoformat())

    def get_by_date(self, logged_date: str) -> OutfitLog | None:
        connection = self._get_connection()
        try:
            row = connection.execute(
                "SELECT * FROM outfit_log WHERE logged_date = ?;",
                (logged_date,),
            ).fetchone()
        finally:
            connection.close()
        return OutfitLog.from_row(row) if row is not None else None

    def upsert(
        self,
        logged_date: str,
        top_id: int | None,
        bottom_id: int | None,
        shoes_id: int | None,
        handbag_id: int | None,
    ) -> OutfitLog:
        """
        Insert or replace the outfit entry for logged_date. The UNIQUE
        INDEX on logged_date + INSERT OR REPLACE together guarantee
        exactly one row per day with no duplicates.
        Returns the new/updated OutfitLog.
        """
        connection = self._get_connection()
        try:
            connection.execute(
                """
                INSERT INTO outfit_log
                    (logged_date, top_id, bottom_id, shoes_id, handbag_id,
                     updated_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
                ON CONFLICT(logged_date) DO UPDATE SET
                    top_id     = excluded.top_id,
                    bottom_id  = excluded.bottom_id,
                    shoes_id   = excluded.shoes_id,
                    handbag_id = excluded.handbag_id,
                    updated_at = datetime('now');
                """,
                (logged_date, top_id, bottom_id, shoes_id, handbag_id),
            )
            connection.commit()
        finally:
            connection.close()

        self.outfit_logged.emit(logged_date)
        return self.get_by_date(logged_date)
