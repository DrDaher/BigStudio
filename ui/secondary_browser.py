import sys
from pathlib import Path
from html import escape
from PySide6.QtCore import Qt, QMimeData, QUrl, QByteArray
from PySide6.QtGui import QShortcut, QKeySequence, QDrag
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem
from core.big_archive import BigArchive
from ui.icons import file_icon
from PySide6.QtWidgets import QLineEdit

class SecondaryFileList(QListWidget):
    def __init__(self, browser):
        super().__init__()
        self.browser = browser
        from PySide6.QtWidgets import QAbstractItemView

        self.setDragDropMode(
            QAbstractItemView.DragDropMode.DragDrop
        )
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDropIndicatorShown(False)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)

        self._drop_folder_index = None

        from PySide6.QtWidgets import QStyledItemDelegate

        class DropHighlightDelegate(QStyledItemDelegate):
            def paint(delegate, painter, option, index):
                from PySide6.QtWidgets import (
                    QStyleOptionViewItem,
                    QStyle
                )

                from PySide6.QtGui import (
                    QPalette,
                    QColor
                )

                view = delegate.parent()
                modified = QStyleOptionViewItem(option)

                drop_highlight = (
                    view._drop_folder_index is not None
                    and view._drop_folder_index == index
                )

                if drop_highlight:
                    modified.state |= (
                        QStyle.StateFlag.State_Selected
                        | QStyle.StateFlag.State_Active
                    )

                    modified.palette.setCurrentColorGroup(
                        QPalette.ColorGroup.Active
                    )

                super().paint(painter, modified, index)

                if drop_highlight:
                    return

                monitor = getattr(
                    view.window(),
                    "_filesystem_monitor",
                    None
                )

                if monitor is None:
                    return

                value = index.data(
                    Qt.ItemDataRole.UserRole
                )

                if not monitor.is_highlighted(value):
                    return

                painter.save()

                color = QColor(217, 155, 80, 85)

                painter.fillRect(
                    option.rect,
                    color
                )

                marker = option.rect.adjusted(
                    0, 1, 0, -1
                )

                marker.setWidth(3)

                painter.fillRect(
                    marker,
                    QColor(217, 155, 80)
                )

                painter.restore()

        self.setItemDelegate(
            DropHighlightDelegate(self)
        )

    def startDrag(self, supported_actions):
        item = self.currentItem()

        if item is None:
            return

        value = item.data(Qt.ItemDataRole.UserRole)
        mime_data = QMimeData()

        try:
            if self.browser.current_archive is not None:
                archive = self.browser.current_archive

                window = self.window()

                path = window.prepare_archive_drag(
                    archive,
                    value
                )

                mime_data.setUrls([
                    QUrl.fromLocalFile(str(path))
                ])

                mime_data.setData(
                    "application/x-bigstudio-archive-item",
                    QByteArray(b"1")
                )

                if (
                    value["type"] == "file"
                    and path.suffix.lower() == ".w3d"
                ):
                    mime_data.setData(
                        "application/x-bigstudio-w3d",
                        QByteArray(path.read_bytes())
                    )

            else:
                paths = []

                for selected in self.selectedItems():
                    if selected.isHidden():
                        continue

                    selected_value = selected.data(
                        Qt.ItemDataRole.UserRole
                    )

                    if not isinstance(selected_value, str):
                        continue

                    path = Path(selected_value)

                    if path.exists() and not path.is_symlink():
                        paths.append(path)

                if not paths:
                    return

                mime_data.setUrls([
                    QUrl.fromLocalFile(str(path))
                    for path in paths
                ])

            drag = QDrag(self)
            drag.setMimeData(mime_data)
            drag.exec(Qt.DropAction.CopyAction)

        except Exception as error:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self,
                "File Drag",
                str(error)
            )


    def filesystem_drop_paths(self, event):
        if self.browser.current_archive is not None:
            return []

        mime = event.mimeData()

        if not mime.hasUrls():
            return []

        paths = []

        for url in mime.urls():
            if not url.isLocalFile():
                continue

            path = Path(url.toLocalFile())

            if path.exists() and not path.is_symlink():
                paths.append(path)

        return paths

    def clear_drop_highlight(self):
        if self._drop_folder_index is not None:
            self._drop_folder_index = None
            self.viewport().update()

    def highlight_drop_folder(self, event):
        from PySide6.QtCore import QPersistentModelIndex

        paths = self.filesystem_drop_paths(event)

        if not paths:
            self.clear_drop_highlight()
            return False

        item = self.itemAt(
            event.position().toPoint()
        )

        destination = Path(
            self.browser.current_path
        ).resolve()

        index = None

        if item is not None:
            value = item.data(Qt.ItemDataRole.UserRole)

            if isinstance(value, str):
                candidate = Path(value)

                if (
                    candidate.is_dir()
                    and not candidate.is_symlink()
                ):
                    destination = candidate.resolve()

                    index = QPersistentModelIndex(
                        self.indexFromItem(item)
                    )

        for path in paths:
            source = path.resolve()

            if source.is_dir() and (
                destination == source
                or destination.is_relative_to(source)
            ):
                self.clear_drop_highlight()
                return False

        if self._drop_folder_index != index:
            self._drop_folder_index = index
            self.viewport().update()

        return True

    def dragEnterEvent(self, event):
        if self.highlight_drop_folder(event):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self.highlight_drop_folder(event):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.clear_drop_highlight()
        event.accept()

    def dropEvent(self, event):
        valid = self.highlight_drop_folder(event)
        self.clear_drop_highlight()

        if not valid:
            event.ignore()
            return

        paths = self.filesystem_drop_paths(event)

        if not paths:
            event.ignore()
            return

        destination = Path(
            self.browser.current_path
        ).resolve()

        item = self.itemAt(
            event.position().toPoint()
        )

        if item is not None:
            value = item.data(Qt.ItemDataRole.UserRole)

            if isinstance(value, str):
                candidate = Path(value)

                if (
                    candidate.is_dir()
                    and not candidate.is_symlink()
                ):
                    destination = candidate.resolve()

        window = self.window()

        if event.mimeData().hasFormat(
            "application/x-bigstudio-archive-item"
        ):
            handler = getattr(
                window,
                "handle_archive_drop",
                None
            )

        else:
            handler = getattr(
                window,
                "handle_filesystem_drop",
                None
            )

        if not callable(handler):
            event.ignore()
            return

        if handler(self.browser, paths, destination):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()


