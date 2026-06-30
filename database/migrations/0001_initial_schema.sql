-- WardrobeOS Database Schema
-- Source of truth: WardrobeOS Finalized Architecture v1.1, Section 5.
-- Do not alter table shapes, constraints, or column names without an
-- explicit architecture revision. This file is executed on first launch
-- to bootstrap a fresh database (see database/connection.py).

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- categories
-- Fixed at this time. Users cannot create new categories; they can only add
-- clothing items within existing categories. Category names (including
-- "OMG Tops") are stored and displayed exactly as defined — never sanitized
-- or renamed by the application.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    slug            TEXT NOT NULL UNIQUE,      -- stable internal key, e.g. 'omg_tops'
    display_name    TEXT NOT NULL,             -- exact user-facing name, e.g. 'OMG Tops'
    sort_order      INTEGER NOT NULL DEFAULT 0,
    icon_path       TEXT
);

-- ---------------------------------------------------------------------------
-- clothing_items
-- wear_count is a stored, authoritative column — incremented/decremented
-- directly by OutfitService, never recalculated from outfit_log.
-- is_in_laundry is purely informational and never restricts selection.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clothing_items (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id         INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    name                TEXT NOT NULL,
    brand               TEXT,
    color               TEXT,
    size                TEXT,
    price               REAL,
    purchase_date       TEXT,
    notes               TEXT,
    original_image_path    TEXT,
    processed_image_path   TEXT,
    thumbnail_path          TEXT,
    background_removal_status TEXT NOT NULL DEFAULT 'pending'
                        CHECK (background_removal_status IN ('pending','success','failed')),
    is_favorite         INTEGER NOT NULL DEFAULT 0 CHECK (is_favorite IN (0,1)),
    wear_count          INTEGER NOT NULL DEFAULT 0,   -- stored counter, NOT derived
    is_in_laundry       INTEGER NOT NULL DEFAULT 0 CHECK (is_in_laundry IN (0,1)),
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_clothing_category ON clothing_items(category_id);
CREATE INDEX IF NOT EXISTS idx_clothing_favorite ON clothing_items(is_favorite);

-- ---------------------------------------------------------------------------
-- compatibility
-- Plain symmetric pairs, no metadata, uniqueness enforced at the DB level.
-- CompatibilityRepository always normalizes pair order before insert/query
-- and queries both directions (WHERE item_id_a = ? OR item_id_b = ?).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS compatibility (
    item_id_a   INTEGER NOT NULL REFERENCES clothing_items(id) ON DELETE CASCADE,
    item_id_b   INTEGER NOT NULL REFERENCES clothing_items(id) ON DELETE CASCADE,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (item_id_a, item_id_b),
    CHECK (item_id_a < item_id_b)   -- one canonical row per pair
);

-- ---------------------------------------------------------------------------
-- outfit_log
-- Internal implementation detail. One entry per calendar day, upserted.
-- ON DELETE SET NULL ensures deleting a clothing item never blocks deletion
-- because of history.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS outfit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    logged_date  TEXT NOT NULL,
    top_id       INTEGER REFERENCES clothing_items(id) ON DELETE SET NULL,
    bottom_id    INTEGER REFERENCES clothing_items(id) ON DELETE SET NULL,
    shoes_id     INTEGER REFERENCES clothing_items(id) ON DELETE SET NULL,
    handbag_id   INTEGER REFERENCES clothing_items(id) ON DELETE SET NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_outfit_log_date ON outfit_log(logged_date);

-- ---------------------------------------------------------------------------
-- app_settings
-- Simple key/value store. Theme choice (Milestone 2) persists here.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS app_settings (
    key     TEXT PRIMARY KEY,
    value   TEXT
);
