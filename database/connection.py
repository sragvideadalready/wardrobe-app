"""
SQLite connection management and first-launch bootstrap.

Per architecture Section 3 (Layer Rules): this is the only module that
should ever open a raw sqlite3 connection at the lowest level. Repositories
(Milestone 5+) will use get_connection() rather than opening their own
connections, keeping a single, consistent place where pragmas and bootstrap
behavior are defined.

Responsibilities (Milestone 1 scope only):
- Open/create the SQLite database file.
- Apply the initial schema migration on first run.
- Seed the fixed categories table, idempotently (never re-seeds or
  duplicates on subsequent launches).

No business logic, no signals, no repository classes live here — those
belong to later milestones.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from config.categories_seed import CATEGORY_SEED
from config.settings import DATABASE_PATH, MIGRATIONS_DIR


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """
    Open a SQLite connection with foreign keys enabled.

    Each call returns a new connection. Callers are responsible for closing
    it (or using it as a context manager). Milestone 1 only needs this for
    bootstrap; later milestones (repositories) will manage connection
    lifecycle per their own needs.
    """
    path = db_path or DATABASE_PATH
    connection = sqlite3.connect(str(path))
    connection.execute("PRAGMA foreign_keys = ON;")
    connection.row_factory = sqlite3.Row
    return connection


def _apply_initial_migration(connection: sqlite3.Connection) -> None:
    """
    Apply database/migrations/0001_initial_schema.sql.

    Uses CREATE TABLE IF NOT EXISTS throughout, so calling this on every
    launch is always safe and never destructive.
    """
    migration_path = MIGRATIONS_DIR / "0001_initial_schema.sql"
    sql_text = migration_path.read_text(encoding="utf-8")
    connection.executescript(sql_text)
    connection.commit()


def _seed_categories_if_empty(connection: sqlite3.Connection) -> None:
    """
    Seed the categories table from CATEGORY_SEED, but only if it is
    currently empty.

    This guarantees the Milestone 1 acceptance criterion: closing and
    reopening the app never re-seeds or duplicates categories.
    """
    existing_count = connection.execute(
        "SELECT COUNT(*) FROM categories;"
    ).fetchone()[0]

    if existing_count > 0:
        return

    connection.executemany(
        """
        INSERT INTO categories (slug, display_name, sort_order, icon_path)
        VALUES (:slug, :display_name, :sort_order, :icon_path);
        """,
        CATEGORY_SEED,
    )
    connection.commit()


def _migrate_pants_to_bottoms(connection: sqlite3.Connection) -> None:
    """
    One-time migration: rename the 'Pants' category to 'Bottoms' in any
    existing database. Idempotent — no-op if already renamed.
    The slug is also updated (pants -> bottoms) for consistency.
    Clothing items referencing this category by id are unaffected —
    foreign keys reference id, not slug or display_name.
    """
    connection.execute(
        "UPDATE categories SET display_name = 'Bottoms', slug = 'bottoms' "
        "WHERE slug = 'pants' AND display_name = 'Pants';"
    )
    connection.commit()


def bootstrap_database(db_path: Path | None = None) -> None:
    """
    Ensure the database file exists, the schema is applied, and the fixed
    categories are seeded exactly once.

    Safe to call on every app launch (Milestone 1 acceptance criterion).
    """
    path = db_path or DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection(path)
    try:
        _apply_initial_migration(connection)
        _seed_categories_if_empty(connection)
        _migrate_pants_to_bottoms(connection)
    finally:
        connection.close()
