"""
Color palette — single source of truth for every color token in the app.

Per architecture Section 8 ("Theme & Color Palette") and the Milestone 2
acceptance criterion: "No widget anywhere has a hardcoded hex color outside
palette.py." Every other module (stylesheets, widgets, pages) must reference
these tokens rather than hardcoding hex values.

Both themes share the same component shapes, spacing, and identity — only
color tokens swap (architecture Section 8: "Pinterest at night," not a black
desktop application).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    """A flat set of color tokens for one theme."""

    primary_pink: str
    accent_pink: str
    background: str
    secondary_background: str
    card_background: str
    selection_pink: str
    primary_text: str
    secondary_text: str
    borders: str


# ---------------------------------------------------------------------------
# Light Pink Theme — architecture Section 8
# ---------------------------------------------------------------------------
LIGHT_PALETTE = Palette(
    primary_pink="#EE6983",
    accent_pink="#F37199",
    background="#FCF5EE",          # Background Cream
    secondary_background="#FCF5EE",  # not separately specified for light; same as background
    card_background="#FFF5F8",
    selection_pink="#FFC4C4",
    primary_text="#2A0D1F",        # not specified for light theme; dark enough for contrast on cream
    secondary_text="#6A3155",      # not specified for light theme; reused from dark theme's border tone
    borders="#F37199",             # not specified for light theme; reuses accent pink as a soft border
)

# ---------------------------------------------------------------------------
# Dark Pink Theme (Finalized) — architecture Section 8
# ---------------------------------------------------------------------------
DARK_PALETTE = Palette(
    primary_pink="#F37199",
    accent_pink="#FF8FB8",
    background="#2A0D1F",
    secondary_background="#3B1630",
    card_background="#4A1F3D",
    selection_pink="#FF5C9A",      # "Selected Heart" token, used as the dark theme's selection color
    primary_text="#FFF2F5",
    secondary_text="#E8C8D6",
    borders="#6A3155",
)


def get_palette(theme_mode: str) -> Palette:
    """Return the Palette for 'light' or 'dark'. Raises on any other value."""
    if theme_mode == "light":
        return LIGHT_PALETTE
    if theme_mode == "dark":
        return DARK_PALETTE
    raise ValueError(f"Unknown theme_mode: {theme_mode!r} (expected 'light' or 'dark')")
