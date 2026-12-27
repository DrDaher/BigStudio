
from pathlib import Path

from PySide6.QtCore import (
    QObject, Signal, Qt, QSize, QStandardPaths
)

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QToolButton,
    QMenu, QMessageBox, QApplication
)

from ui.icons import svg_icon
from ui.theme import ACCENT, TEXT


class FavoritesManager(QObject):
    changed = Signal()

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.settings = window.settings

    def default_location(self):
        desktop = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation
        )

        return Path(desktop) if desktop else Path.home() / "Desktop"

    def normalize(self, path):
        return Path(path).expanduser().resolve()

    def panel_name(self, browser):
        return "left" if browser is self.window else "right"

    def settings_key(self, browser):
        return f"startup/{self.panel_name(browser)}_location"

    def preferred_location(self, browser):
        stored = self.settings.value(
            self.settings_key(browser),
            str(self.default_location()),
            type=str
        )

        return Path(stored or self.default_location())

    def startup_location(self, browser):
        candidates = (
            self.preferred_location(browser),
            self.default_location(),
            Path.home()
        )

        for path in candidates:
            try:
                if path.is_dir():
                    with_entries = path.iterdir()
                    next(with_entries, None)
                    return self.normalize(path)
            except (OSError, RuntimeError):
                continue

        return Path.home()

    def contains(self, browser, path):
        try:
            return (
                self.normalize(path)
                == self.normalize(
                    self.preferred_location(browser)
                )
            )
        except (OSError, RuntimeError):
            return False

    def assign(self, browser, path):
        try:
            path = self.normalize(path)

            if not path.is_dir():
                return False

        except (OSError, RuntimeError):
            return False

        self.settings.setValue(
            self.settings_key(browser),
            str(path)
        )

        self.settings.sync()
        self.changed.emit()

        self.window.statusBar().showMessage(
            f"{self.panel_name(browser).capitalize()} startup location: {path}",
            5000
        )

        return True

    def navigate(self, browser):
        path = self.preferred_location(browser)

        if not path.is_dir():
            QMessageBox.warning(
                self.window,
                "Preferred Location",
                f"Location unavailable: {path}"
            )
            return

        if browser is self.window:
            if not self.window.stop_text_editing():
                return

            if browser.current_archive is not None:
                if not self.window.confirm_archive_close():
                    return

            self.window.audio_player.stop()

        browser.current_archive = None
        browser.archive_directory = ""
        browser.current_path = path

        browser.load_directory()

        self.window.set_active_file_panel(browser)
        browser.file_browser.setFocus()


class FavoritesBar(QWidget):
    def __init__(self, browser, breadcrumb):
        super().__init__()

        self.browser = browser
        self.breadcrumb = breadcrumb
        self.manager = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        breadcrumb.setMinimumHeight(28)
        layout.addWidget(breadcrumb, 1)

        self.star = QToolButton(self)
        self.star.setFixedSize(28, 28)
        self.star.setIconSize(QSize(18, 18))
        self.star.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.star.setStyleSheet("""
            QToolButton {
                background-color: #2B2B2B;
                border: 1px solid #383838;
                border-radius: 4px;
                padding: 0px;
            }
            QToolButton:hover {
                background-color: #40352B;
                border-color: #E88A35;
            }
        """)

        self.star.clicked.connect(self.assign_current)

        layout.addWidget(
            self.star, 0, Qt.AlignmentFlag.AlignTop
        )

        self.update_state()

    def bind(self, manager):
        self.manager = manager
        manager.changed.connect(self.update_state)

        self.update_state()

    def update_state(self):
        available = (
            self.manager is not None
            and self.browser.current_archive is None
        )

        self.star.setEnabled(available)

        selected = (
            available
            and self.manager.contains(
                self.browser,
                self.browser.current_path
            )
        )

        color = ACCENT if selected else TEXT
        fill = ACCENT if selected else "none"

        shape = (
            '<path d="M12 2.5l2.9 5.9 6.5.9'
            '-4.7 4.6 1.1 6.5-5.8-3.1'
            '-5.8 3.1 1.1-6.5-4.7-4.6'
            ' 6.5-.9z"'
            f' fill="{fill}"/>'
        )

        self.star.setIcon(svg_icon(shape, color))

        if self.manager is None:
            return

        panel = self.manager.panel_name(self.browser)
        preferred = self.manager.preferred_location(self.browser)

        if not available:
            tooltip = "Startup locations must be filesystem directories"

        elif selected:
            tooltip = f"Current {panel} startup location: {preferred}"

        else:
            tooltip = (
                f"Assign current directory as {panel} startup location. "
                f"Currently assigned: {preferred}"
            )

        self.star.setToolTip(tooltip)

    def assign_current(self):
        if self.manager is None:
            return

        if self.browser.current_archive is not None:
            return

        if self.manager.contains(
            self.browser,
            self.browser.current_path
        ):
            return

        self.manager.assign(
            self.browser,
            self.browser.current_path
        )

    def show_path_menu(self, position):
        if self.manager is None:
            return

        menu = QMenu(self)

        if self.browser.current_archive is not None:
            path = str(self.browser.current_archive.path)

            if self.browser.archive_directory:
                path += "/" + self.browser.archive_directory

        else:
            path = str(self.browser.current_path)

        menu.addAction(
            "Copy Path",
            lambda: QApplication.clipboard().setText(path)
        )

        menu.addSeparator()

        menu.addAction(
            "Go to Preferred Location",
            lambda: self.manager.navigate(self.browser)
        )

        if self.browser.current_archive is None:
            action = menu.addAction(
                "Set as Preferred Location",
                self.assign_current
            )

            action.setEnabled(
                not self.manager.contains(
                    self.browser,
                    self.browser.current_path
                )
            )

        menu.exec(
            self.breadcrumb.mapToGlobal(position)
        )

        menu.deleteLater()
