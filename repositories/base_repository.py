"""
BaseRepository — shared connection-access behavior for all repositories.

Per architecture Section 3: repositories are the only layer that touches
SQL, and the only layer that emits data-change signals. Subclassing
QObject here is what makes Qt signals possible on repository instances —
this is not a UI dependency; QtCore.QObject/Signal are headless.

Kept intentionally minimal: only what is actually shared right now
(connection access via database/connection.py:get_connection()). No
speculative CRUD scaffolding — each repository defines its own queries
against its own table.
"""

from __future__ import annotations

from PySide6.QtCore import QObject

from database.connection import get_connection


class BaseRepository(QObject):
    """Base class for all repositories. Provides connection access only."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

    def _get_connection(self):
        """
        Open a new connection for a single operation. Per
        database/connection.py's own design, each call returns a fresh
        connection that the caller is responsible for closing — repository
        methods close it themselves after each operation rather than
        holding one open for the repository's lifetime.
        """
        return get_connection()