class SecondaryBrowser(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_path = Path.home()
        self.current_archive = None
        self.archive_directory = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.breadcrumb = QLabel()
        self.breadcrumb.setObjectName("breadcrumb")
        self.breadcrumb.setWordWrap(True)
        self.breadcrumb.setTextFormat(Qt.TextFormat.RichText)
        self.breadcrumb.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.breadcrumb.setOpenExternalLinks(False)
        self.breadcrumb_targets = {}
        self.breadcrumb.linkActivated.connect(self.navigate_breadcrumb)
        self.file_browser = SecondaryFileList(self)
        from PySide6.QtCore import QSize

        self.file_browser.setIconSize(QSize(16, 16))
        self.file_browser.setSpacing(0)
        self.search_field = QLineEdit()
        self.search_field.setObjectName("fileFilter")
        self.search_field.setMinimumHeight(28)
        self.search_field.setPlaceholderText("Filter files...")
        self.search_field.setClearButtonEnabled(True)
        self.search_field.textChanged.connect(self.filter_files)
        if sys.platform == "win32":
            from ui.drive_navigation import create_drive_button
            self.drive_button = create_drive_button(
                self, self.navigate_drive
            )
            layout.addWidget(self.drive_button)

        from ui.favorites import FavoritesBar

        self.favorites_bar = FavoritesBar(
            self, self.breadcrumb
        )
        layout.addWidget(self.favorites_bar)

        self.breadcrumb.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.breadcrumb.customContextMenuRequested.connect(
            self.favorites_bar.show_path_menu
        )
        layout.addWidget(self.search_field)
        layout.addWidget(self.file_browser, 1)
        self.file_browser.itemDoubleClicked.connect(self.open_item)
        self.shortcuts = []
        for key, callback in (
            ("Backspace", self.go_up),
            ("Return", self.open_selected_item),
            ("Enter", self.open_selected_item)
        ):
            shortcut = QShortcut(QKeySequence(key), self.file_browser)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)
        self.load_directory()
    def navigate_drive(self, path):
        self.current_archive = None
        self.archive_directory = ""
        self.current_path = path
        self.load_directory()
        self.file_browser.setFocus()

    def load_directory(self):
        self.search_field.clear()
        self.file_browser.clear()
        self.update_breadcrumb()
        try:
            entries = sorted(
                self.current_path.iterdir(),
                key=lambda path: (not path.is_dir(), path.name.casefold())
            )
            for entry in entries:
                if entry.name.startswith("."):
                    continue
                item = QListWidgetItem(entry.name)
                item.setData(Qt.ItemDataRole.UserRole, str(entry))
                item.setIcon(file_icon(entry.name, entry.is_dir()))
                self.file_browser.addItem(item)
        except OSError as error:
            self.breadcrumb.setText(escape(str(error)))

        monitor = getattr(
            self.window(),
            "_filesystem_monitor",
            None
        )

        if monitor is not None:
            monitor.sync()

    def load_archive_directory(self):
        self.search_field.clear()
        self.file_browser.clear()
        prefix = self.archive_directory + "/" if self.archive_directory else ""
        directories = set()
        files = []
        for entry in self.current_archive.entries:
            if not entry.name.startswith(prefix):
                continue
            relative = entry.name[len(prefix):]
            if "/" in relative:
                directories.add(relative.split("/", 1)[0])
            elif relative:
                files.append(entry)
        for directory in sorted(directories, key=str.casefold):
            item = QListWidgetItem(directory)
            item.setData(Qt.ItemDataRole.UserRole, {
                "type": "directory",
                "path": prefix + directory
            })
            item.setIcon(file_icon(directory, True))
            self.file_browser.addItem(item)
        for entry in sorted(files, key=lambda e: e.name.casefold()):
            name = entry.name.rsplit("/", 1)[-1]
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, {
                "type": "file",
                "entry": entry
            })
            item.setIcon(file_icon(name))
            self.file_browser.addItem(item)
        self.update_breadcrumb()

        monitor = getattr(
            self.window(),
            "_filesystem_monitor",
            None
        )

        if monitor is not None:
            monitor.sync()

    def open_item(self, item):
        if item is None:
            return
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if self.current_archive is not None:
                if value["type"] == "directory":
                    self.archive_directory = value["path"]
                    self.skip_single_folders()
                    self.load_archive_directory()
            else:
                path = Path(value)
                if path.is_dir():
                    self.current_path = path
                    self.load_directory()
                elif path.is_file() and path.suffix.lower() == ".big":
                    self.current_archive = BigArchive(path)
                    self.archive_directory = ""
                    self.skip_single_folders()
                    self.load_archive_directory()
            self.file_browser.setFocus()
        except Exception as error:
            self.breadcrumb.setText(escape(str(error)))

    def open_selected_item(self):
        self.open_item(self.file_browser.currentItem())

    def go_up(self):
        if self.current_archive is not None:
            while self.archive_directory:
                parent = self.archive_directory.rpartition("/")[0]
                self.archive_directory = parent
                self.skip_single_folders()
                if self.archive_directory == parent:
                    self.load_archive_directory()
                    self.file_browser.setFocus()
                    return
                self.archive_directory = parent
            self.current_archive = None
            self.archive_directory = ""
            self.load_directory()
        else:
            self.current_path = self.current_path.parent
            self.load_directory()
        self.file_browser.setFocus()

    def skip_single_folders(self):
        while self.current_archive is not None:
            prefix = self.archive_directory + "/" if self.archive_directory else ""
            directories = set()
            has_files = False
            for entry in self.current_archive.entries:
                if not entry.name.startswith(prefix):
                    continue
                relative = entry.name[len(prefix):]
                if "/" in relative:
                    directories.add(relative.split("/", 1)[0])
                elif relative:
                    has_files = True
            if has_files or len(directories) != 1:
                break
            self.archive_directory = prefix + next(iter(directories))

    def update_breadcrumb(self):
        self.breadcrumb_targets.clear()
        segments = []
        paths = list(reversed(self.current_path.parents)) + [self.current_path]
        for path in paths:
            segments.append((path.name or str(path), ("filesystem", path)))
        if self.current_archive is not None:
            segments.append((Path(self.current_archive.path).name, ("archive", "")))
            parts = self.archive_directory.split("/") if self.archive_directory else []
            for index, part in enumerate(parts):
                segments.append((part, ("archive", "/".join(parts[:index + 1]))))
        links = []
        for index, (name, target) in enumerate(segments):
            key = str(index)
            self.breadcrumb_targets[key] = target
            if index == len(segments) - 1:
                links.append(f'<span style="color:#E88A35;">{escape(name)}</span>')
            else:
                links.append(f'<a href="{key}" style="color:#E6E6E6;text-decoration:none;">{escape(name)}</a>')
        self.breadcrumb.setText(' <span style="color:#999999;">›</span> '.join(links))

        if hasattr(self, "favorites_bar"):
            self.favorites_bar.update_state()
        
    def navigate_breadcrumb(self, key):
        target = self.breadcrumb_targets.get(key)
        if target is None:
            return
        kind, path = target
        if kind == "filesystem":
            self.current_archive = None
            self.archive_directory = ""
            self.current_path = path
            self.load_directory()
        elif kind == "archive":
            self.archive_directory = path
            self.load_archive_directory()
        self.file_browser.setFocus()

    def filter_files(self, text):
         text = text.strip().casefold()
         for index in range(self.file_browser.count()):
             item = self.file_browser.item(index)
             item.setHidden(text not in item.text().casefold())