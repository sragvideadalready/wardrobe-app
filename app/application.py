"""
QApplication setup, theme bootstrap, and main window construction.

Per architecture Section 4, this module owns "QApplication setup, theme
bootstrap." Theme bootstrap (Milestone 2) is unchanged here.

As of Milestone 3, MainWindow also owns the application-shell navigation:
a QStackedWidget driven by NavigationController, with every screen wrapped
in a NavBar per Section 6.8. The central content is, for Milestone 3 only,
three dummy screens used to prove push/pop history, Back semantics, and
pixel-identical NavBar positioning — exactly the acceptance criteria for
this milestone. These dummy screens are not real pages; the real Home Page
replaces Dummy Screen 1 in Milestone 4, and dummy screens 2/3 are removed
once real pages exist to prove navigation against instead.

The Milestone 2 theme-verification content (ThemeToggle + sample card) has
been relocated onto Dummy Screen 1 rather than deleted, so theme switching
remains verifiable through this same entry point.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.navigation_controller import NavigationController
from config.settings import APP_NAME, WINDOW_HEIGHT, WINDOW_WIDTH
from database.connection import bootstrap_database
from database.theme_settings import get_theme_mode, set_theme_mode
from theme.dark_theme import build_dark_stylesheet
from theme.light_theme import build_light_stylesheet
from widgets.empty_state import EmptyState
from widgets.loading_state import LoadingState
from widgets.nav_bar import NavBar
from widgets.theme_toggle import ThemeToggle


def apply_theme(app: QApplication, theme_mode: str) -> None:
    """
    Apply the stylesheet for the given theme_mode to the whole application.

    This is the single place that calls QApplication.setStyleSheet — no
    other module should ever set a stylesheet directly, so theme switching
    always stays globally consistent.
    """
    stylesheet = build_dark_stylesheet() if theme_mode == "dark" else build_light_stylesheet()
    app.setStyleSheet(stylesheet)


class _Screen(QWidget):
    """
    A single navigable screen: a NavBar on top, page content below.

    This is the shape every real page (Milestone 4+) will follow. For
    Milestone 3, the "page content" is whatever dummy widget is passed in.
    """

    def __init__(self, title: str, content: QWidget, parent=None) -> None:
        super().__init__(parent)
        self.nav_bar = NavBar(title=title)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.nav_bar)
        layout.addWidget(content)
        self.setLayout(layout)


class MainWindow(QMainWindow):
    """
    Main window. Owns the QStackedWidget + NavigationController shell.

    Milestone 3 content: three dummy screens proving push/pop navigation,
    history-based Back, Home-from-any-depth, pixel-identical NavBar, and
    EmptyState/LoadingState previews with custom text. No NavBar, page, or
    navigation-stack logic from this milestone is left as a stub — it is
    fully wired and testable as built.
    """

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self._app = app
        self.setWindowTitle(APP_NAME)

        # Fixed portrait, smartphone-proportioned window (see config/settings.py
        # for the dimensions note, accepted as temporary pending the UI milestone).
        self.setFixedSize(WINDOW_WIDTH, WINDOW_HEIGHT)

        self.stacked_widget = QStackedWidget()
        self.nav_controller = NavigationController(self.stacked_widget)

        screen_1 = self._build_screen_1()
        screen_2 = self._build_screen_2()
        screen_3 = self._build_screen_3()

        # Wire each screen's NavBar to the shared NavigationController.
        for screen in (screen_1, screen_2, screen_3):
            screen.nav_bar.back_requested.connect(self.nav_controller.back)
            screen.nav_bar.home_requested.connect(self.nav_controller.go_home)

        self.nav_controller.set_root(screen_1)
        # Root screen has nothing to go back to.
        screen_1.nav_bar.set_back_visible(False)

        self._screen_2 = screen_2
        self._screen_3 = screen_3

        self.setCentralWidget(self.stacked_widget)

    # -- Dummy Screen 1: relocated M2 theme verification + nav entry points --
    def _build_screen_1(self) -> _Screen:
        title = QLabel(APP_NAME)
        title.setProperty("role", "title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Milestone 3: navigation shell verification")
        subtitle.setProperty("role", "caption")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sample_card = QFrame()
        sample_card.setProperty("role", "card")
        card_layout = QVBoxLayout()
        card_heading = QLabel("Sample Card")
        card_heading.setProperty("role", "heading")
        card_body = QLabel("Styled entirely from theme/palette.py tokens.")
        card_body.setWordWrap(True)
        card_layout.addWidget(card_heading)
        card_layout.addWidget(card_body)
        sample_card.setLayout(card_layout)

        current_theme_mode = get_theme_mode()
        self.theme_toggle = ThemeToggle(initial_theme_mode=current_theme_mode)
        self.theme_toggle.theme_changed.connect(self._on_theme_changed)

        go_to_2_button = QPushButton("Go to Dummy Screen 2")
        go_to_2_button.clicked.connect(lambda: self.nav_controller.push(self._screen_2))

        content_layout = QVBoxLayout()
        content_layout.addWidget(title)
        content_layout.addWidget(subtitle)
        content_layout.addSpacing(16)
        content_layout.addWidget(sample_card)
        content_layout.addSpacing(16)
        content_layout.addWidget(self.theme_toggle, alignment=Qt.AlignmentFlag.AlignCenter)
        content_layout.addSpacing(16)
        content_layout.addWidget(go_to_2_button)
        content_layout.addStretch()

        content = QWidget()
        content.setLayout(content_layout)
        return _Screen(title="Dummy Screen 1", content=content)

    # -- Dummy Screen 2: pushes to Screen 3, proving multi-hop history --
    def _build_screen_2(self) -> _Screen:
        label = QLabel("Dummy Screen 2")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        go_to_3_button = QPushButton("Go to Dummy Screen 3")
        go_to_3_button.clicked.connect(lambda: self.nav_controller.push(self._screen_3))

        content_layout = QVBoxLayout()
        content_layout.addStretch()
        content_layout.addWidget(label)
        content_layout.addSpacing(16)
        content_layout.addWidget(go_to_3_button)
        content_layout.addStretch()

        content = QWidget()
        content.setLayout(content_layout)
        return _Screen(title="Dummy Screen 2", content=content)

    # -- Dummy Screen 3: previews EmptyState and LoadingState with custom text --
    def _build_screen_3(self) -> _Screen:
        label = QLabel("Dummy Screen 3 \u2014 Back from here should return to Screen 2")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)

        empty_preview = EmptyState(message="No items in this dummy list yet")
        loading_preview = LoadingState()  # default message: "Loading... Please Wait"

        content_layout = QVBoxLayout()
        content_layout.addWidget(label)
        content_layout.addSpacing(8)
        content_layout.addWidget(empty_preview)
        content_layout.addSpacing(8)
        content_layout.addWidget(loading_preview)

        content = QWidget()
        content.setLayout(content_layout)
        return _Screen(title="Dummy Screen 3", content=content)

    def _on_theme_changed(self, theme_mode: str) -> None:
        """Apply the newly chosen theme immediately and persist it."""
        apply_theme(self._app, theme_mode)
        set_theme_mode(theme_mode)

    def _center_on_screen(self) -> None:
        screen = self.screen()
        if screen is None:
            return
        screen_geometry = screen.availableGeometry()
        x = screen_geometry.x() + (screen_geometry.width() - self.width()) // 2
        y = screen_geometry.y() + (screen_geometry.height() - self.height()) // 2
        self.move(x, y)


def run() -> int:
    """
    Bootstrap the database, construct the QApplication, load and apply the
    persisted theme, then construct and show the main window. Returns the
    process exit code.
    """
    bootstrap_database()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    current_theme_mode = get_theme_mode()
    apply_theme(app, current_theme_mode)

    window = MainWindow(app)
    window._center_on_screen()
    window.show()

    return app.exec()
