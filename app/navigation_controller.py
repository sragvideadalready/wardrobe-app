"""
NavigationController — history-based Back/Home navigation.

Per architecture Section 6.15 ("Back Button Semantics"): Back is
history-based, not hierarchy-based. It returns to the previous screen
actually visited, not to a fixed parent page. This matters specifically
for compatibility-chip navigation (Milestone 12+): if the user opens
Clothing Detail, follows a chip to a second item, Back must return to the
first item — not to that item's category listing.

This controller is the single foundation every later page navigation
(category drill-down, chip navigation, edit flows) will use unchanged.
It knows nothing about pages, repositories, or services — it is purely a
stack of QWidget screens shown inside a QStackedWidget.
"""

from __future__ import annotations

from PySide6.QtWidgets import QStackedWidget, QWidget


class NavigationController:
    """
    Wraps a QStackedWidget and maintains an explicit history stack of
    screens actually visited, implementing history-based Back semantics.
    """

    def __init__(self, stacked_widget: QStackedWidget) -> None:
        self._stacked_widget = stacked_widget
        self._history: list[QWidget] = []
        self._root: QWidget | None = None

    def set_root(self, widget: QWidget) -> None:
        """
        Register the Home/root screen. Calling go_home() always returns
        here, clearing all history above it.
        """
        self._root = widget
        if widget not in [self._stacked_widget.widget(i) for i in range(self._stacked_widget.count())]:
            self._stacked_widget.addWidget(widget)
        self._history = [widget]
        self._stacked_widget.setCurrentWidget(widget)

    def push(self, widget: QWidget) -> None:
        """
        Navigate forward to a new screen, recording it in history.
        Back() will return to whatever screen was current before this call.
        """
        if widget not in [self._stacked_widget.widget(i) for i in range(self._stacked_widget.count())]:
            self._stacked_widget.addWidget(widget)
        self._history.append(widget)
        self._stacked_widget.setCurrentWidget(widget)

    def back(self) -> bool:
        """
        Return to the actually-previous screen in history.

        Returns True if navigation occurred, False if already at the root
        (nothing to go back to).
        """
        if len(self._history) <= 1:
            return False
        self._history.pop()
        previous_widget = self._history[-1]
        self._stacked_widget.setCurrentWidget(previous_widget)
        return True

    def go_home(self) -> None:
        """
        Return to the registered root screen from any depth, clearing all
        history above it (per Section 6.15: Home always returns to Home).
        """
        if self._root is None:
            return
        self._history = [self._root]
        self._stacked_widget.setCurrentWidget(self._root)

    def can_go_back(self) -> bool:
        return len(self._history) > 1

    @property
    def current_widget(self) -> QWidget | None:
        return self._history[-1] if self._history else None
