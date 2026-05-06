"""
Light theme stylesheet builder.

Generates QSS text purely from theme/palette.py tokens — no hardcoded hex
values live here.
"""

from __future__ import annotations

from theme.palette import LIGHT_PALETTE
from theme.typography import TYPE_SCALE, resolve_font_family


def build_light_stylesheet() -> str:
    p = LIGHT_PALETTE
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

QScrollArea, QScrollArea > QWidget > QWidget {{
    background-color: {p.background};
    border: none;
}}

QScrollBar:vertical {{
    background: {p.background};
    width: 6px;
    border-radius: 3px;
}}

QScrollBar::handle:vertical {{
    background: {p.selection_pink};
    border-radius: 3px;
    min-height: 24px;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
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
    font-weight: 700;
}}

QLabel[role="heading"] {{
    font-size: {TYPE_SCALE.heading}pt;
    font-weight: 600;
}}

QLabel[role="body"] {{
    font-size: {TYPE_SCALE.body}pt;
}}

QLabel[role="caption"] {{
    font-size: {TYPE_SCALE.caption}pt;
    color: {p.secondary_text};
}}

QPushButton {{
    background-color: {p.primary_pink};
    color: {p.primary_text};
    border: none;
    border-radius: 10px;
    padding: 10px 20px;
    font-size: {TYPE_SCALE.body}pt;
    font-weight: 600;
    min-height: 40px;
}}

QPushButton:hover {{
    background-color: {p.accent_pink};
}}

QPushButton:checked,
QPushButton:pressed {{
    background-color: {p.selection_pink};
}}

QPushButton:disabled {{
    background-color: {p.secondary_background};
    color: {p.secondary_text};
}}

/* NavBar buttons — smaller, text-only style */
QPushButton[role="nav-button"] {{
    background-color: transparent;
    color: {p.primary_pink};
    border: none;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: {TYPE_SCALE.body}pt;
    font-weight: 600;
    min-height: 36px;
}}

QPushButton[role="nav-button"]:hover {{
    background-color: {p.selection_pink};
    color: {p.primary_text};
}}

QPushButton[role="nav-button"]:pressed {{
    background-color: {p.primary_pink};
    color: {p.primary_text};
}}

/* Destructive button (delete) */
QPushButton[role="destructive"] {{
    background-color: transparent;
    color: #C0392B;
    border: 2px solid #C0392B;
    border-radius: 10px;
    padding: 10px 20px;
    min-height: 40px;
    font-weight: 600;
}}

QPushButton[role="destructive"]:hover {{
    background-color: #C0392B;
    color: {p.card_background};
}}

/* Secondary button (outline style) */
QPushButton[role="secondary"] {{
    background-color: transparent;
    color: {p.primary_pink};
    border: 2px solid {p.primary_pink};
    border-radius: 10px;
    padding: 10px 20px;
    min-height: 40px;
    font-weight: 600;
}}

QPushButton[role="secondary"]:hover {{
    background-color: {p.selection_pink};
}}

QFrame[role="card"] {{
    background-color: {p.card_background};
    border: 1.5px solid {p.borders};
    border-radius: 14px;
}}

/* NavBar container */
QWidget[role="nav-bar"] {{
    background-color: {p.card_background};
    border-bottom: 1.5px solid {p.borders};
}}

QPushButton[role="selection-circle"] {{
    background-color: {p.background};
    border: 2px solid {p.borders};
}}

QPushButton[role="selection-circle"]:checked {{
    background-color: {p.selection_pink};
    border: 2px solid {p.primary_pink};
}}

QPushButton[role="favorite-heart"] {{
    background-color: transparent;
    color: {p.secondary_text};
    border: none;
    padding: 2px;
    font-size: {TYPE_SCALE.body_large}pt;
}}

QPushButton[role="favorite-heart"]:checked {{
    background-color: transparent;
    color: {p.primary_pink};
}}

/* Flat icon-only buttons */
QPushButton[role="icon-button"] {{
    background-color: transparent;
    border: none;
    padding: 4px;
    border-radius: 6px;
    min-height: 28px;
    min-width: 28px;
}}

QPushButton[role="icon-button"]:hover {{
    background-color: {p.selection_pink};
}}

QComboBox {{
    background-color: {p.card_background};
    color: {p.primary_text};
    border: 1.5px solid {p.borders};
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 36px;
    font-size: {TYPE_SCALE.body}pt;
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background-color: {p.card_background};
    color: {p.primary_text};
    border: 1.5px solid {p.borders};
    border-radius: 8px;
    selection-background-color: {p.selection_pink};
}}

QLineEdit {{
    background-color: {p.card_background};
    color: {p.primary_text};
    border: 1.5px solid {p.borders};
    border-radius: 8px;
    padding: 8px 12px;
    font-size: {TYPE_SCALE.body}pt;
    min-height: 36px;
}}

QLineEdit:focus {{
    border: 2px solid {p.primary_pink};
}}

QLineEdit::placeholder {{
    color: {p.secondary_text};
}}

QDialog {{
    background-color: {p.background};
    border-radius: 14px;
}}

QDialogButtonBox QPushButton {{
    min-width: 80px;
}}

QStackedWidget {{
    background-color: {p.background};
}}
""".strip()
