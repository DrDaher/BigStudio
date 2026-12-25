from pathlib import Path

from PySide6.QtCore import (
    QObject,
    QFileSystemWatcher,
    QTimer,
    QSignalBlocker,
    Qt,
)
from PySide6.QtWidgets import QListWidgetItem

from ui.icons import file_icon


class FilesystemMonitor(QObject):

    def __init__(self, window):
        super().__init__(window)

        self.window = window

        self.watcher = QFileSystemWatcher(self)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(250)

        self.pending = set()

        self.highlights = set()

        from PySide6.QtWidgets import QApplication

        QApplication.instance().installEventFilter(self)

        self.watcher.directoryChanged.connect(
            self.directory_changed
        )

        self.timer.timeout.connect(
            self.refresh_pending
        )

    def panels(self):
        return (
            self.window,
            self.window.secondary_browser
        )

    def sync(self):
        wanted = set()

        for panel in self.panels():
            if panel.current_archive is not None:
                continue

            path = Path(panel.current_path)

            if path.is_dir():
                wanted.add(str(path.resolve()))

                if path.parent.is_dir():
                    wanted.add(
                        str(path.parent.resolve())
                    )

        existing = set(self.watcher.directories())

        remove = existing - wanted
        add = wanted - existing

        if remove:
            self.watcher.removePaths(sorted(remove))

        if add:
            self.watcher.addPaths(sorted(add))

    def directory_changed(self, path):
        self.pending.add(path)
        self.timer.start()

    def refresh_pending(self):
        changed = set(self.pending)
        self.pending.clear()

        for panel in self.panels():
            if panel.current_archive is not None:
                continue

            path = Path(panel.current_path)

            if (
                str(path.resolve()) in changed
                or not path.is_dir()
            ):
                self.refresh_panel(panel)

        self.sync()

    def highlight_destinations(self, paths):
        from PySide6.QtWidgets import QAbstractItemView

        self.clear_highlights()

        targets = {
            Path(path).resolve()
            for path in paths
            if Path(path).exists()
        }

        if not targets:
            return

        for panel in self.panels():
            if panel.current_archive is not None:
                continue

            directory = Path(panel.current_path).resolve()
            visible_targets = set()

            for target in targets:
                if target == directory:
                    continue

                if not target.is_relative_to(directory):
                    continue

                relative = target.relative_to(directory)

                if relative.parts:
                    visible_targets.add(
                        directory / relative.parts[0]
                    )

            if not visible_targets:
                continue

            self.highlights.update(visible_targets)

            self.refresh_panel(panel)

            view = panel.file_browser

            for row in range(view.count()):
                item = view.item(row)

                if item.isHidden():
                    continue

                value = item.data(Qt.ItemDataRole.UserRole)

                if self.is_highlighted(value):
                    view.scrollToItem(
                        item,
                        QAbstractItemView.ScrollHint.EnsureVisible
                    )
                    break

            view.viewport().update()

    def is_highlighted(self, value):
        if not isinstance(value, str):
            return False

        try:
            return Path(value).resolve() in self.highlights

        except (OSError, RuntimeError):
            return False

    def clear_highlights(self):
        if not self.highlights:
            return

        self.highlights.clear()

        for panel in self.panels():
            panel.file_browser.viewport().update()

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent

        if self.highlights:
            if event.type() in (
                QEvent.Type.MouseButtonPress,
                QEvent.Type.KeyPress
            ):
                self.clear_highlights()

        return super().eventFilter(watched, event)

    def refresh_panel(self, panel):
        if panel.current_archive is not None:
            return

        path = Path(panel.current_path)

        original_path = path

        while not path.is_dir():
            if path == path.parent:
                return

            path = path.parent

        try:
            entries = sorted(
                (
                    entry
                    for entry in path.iterdir()
                    if not entry.name.startswith(".")
                ),
                key=lambda entry: (
                    not entry.is_dir(),
                    entry.name.lower()
                    if panel is self.window
                    else entry.name.casefold()
                )
            )

        except OSError as error:
            self.window.statusBar().showMessage(
                str(error),
                5000
            )
            return

        view = panel.file_browser

        selected = {
            item.data(Qt.ItemDataRole.UserRole)
            for item in view.selectedItems()
        }

        current = view.currentItem()

        current_path = (
            current.data(Qt.ItemDataRole.UserRole)
            if current is not None
            else None
        )

        vertical = view.verticalScrollBar().value()
        horizontal = view.horizontalScrollBar().value()

        search = (
            panel.left_search_field
            if panel is self.window
            else panel.search_field
        )

        query = search.text().strip().casefold()

        blocker = QSignalBlocker(view)

        view.setUpdatesEnabled(False)

        try:
            if path != original_path:
                panel.current_path = path
                panel.update_breadcrumb()

            view.clear()

            current_item = None

            for entry in entries:
                item = QListWidgetItem(entry.name)

                item.setData(
                    Qt.ItemDataRole.UserRole,
                    str(entry)
                )

                item.setIcon(
                    file_icon(
                        entry.name,
                        entry.is_dir()
                    )
                )

                view.addItem(item)

                item.setHidden(
                    query not in entry.name.casefold()
                )

                if str(entry) == current_path:
                    current_item = item

            if current_item is not None:
                from PySide6.QtCore import QItemSelectionModel

                view.setCurrentItem(
                    current_item,
                    QItemSelectionModel.SelectionFlag.NoUpdate
                )

            for index in range(view.count()):
                item = view.item(index)

                if (
                    item.data(Qt.ItemDataRole.UserRole)
                    in selected
                    and not item.isHidden()
                ):
                    item.setSelected(True)

            view.verticalScrollBar().setValue(vertical)
            view.horizontalScrollBar().setValue(horizontal)

        finally:
            view.setUpdatesEnabled(True)
            del blocker

        self.window.update_toolbar()
        self.window.update_edit_menu()
