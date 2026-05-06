"""
Application-wide paths and constants.

Per architecture Section 4: this module holds paths and constants only —
no business logic. Theme tokens live in theme/palette.py (Milestone 2),
not here.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Root paths
# ---------------------------------------------------------------------------

# Project root = the wardrobe/ folder containing this file's parent (config/).
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

DATABASE_DIR: Path = PROJECT_ROOT / "database"
DATABASE_PATH: Path = PROJECT_ROOT / "wardrobe.db"
SCHEMA_SQL_PATH: Path = DATABASE_DIR / "schema.sql"
MIGRATIONS_DIR: Path = DATABASE_DIR / "migrations"

ASSETS_DIR: Path = PROJECT_ROOT / "assets"
ICONS_DIR: Path = ASSETS_DIR / "icons"
IMAGES_DIR: Path = ASSETS_DIR / "images"
IMAGES_ORIGINAL_DIR: Path = IMAGES_DIR / "original"
IMAGES_PROCESSED_DIR: Path = IMAGES_DIR / "processed"
IMAGES_THUMBNAILS_DIR: Path = IMAGES_DIR / "thumbnails"
MASCOT_DIR: Path = ASSETS_DIR / "mascot"

# ---------------------------------------------------------------------------
# Window dimensions
# ---------------------------------------------------------------------------
# The architecture specifies a "portrait window, centered, smartphone-
# proportioned" main window but does not prescribe exact pixel dimensions.
# These values are a reasonable default (iPhone-ish portrait ratio) chosen
# for Milestone 1 and are not an architectural decision — revisit freely
# if a specific size is later prescribed.
WINDOW_WIDTH: int = 460
WINDOW_HEIGHT: int = 920

APP_NAME: str = "My Wardrobe"
