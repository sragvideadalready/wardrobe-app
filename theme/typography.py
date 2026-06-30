"""
Typography tokens.

Not specified in the architecture document — font family, sizes, and
weights were confirmed directly with the user during Milestone 2 scoping:
- Primary font: Inter
- Fallback: system sans-serif, if Inter is unavailable
- Type scale: small modular scale (12/14/16/20/24), as proposed and approved

Structured so the font family can be swapped later without touching any
other module — every other file should reference FONT_FAMILY / TypeScale,
never hardcode a font name or size directly.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QFontDatabase

# ---------------------------------------------------------------------------
# Font family
# ---------------------------------------------------------------------------

PRIMARY_FONT_FAMILY: str = "Inter"
FALLBACK_FONT_FAMILY: str = "sans-serif"


def resolve_font_family() -> str:
    """
    Return 'Inter' if it is available as a font on this system/Qt install,
    otherwise fall back to a generic sans-serif family.

    Must be called only after a QApplication instance exists (QFontDatabase
    requires one), so this is evaluated lazily rather than at import time.
    """
    available_families = QFontDatabase.families()
    if PRIMARY_FONT_FAMILY in available_families:
        return PRIMARY_FONT_FAMILY
    return FALLBACK_FONT_FAMILY


# ---------------------------------------------------------------------------
# Type scale
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TypeScale:
    """Modular type scale, in points. Used consistently across all widgets."""

    caption: int = 12
    body: int = 14
    body_large: int = 16
    heading: int = 20
    title: int = 24


TYPE_SCALE = TypeScale()
