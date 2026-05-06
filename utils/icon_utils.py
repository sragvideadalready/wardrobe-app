"""
icon_utils.py -- single shared icon-loading utility.

Every widget that needs an icon calls get_icon() or apply_icon() from
here. No other file contains a path string to assets/icons/. This is
the only place where icon filenames are defined.

Design:
- Icons are SVGs in assets/icons/ (24x24 viewBox, stroke="currentColor").
- get_icon(name) returns a QIcon loaded from disk each call.  Qt's internal
  QPixmapCache handles the actual caching transparently.
- If the file is missing, returns an empty QIcon() so the button still
  renders -- any existing text label remains visible as the fallback.
- apply_icon(button, name, size) and apply_icon_only(...) set icon + size
  on a QPushButton in one call, keeping all three concerns in one place.

Canonical icon names (without .svg extension):
    back, home, edit, delete, close, add
    heart_empty, heart_filled
    camera, export, backup, restore
    sun, moon
"""

from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QPushButton

from config.settings import ICONS_DIR

# Rendered sizes used consistently across the application.
ICON_SIZE_DEFAULT = QSize(18, 18)   # action buttons alongside text
ICON_SIZE_SMALL = QSize(14, 14)     # compact inline buttons (chip remove)
ICON_SIZE_HEART = QSize(20, 20)     # favorite heart (icon-only)


def get_icon(name: str) -> QIcon:
    """
    Return a QIcon for the given icon name (no extension).
    Looks for assets/icons/<name>.svg.
    Returns an empty QIcon() if the file does not exist so callers
    degrade gracefully -- the button's text label remains as fallback.
    """
    path = ICONS_DIR / f"{name}.svg"
    if not path.exists():
        return QIcon()
    return QIcon(str(path))


def apply_icon(
    button: QPushButton,
    name: str,
    size: QSize = ICON_SIZE_DEFAULT,
) -> None:
    """
    Set icon + icon size on a QPushButton.
    Leaves any existing button text intact (icon appears to the left of
    the text).  If the icon file is missing, the button is unchanged.
    """
    icon = get_icon(name)
    if icon.isNull():
        return
    button.setIcon(icon)
    button.setIconSize(size)


def apply_icon_only(
    button: QPushButton,
    name: str,
    size: QSize = ICON_SIZE_DEFAULT,
) -> None:
    """
    Set icon, clear text, set icon size.
    For purely visual buttons where the text is replaced entirely by the
    icon (FavoriteButton heart, CompatibilityChip remove x).
    If the icon file is missing, falls back to whatever text is already set.
    """
    icon = get_icon(name)
    if icon.isNull():
        return
    button.setIcon(icon)
    button.setIconSize(size)
    button.setText("")


# ---------------------------------------------------------------------------
# Category icons
# ---------------------------------------------------------------------------

# Maps each category slug (from the database) to its icon filename (no .svg).
# All 12 fixed categories are listed. Adding a new category here is the only
# change required to give it a custom icon — no other file needs updating.
_CATEGORY_ICON_MAP: dict[str, str] = {
    "oversized_tops": "oversized_tops",
    "crop_tops":      "crop_tops",
    "omg_tops":       "omg_tops",
    "shirts":         "shirts",
    "short_kurtis":   "short_kurtis",
    "long_kurtis":    "long_kurtis",
    "bottoms":        "bottoms",
    "dresses":        "dresses",
    "sweaters":       "sweaters",
    "footwear":       "footwear",
    "handbags":       "handbags",
    "lingerie":       "lingerie",
}

# Fallback icon shown when a category has no specific icon file on disk.
_CATEGORY_FALLBACK_ICON = "clothing"

# Rendered size for category list icons.
ICON_SIZE_CATEGORY = QSize(28, 28)


def get_category_icon(slug: str) -> QIcon:
    """
    Return the QIcon for a category slug.
    Tries the slug-specific SVG first; falls back to the generic clothing
    icon if the specific file is missing; returns an empty QIcon() only if
    both are missing (so callers can always check .isNull() safely).
    """
    icon_name = _CATEGORY_ICON_MAP.get(slug, _CATEGORY_FALLBACK_ICON)
    icon = get_icon(icon_name)
    if not icon.isNull():
        return icon
    # Specific icon missing — try the fallback
    return get_icon(_CATEGORY_FALLBACK_ICON)


# ---------------------------------------------------------------------------
# Home card icons
# ---------------------------------------------------------------------------

# Maps each Home card title (exactly as defined in HOME_CARD_TITLES) to its
# icon filename (no .svg extension).
_HOME_CARD_ICON_MAP: dict[str, str] = {
    "Today's Outfit": "todays_outfit",
    "Outfit Builder":  "outfit_builder",
    "Laundry":         "laundry",
    "Categories":      "categories",
    "Favorites":       "favorites",
    "Statistics":      "statistics",
    "Settings":        "settings",
}

# Fallback shown when a home card has no specific icon file on disk.
_HOME_CARD_FALLBACK_ICON = "clothing"

# Rendered size for home card icons.
ICON_SIZE_HOME_CARD = QSize(36, 36)


def get_home_card_icon(title: str) -> QIcon:
    """
    Return the QIcon for a Home card title string.
    Falls back to the generic clothing icon if the specific file is missing.
    """
    icon_name = _HOME_CARD_ICON_MAP.get(title, _HOME_CARD_FALLBACK_ICON)
    icon = get_icon(icon_name)
    if not icon.isNull():
        return icon
    return get_icon(_HOME_CARD_FALLBACK_ICON)
