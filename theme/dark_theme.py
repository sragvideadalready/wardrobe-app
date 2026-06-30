"""
Dark theme stylesheet builder.

Generates QSS text purely from theme/palette.py tokens — no hardcoded hex
values live here. Mirrors light_theme.py's structure exactly so the two
themes only ever differ in which palette they pull from, per architecture
Section 8: "Both themes share the same component shapes, spacing, and
identity — only color tokens swap."
"""

from __future__ import annotations

from theme.palette import DARK_PALETTE
from theme.typography import TYPE_SCALE, resolve_font_family


def build_dark_stylesheet() -> str:
    p = DARK_PALETTE
    font_family = resolve_font_family()

    return f"""
QWidget {{
    background-color: {p.background};
    color: {p.primary_text};
    font-family: "{font_family}";
    font-size: {TYPE_SCALE.body}pt;
}}

QMainWindow {{
    background-color: {p.background};
}}

QLabel {{
    color: {p.primary_text};
    background-color: transparent;
}}

QLabel[role="secondary"] {{
    color: {p.secondary_text};
}}

QLabel[role="title"] {{
    font-size: {TYPE_SCALE.title}pt;
    font-weight: 600;
}}

QLabel[role="heading"] {{
    font-size: {TYPE_SCALE.heading}pt;
    font-weight: 600;
}}

QLabel[role="caption"] {{
    font-size: {TYPE_SCALE.caption}pt;
    color: {p.secondary_text};
}}

QPushButton {{
    background-color: {p.primary_pink};
    color: {p.primary_text};
    border: 1px solid {p.borders};
    border-radius: 8px;
    padding: 6px 14px;
    font-size: {TYPE_SCALE.body}pt;
}}

QPushButton:hover {{
    background-color: {p.accent_pink};
}}

QPushButton:checked,
QPushButton:pressed {{
    background-color: {p.selection_pink};
}}

QFrame[role="card"] {{
    background-color: {p.card_background};
    border: 1px solid {p.borders};
    border-radius: 12px;
}}
""".strip()
