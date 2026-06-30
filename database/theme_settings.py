"""
Theme persistence — reads/writes the 'theme_mode' key in app_settings.

Procedural, not a Repository class — consistent with Milestone 1's
database/connection.py pattern. Repository classes begin at Milestone 5
(ClothingRepository) per the roadmap; introducing one here would be
getting ahead of the approved sequencing. This module simply reuses
database/connection.py:get_connection(), the same as any other consumer
of the database layer would.

app_settings key/value, as confirmed by the user:
    key   = 'theme_mode'
    value = 'light' | 'dark'
"""

from __future__ import annotations

from database.connection import get_connection

THEME_MODE_KEY = "theme_mode"
DEFAULT_THEME_MODE = "light"


def get_theme_mode() -> str:
    """
    Return the persisted theme_mode, defaulting to 'light' if no value has
    ever been saved (e.g. first launch, before the user has toggled theme).
    """
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT value FROM app_settings WHERE key = ?;",
            (THEME_MODE_KEY,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        return DEFAULT_THEME_MODE
    return row["value"]


def set_theme_mode(theme_mode: str) -> None:
    """
    Persist the given theme_mode ('light' or 'dark') to app_settings.
    Upserts — safe to call repeatedly without creating duplicate rows.
    """
    if theme_mode not in ("light", "dark"):
        raise ValueError(f"Invalid theme_mode: {theme_mode!r} (expected 'light' or 'dark')")

    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO app_settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value;
            """,
            (THEME_MODE_KEY, theme_mode),
        )
        connection.commit()
    finally:
        connection.close()
