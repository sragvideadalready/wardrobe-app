"""
QApplication setup, theme bootstrap, and main window construction.

Per architecture Section 4, this module owns "QApplication setup, theme
bootstrap." Theme bootstrap (Milestone 2) is unchanged here.

As of Milestone 4, MainWindow's navigation shell hosts the real Home Page
as root (architecture Section 6.9), with each of its seven cards pushing
to a real destination page. Six cards use the generic PlaceholderPage
(NavBar + Title + EmptyState only). Settings uses SettingsPlaceholderPage,
which additionally hosts the ThemeToggle temporarily, per explicit
instruction.

As of Milestone 7, Categories points to the real navigation spine per
architecture Section 6.15: Categories List -> Category Detail (real
clothing grid) -> Clothing Detail. CategoryDetailPage and
ClothingDetailPage are constructed dynamically per navigation (they
depend on which category/item was selected), unlike the other six static
destination pages, and are pushed onto NavigationController rather than
being pre-built once at startup.

As of Milestone 9, Add Clothing is wired: CategoryDetailPage now has an
"Add Clothing" button that pushes EditClothingPage. On successful save,
EditClothingPage emits clothing_saved(item_id), the shell pops back to
Category Detail, and the new card appears immediately via repository.item_added.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget

from app.navigation_controller import NavigationController
from config.settings import APP_NAME, WINDOW_HEIGHT, WINDOW_WIDTH
from database.connection import bootstrap_database
from database.theme_settings import get_theme_mode
from dialogs.confirm_delete_dialog import ConfirmDeleteDialog
from pages.categories_page import CategoriesPage
from pages.category_detail_page import CategoryDetailPage
from pages.clothing_detail_page import ClothingDetailPage
from pages.edit_clothing_page import EditClothingPage
from pages.compatibility_manager_page import CompatibilityManagerPage
from pages.favorites_page import FavoritesPage
from pages.laundry_page import LaundryPage
from pages.outfit_builder_page import OutfitBuilderPage
from pages.statistics_page import StatisticsDetailPage, StatisticsPage
from pages.todays_outfit_page import TodaysOutfitPage
from pages.home_page import HOME_CARD_TITLES, HomePage
from pages.placeholder_page import PlaceholderPage
from pages.settings_page import SettingsPage
from repositories.clothing_repository import ClothingRepository
from repositories.compatibility_repository import CompatibilityRepository
from repositories.outfit_log_repository import OutfitLogRepository
from services.backup_service import BackupService
from services.clothing_service import ClothingService
from services.compatibility_service import CompatibilityService
from services.laundry_service import LaundryService
from services.outfit_service import OutfitService
from services.statistics_service import StatisticsService
from theme.dark_theme import build_dark_stylesheet
from theme.light_theme import build_light_stylesheet


def apply_theme(app: QApplication, theme_mode: str) -> None:
    """
    Apply the stylesheet for the given theme_mode to the whole application.

    This is the single place that calls QApplication.setStyleSheet — no
    other module should ever set a stylesheet directly, so theme switching
    always stays globally consistent.
    """
    stylesheet = build_dark_stylesheet() if theme_mode == "dark" else build_light_stylesheet()
    app.setStyleSheet(stylesheet)


# Empty-state messaging for generic placeholder destinations still using
# PlaceholderPage. "Categories" and "Favorites" are intentionally excluded
# here — they now use real pages (CategoriesPage since M7, FavoritesPage
# since M11). Not specified verbatim in the architecture (only that
# EmptyState must show "custom text") — simple placeholder-flavored
# defaults, easy to replace as each milestone builds the real page.
_PLACEHOLDER_EMPTY_MESSAGES: dict[str, str] = {}   # all pages now have real implementations


class MainWindow(QMainWindow):
    """
    Main window. Owns the QStackedWidget + NavigationController shell.

    Milestone 7 content: Categories now drives the real navigation spine
    (Categories List -> Category Detail -> Clothing Detail), built per the
    fixed graph in architecture Section 6.15. The other six Home cards
    remain wired to their Milestone 4 destination pages, unchanged.
    """

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self._app = app
        self.setWindowTitle(APP_NAME)

        # Fixed portrait, smartphone-proportioned window (see config/settings.py
        # for the dimensions note, accepted as temporary pending the UI milestone).
        screen = QApplication.primaryScreen().availableGeometry()

        height = int(screen.height() * 0.9)
        width = int(height * 9 / 16)

        self.stacked_widget = QStackedWidget()
        self.nav_controller = NavigationController(self.stacked_widget)

        # First real UI-facing repository instance. Created here (not in
        # di_container.py) because Milestone 5 deliberately left
        # di_container.py empty — wiring will move there once a real
        # consumer pattern across multiple pages emerges.
        self.clothing_repository = ClothingRepository()
        self.clothing_service = ClothingService(repository=self.clothing_repository)
        self.backup_service = BackupService()
        self.compatibility_repository = CompatibilityRepository()
        self.compatibility_service = CompatibilityService(
            compatibility_repository=self.compatibility_repository,
            clothing_repository=self.clothing_repository,
        )
        self.laundry_service = LaundryService(repository=self.clothing_repository)
        self.statistics_service = StatisticsService()
        self.outfit_log_repository = OutfitLogRepository()
        self.outfit_service = OutfitService(
            outfit_log_repository=self.outfit_log_repository,
            clothing_repository=self.clothing_repository,
        )

        self._destination_pages: dict[str, object] = {}
        self._build_destination_pages()

        card_click_handlers = {
            title: self._make_push_handler(title) for title in HOME_CARD_TITLES
        }
        self.home_page = HomePage(card_click_handlers=card_click_handlers)
        self.home_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        # Home's Back button is already hidden inside HomePage itself
        # (it is the root — nothing to go back to).

        self.nav_controller.set_root(self.home_page)

        self.setCentralWidget(self.stacked_widget)

    def _build_destination_pages(self) -> None:
        """
        Construct the real destination page for each of the seven Home
        cards. Settings gets the ThemeToggle-hosting variant; Categories
        (as of Milestone 7) gets the real CategoriesPage, which drives
        further dynamic navigation (Category Detail, Clothing Detail) via
        its own handler rather than a single static destination; the
        remaining five get the generic PlaceholderPage.
        """
        for title, empty_message in _PLACEHOLDER_EMPTY_MESSAGES.items():
            page = PlaceholderPage(title=title, empty_message=empty_message)
            page.nav_bar.back_requested.connect(self.nav_controller.back)
            page.nav_bar.home_requested.connect(self.nav_controller.go_home)
            self._destination_pages[title] = page

        settings_page = SettingsPage(
            apply_theme_callback=lambda mode: apply_theme(self._app, mode),
            backup_service=self.backup_service,
        )
        settings_page.nav_bar.back_requested.connect(self.nav_controller.back)
        settings_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self._destination_pages["Settings"] = settings_page

        categories_page = CategoriesPage(on_category_selected=self._on_category_selected)
        categories_page.nav_bar.back_requested.connect(self.nav_controller.back)
        categories_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self._destination_pages["Categories"] = categories_page

        favorites_page = FavoritesPage(repository=self.clothing_repository)
        favorites_page.nav_bar.back_requested.connect(self.nav_controller.back)
        favorites_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        favorites_page.item_selected.connect(self._on_clothing_item_selected)
        self._destination_pages["Favorites"] = favorites_page

        laundry_page = LaundryPage(repository=self.clothing_repository)
        laundry_page.nav_bar.back_requested.connect(self.nav_controller.back)
        laundry_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self._destination_pages["Laundry"] = laundry_page

        statistics_page = StatisticsPage(statistics_service=self.statistics_service)
        statistics_page.nav_bar.back_requested.connect(self.nav_controller.back)
        statistics_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        statistics_page.metric_selected.connect(self._on_statistic_metric_selected)
        self._destination_pages["Statistics"] = statistics_page

        outfit_builder_page = OutfitBuilderPage(
            clothing_repository=self.clothing_repository,
            compatibility_service=self.compatibility_service,
        )
        outfit_builder_page.nav_bar.back_requested.connect(self.nav_controller.back)
        outfit_builder_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self._destination_pages["Outfit Builder"] = outfit_builder_page

        todays_outfit_page = TodaysOutfitPage(
            outfit_service=self.outfit_service,
            clothing_repository=self.clothing_repository,
        )
        todays_outfit_page.nav_bar.back_requested.connect(self.nav_controller.back)
        todays_outfit_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        todays_outfit_page.outfit_saved.connect(self._on_outfit_saved)
        self._destination_pages["Today's Outfit"] = todays_outfit_page

        # Wire outfit_logged signal -> Home banner update
        self.outfit_log_repository.outfit_logged.connect(self._on_outfit_logged)

    def _on_statistic_metric_selected(self, metric_title: str) -> None:
        """Statistics Options List -> Statistic Detail Card (built fresh)."""
        detail_page = StatisticsDetailPage(
            metric_title=metric_title,
            statistics_service=self.statistics_service,
        )
        detail_page.nav_bar.back_requested.connect(self.nav_controller.back)
        detail_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self.nav_controller.push(detail_page)

    def _on_outfit_saved(self) -> None:
        """TodaysOutfitPage emits outfit_saved after a successful save."""
        self.nav_controller.back()

    def _on_outfit_logged(self, logged_date: str) -> None:
        """
        outfit_logged signal: update Home banner to reflect that today's
        outfit has been logged. Uses set_banner_text() exposed in M4.
        """
        from datetime import date
        today = date.today().isoformat()
        if logged_date == today:
            self.home_page.set_banner_text("Today's Outfit Logged \u2714")

    def _on_category_selected(self, category_id: int, category_name: str) -> None:
        """
        Categories List -> Category Detail. CategoryDetailPage is built
        fresh for each navigation (it depends on which category was
        tapped) and pushed directly, rather than being one of the
        pre-built static destination pages.
        """
        category_detail_page = CategoryDetailPage(
            category_id=category_id,
            category_name=category_name,
            repository=self.clothing_repository,
            on_item_selected=self._on_clothing_item_selected,
            on_add_clothing=lambda: self._on_add_clothing(category_id, category_name),
        )
        category_detail_page.nav_bar.back_requested.connect(self.nav_controller.back)
        category_detail_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        self.nav_controller.push(category_detail_page)

    def _on_add_clothing(self, category_id: int, category_name: str) -> None:
        """
        Category Detail -> EditClothingPage (Add mode). Built fresh per
        navigation; clothing_saved signal wired here so the shell can pop
        back to Category Detail on success.
        """
        edit_page = EditClothingPage(
            category_id=category_id,
            category_name=category_name,
            clothing_service=self.clothing_service,
        )
        edit_page.nav_bar.back_requested.connect(self.nav_controller.back)
        edit_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        edit_page.clothing_saved.connect(self._on_clothing_saved)
        self.nav_controller.push(edit_page)

    def _on_clothing_saved(self, _new_item_id: int) -> None:
        """
        EditClothingPage emits clothing_saved after a successful save.
        Pop back to Category Detail — the page itself will have already
        inserted the new card via repository.item_added subscription,
        so the card appears immediately without recreating the page.
        """
        self.nav_controller.back()

    def _on_clothing_item_selected(self, item_id: int) -> None:
        """
        Category Detail -> Clothing Detail. Built fresh per navigation,
        same reasoning as Category Detail above.
        """
        item = self.clothing_repository.get_by_id(item_id)
        if item is None:
            return

        clothing_detail_page = ClothingDetailPage(
            item=item,
            repository=self.clothing_repository,
            compatibility_repository=self.compatibility_repository,
        )
        clothing_detail_page.nav_bar.back_requested.connect(self.nav_controller.back)
        clothing_detail_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        clothing_detail_page.edit_requested.connect(
            lambda: self._on_edit_item(item_id)
        )
        clothing_detail_page.delete_requested.connect(
            lambda: self._on_delete_item(item_id, clothing_detail_page)
        )
        clothing_detail_page.compatible_item_requested.connect(
            self._on_clothing_item_selected
        )
        clothing_detail_page.add_compatibility_requested.connect(
            lambda: self._on_add_compatibility(item_id)
        )
        self.nav_controller.push(clothing_detail_page)

    def _on_add_compatibility(self, item_id: int) -> None:
        """Clothing Detail -> CompatibilityManagerPage."""
        excluded = set(self.compatibility_service.get_compatible_item_ids(item_id))
        manager_page = CompatibilityManagerPage(
            current_item_id=item_id,
            excluded_item_ids=excluded,
            clothing_repository=self.clothing_repository,
        )
        manager_page.nav_bar.back_requested.connect(self.nav_controller.back)
        manager_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        manager_page.item_selected.connect(
            lambda selected_id: self._on_compatibility_item_chosen(item_id, selected_id)
        )
        self.nav_controller.push(manager_page)

    def _on_compatibility_item_chosen(self, item_id: int, selected_id: int) -> None:
        """Create the link then pop back to Clothing Detail."""
        try:
            self.compatibility_service.add_link(item_id, selected_id)
        except (ValueError, LookupError):
            pass  # duplicate or self-link: silently ignore, link creation is idempotent
        self.nav_controller.back()

    def _on_edit_item(self, item_id: int) -> None:
        """Clothing Detail -> EditClothingPage (Edit mode)."""
        item = self.clothing_repository.get_by_id(item_id)
        if item is None:
            return

        edit_page = EditClothingPage(
            category_id=item.category_id,
            category_name="",        # not shown in edit-mode title
            clothing_service=self.clothing_service,
            existing_item=item,
        )
        edit_page.nav_bar.back_requested.connect(self.nav_controller.back)
        edit_page.nav_bar.home_requested.connect(self.nav_controller.go_home)
        edit_page.clothing_updated.connect(self._on_clothing_updated)
        self.nav_controller.push(edit_page)

    def _on_clothing_updated(self, item_id: int) -> None:
        """
        EditClothingPage emits clothing_updated after a successful edit.
        Pop back to Clothing Detail — but since ClothingDetailPage was
        built with the old item snapshot, we need to pop back one more
        level (to Category Detail) and let the user re-tap the card, or
        replace the Clothing Detail page in the stack.

        Simplest correct approach: pop twice (back through Edit, back
        through Clothing Detail to Category Detail), which is always
        reachable since the nav history is:
        ... -> Category Detail -> Clothing Detail -> Edit Clothing
        item_updated signal will already have updated the card in
        CategoryDetailPage reactively.
        """
        self.nav_controller.back()  # Edit -> Clothing Detail
        self.nav_controller.back()  # Clothing Detail -> Category Detail

    def _on_delete_item(self, item_id: int, detail_page: "ClothingDetailPage") -> None:
        """
        Show ConfirmDeleteDialog. On confirmation, delete the item and
        navigate back to Category Detail. item_deleted signal from the
        repository will remove the card reactively.
        """
        item = self.clothing_repository.get_by_id(item_id)
        if item is None:
            self.nav_controller.back()
            return

        confirmed = ConfirmDeleteDialog.confirm(
            item_name=item.name,
            parent=detail_page,
        )
        if not confirmed:
            return

        self.clothing_repository.delete(item_id)
        # Navigate back to Category Detail (item_deleted signal already
        # removed the card reactively in CategoryDetailPage).
        self.nav_controller.back()

    def _make_push_handler(self, title: str):
        """Returns a zero-arg callable that pushes the named destination page."""

        def _handler() -> None:
            self.nav_controller.push(self._destination_pages[title])

        return _handler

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

    # Weekly auto-backup launch check (architecture Section 6.12).
    # Runs silently; failure never blocks app launch.
    BackupService().maybe_run_auto_backup()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    current_theme_mode = get_theme_mode()
    apply_theme(app, current_theme_mode)

    window = MainWindow(app)
    window._center_on_screen()
    window.show()

    return app.exec()
