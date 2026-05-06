"""
StatisticsPage -- Statistics Options List per architecture Section 6.15.

    Home -> Statistics -> Statistics Options List -> tap option ->
    Statistic Detail Card.

The Options List is a static pre-built page (same pattern as FavoritesPage
and LaundryPage). Each option tap pushes a StatisticsDetailPage freshly
built from current data, so statistics are always up-to-date.

The 8 tracked metrics from Section 6.5:
    1. Most Worn Items
    2. Least Worn Items
    3. Favorite Colors
    4. Number of Clothes per Category
    5. Favorite Items Count
    6. Laundry Count
    7. Recently Added (last 10)
    8. Most Worn Category

No charts: the architecture does not specify any chart library, and the
task instructions say "if charts are not specified, do not introduce chart
libraries unnecessarily." Statistics are presented as readable text lists.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.statistics_service import (
    NamedCount,
    RecentItem,
    StatisticsService,
    WornItem,
)
from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar

CARD_SPACING = 14
CONTENT_MARGIN = 16

# Ordered per Section 6.5
_METRIC_TITLES = [
    "Most Worn Items",
    "Least Worn Items",
    "Favorite Colors",
    "Clothes per Category",
    "Favorite Items",
    "Laundry Count",
    "Recently Added",
    "Most Worn Category",
]


class StatisticsPage(QWidget):
    """Options List: 8 tappable metric cards."""

    # Shell connects this to push a StatisticsDetailPage
    metric_selected = Signal(str)   # emits the metric title string

    def __init__(self, statistics_service: StatisticsService, parent=None) -> None:
        super().__init__(parent)
        self._statistics_service = statistics_service

        self.nav_bar = NavBar(title="Statistics")

        list_layout = QVBoxLayout()
        list_layout.setContentsMargins(CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN)
        list_layout.setSpacing(CARD_SPACING)

        for title in _METRIC_TITLES:
            card = _OptionCard(
                title=title,
                on_click=self._make_handler(title),
            )
            list_layout.addWidget(card)

        list_layout.addStretch()

        container = QWidget()
        container.setLayout(list_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(scroll)
        self.setLayout(page_layout)

    def _make_handler(self, title: str) -> Callable[[], None]:
        return lambda: self.metric_selected.emit(title)


class _OptionCard(QFrame):
    """Single tappable option row in the Statistics list."""

    def __init__(self, title: str, on_click: Callable[[], None], parent=None) -> None:
        super().__init__(parent)
        self._on_click = on_click
        self.setProperty("role", "card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        label = QLabel(title)
        label.setProperty("role", "heading")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout()
        layout.addWidget(label)
        self.setLayout(layout)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# Detail Card page (pushed fresh on each metric tap)
# ---------------------------------------------------------------------------

class StatisticsDetailPage(QWidget):
    """Displays the computed results for one statistic metric."""

    def __init__(
        self,
        metric_title: str,
        statistics_service: StatisticsService,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.nav_bar = NavBar(title=metric_title)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN)
        content_layout.setSpacing(10)

        self._populate(metric_title, statistics_service, content_layout)
        content_layout.addStretch()

        content_widget = QWidget()
        content_widget.setLayout(content_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content_widget)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(scroll)
        self.setLayout(page_layout)

    def _populate(
        self,
        metric_title: str,
        svc: StatisticsService,
        layout: QVBoxLayout,
    ) -> None:
        """Compute and render the appropriate metric data."""
        if metric_title == "Most Worn Items":
            items = svc.get_most_worn_items()
            if not items:
                layout.addWidget(EmptyState(message="No items have been worn yet.\nLog today's outfit to start tracking."))
            else:
                for item in items:
                    layout.addWidget(self._worn_row(item))

        elif metric_title == "Least Worn Items":
            items = svc.get_least_worn_items()
            if not items:
                layout.addWidget(EmptyState(message="No clothing items yet."))
            else:
                for item in items:
                    layout.addWidget(self._worn_row(item))

        elif metric_title == "Favorite Colors":
            colors = svc.get_favorite_colors()
            total = svc.get_total_count()
            if not colors:
                layout.addWidget(EmptyState(message="No color data yet.\nAdd colors to your clothing items."))
            else:
                for nc in colors:
                    pct = f"({nc.count / total * 100:.0f}%)" if total else ""
                    layout.addWidget(self._name_count_row(nc.name, f"{nc.count} items {pct}"))

        elif metric_title == "Clothes per Category":
            cats = svc.get_clothes_per_category()
            total = svc.get_total_count()
            layout.addWidget(self._summary_label(f"Total: {total} items"))
            for nc in cats:
                layout.addWidget(self._name_count_row(nc.name, str(nc.count)))

        elif metric_title == "Favorite Items":
            count = svc.get_favorite_count()
            total = svc.get_total_count()
            layout.addWidget(self._summary_label(f"{count} of {total} items favorited"))
            if count == 0:
                hint = QLabel("Tap the heart on any clothing item to favorite it.")
                hint.setProperty("role", "caption")
                hint.setWordWrap(True)
                layout.addWidget(hint)

        elif metric_title == "Laundry Count":
            count = svc.get_laundry_count()
            total = svc.get_total_count()
            layout.addWidget(self._summary_label(f"{count} of {total} items currently in laundry"))

        elif metric_title == "Recently Added":
            items = svc.get_recently_added()
            if not items:
                layout.addWidget(EmptyState(message="No clothing items yet."))
            else:
                layout.addWidget(self._summary_label(f"Last {len(items)} added:"))
                for item in items:
                    date_str = item.created_at[:10] if item.created_at else ""
                    layout.addWidget(self._name_count_row(
                        item.name,
                        f"{item.category_name} \u00b7 {date_str}",
                    ))

        elif metric_title == "Most Worn Category":
            result = svc.get_most_worn_category()
            if result is None:
                layout.addWidget(EmptyState(message="No items have been worn yet.\nLog today's outfit to start tracking."))
            else:
                layout.addWidget(self._summary_label(
                    f"\u2605 {result.name}"
                ))
                sub = QLabel(f"{result.count} total wears across all items in this category")
                sub.setProperty("role", "secondary")
                sub.setWordWrap(True)
                layout.addWidget(sub)
                # Show all categories for context
                all_cats = svc.get_clothes_per_category()
                layout.addWidget(self._separator())
                layout.addWidget(self._summary_label("All categories:"))
                for nc in svc.get_clothes_per_category():
                    layout.addWidget(self._name_count_row(nc.name, f"{nc.count} items"))

    @staticmethod
    def _summary_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "heading")
        label.setWordWrap(True)
        return label

    @staticmethod
    def _name_count_row(name: str, detail: str) -> QFrame:
        card = QFrame()
        card.setProperty("role", "card")

        name_label = QLabel(name)
        name_label.setProperty("role", "body")
        name_label.setWordWrap(True)

        detail_label = QLabel(detail)
        detail_label.setProperty("role", "caption")

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(2)
        layout.addWidget(name_label)
        layout.addWidget(detail_label)
        card.setLayout(layout)
        return card

    @staticmethod
    def _worn_row(item: WornItem) -> QFrame:
        detail = f"{item.category_name} \u00b7 {item.wear_count} wear{'s' if item.wear_count != 1 else ''}"
        return StatisticsDetailPage._name_count_row(item.name, detail)

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        return line
