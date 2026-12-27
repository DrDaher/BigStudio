import os
from core.big_archive import BigArchive
from core.image_converter import convert_image
from viewers.ini_highlighter import IniHighlighter
from ui.editor_preferences import (
    load_editor_preferences,
    apply_editor_font
)
from viewers.image_viewer import load_image
from pathlib import Path
from viewers.audio_player import AudioPlayer
from ui.theme import STYLESHEET
from ui.icons import toolbar_icon, file_icon
from html import escape
from ui.theme import ACCENT, TEXT, SECONDARY_TEXT
from ui.theme import CURRENT_LINE
from viewers.text_editor import TextEditor
import sys
import shutil
from core.w3d_parser import parse_w3d, parse_skeleton, apply_skinning, parse_hierarchy_name
from viewers.w3d_viewer import W3DViewer
from PySide6.QtWidgets import QDialog, QDialogButtonBox
from viewers.w3d_info import W3DInfo
from viewers.w3d_animation_panel import W3DAnimationPanel
from viewers.w3d_animation_controller import W3DAnimationController
from core.w3d_animation import parse_animations
from ui.secondary_browser import SecondaryBrowser



from PySide6.QtCore import Qt, QSettings, QStandardPaths
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtGui import QTextFormat
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QWidget,
    QVBoxLayout,
    QFileIconProvider,
    QPlainTextEdit,
    QTextEdit,
    QStackedWidget,
    QScrollArea,
    QMenu,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QHBoxLayout,
    QToolBar,
    QStyle,
)
from PySide6.QtGui import QAction
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtCore import QFileInfo
from PySide6.QtGui import (
    QShortcut,
    QKeySequence,
    QTextDocument,
    QTextCursor,
    QTextCharFormat,
    QColor,
    QTextFormat,
)


class MainWindow(QMainWindow):

    def assign_w3d_texture(self, item, browser=None):
        target = self.w3d_info.texture_list.currentItem()
        if target is None:
            QMessageBox.information(self, "Assign Texture", "Select a texture in the W3D texture list first.")
            return
        if browser is None:
            browser = self.secondary_browser
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if browser.current_archive is not None:
                data = browser.current_archive.read_file(value["entry"])
            else:
                data = Path(value).read_bytes()
            self.w3d_viewer.assign_texture(target.text(), data)
        except Exception as error:
            QMessageBox.critical(self, "Texture Assignment Error", str(error))

    def assign_w3d_skeleton(self, item, browser=None):
        if browser is None:
            browser = self.secondary_browser
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if browser.current_archive is not None:
                data = browser.current_archive.read_file(value["entry"])
            else:
                data = Path(value).read_bytes()
            model = parse_w3d(self.current_w3d_data)
            if model.skeleton is not None:
                raise ValueError("This model already contains an embedded skeleton.")
            if not any(mesh.is_skinned for mesh in model.meshes):
                raise ValueError("This model has no skinned meshes.")
            skeleton_name = parse_hierarchy_name(data)
            if not skeleton_name:
                raise ValueError("The selected file has no valid skeleton name.")
            if model.skeleton_name and skeleton_name.casefold() != model.skeleton_name.casefold():
                raise ValueError(f"Expected skeleton: {model.skeleton_name}\nSelected skeleton: {skeleton_name}")
            model.skeleton = parse_skeleton(data)
            apply_skinning(model.meshes, model.skeleton)
            self.w3d_animation_controller.clear()
            self.w3d_info.set_model(model)
            self.w3d_viewer.set_model(model, self.current_w3d_texture_loader, preserve_textures=True)
            self.load_embedded_w3d_animations(self.current_w3d_data)
        except Exception as error:
            QMessageBox.critical(self, "Skeleton Assignment Error", str(error))

    def append_w3d_animations(self, data):
        animations = parse_animations(data)

        if not animations:
            raise ValueError(
                "The selected file contains no supported W3D animations."
            )

        added = 0
        errors = []

        for animation in animations:
            try:
                self.w3d_animation_controller.append_animation(animation)
                added += 1
            except Exception as error:
                errors.append(f"{animation.name}: {error}")

        if added:
            self.statusBar().showMessage(
                f"{added} animation(s) appended.",
                5000
            )

        if errors:
            raise ValueError("\n".join(errors))

    def assign_w3d_animation(self, item, browser=None):
        if browser is None:
            browser = self.secondary_browser

        value = item.data(Qt.ItemDataRole.UserRole)

        try:
            if browser.current_archive is not None:
                data = browser.current_archive.read_file(value["entry"])
            else:
                data = Path(value).read_bytes()

            self.append_w3d_animations(data)

        except Exception as error:
            QMessageBox.warning(
                self,
                "Animation Assignment",
                str(error)
            )


    def show_secondary_context_menu(self, position):
        browser = self.secondary_browser
        item = browser.file_browser.itemAt(position)

        if item is not None:
            self.show_file_context_menu(
                browser, item, position
            )



    def extract_selected_item_to(self):
        browser = self.get_active_file_panel()
        item = browser.file_browser.currentItem()

        if item is not None:
            self.extract_item(
                item,
                choose_destination=True,
                browser=browser
            )

    def delete_selected_item(self):
        if self.current_archive is None:
            return
        item = self.file_browser.currentItem()
        if item is None:
            return
        answer = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Delete '{item.text()}' from the archive?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.delete_item(item)

    def close_archive(self):
        if self.current_archive is None:
            return
        if not self.stop_text_editing():
            return
        if not self.confirm_archive_close():
            return
        self.audio_player.stop()
        self.current_archive = None
        self.archive_directory = ""
        self.load_directory()


    def can_assign_left_animation(self, item):
        if item is None:
            return False

        if self.preview_stack.currentWidget() != self.w3d_panel:
            return False

        if self.w3d_viewer.model is None:
            return False

        return self.get_item_extension(item, self) in {
            ".w3d", ".dds", ".tga", ".png"
        }


    def show_left_animation_menu(self, item, position):
        self.show_file_context_menu(
            self, item, position
        )

    def can_accept_w3d_drop(self, mime_data):
        if self.preview_stack.currentWidget() != self.w3d_panel:
            return False

        if self.w3d_viewer.model is None:
            return False

        if mime_data.hasFormat("application/x-bigstudio-w3d"):
            return not mime_data.data(
                "application/x-bigstudio-w3d"
            ).isEmpty()

        if not mime_data.hasUrls():
            return False

        urls = mime_data.urls()

        return bool(urls) and all(
            url.isLocalFile()
            and Path(url.toLocalFile()).is_file()
            and Path(url.toLocalFile()).suffix.lower() == ".w3d"
            for url in urls
        )

    def assign_dropped_w3d_files(self, mime_data):
        if mime_data.hasFormat("application/x-bigstudio-w3d"):
            try:
                data = bytes(
                    mime_data.data("application/x-bigstudio-w3d")
                )
                self.append_w3d_animations(data)

            except Exception as error:
                QMessageBox.warning(
                    self,
                    "Animation Assignment",
                    str(error)
                )

            return

        errors = []

        for url in mime_data.urls():
            path = Path(url.toLocalFile())

            try:
                self.append_w3d_animations(path.read_bytes())
            except Exception as error:
                errors.append(f"{path.name}: {error}")

        if errors:
            QMessageBox.warning(
                self,
                "Animation Assignment",
                "\n".join(errors)
            )

    def eventFilter(self, watched, event):
        if event.type() in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.FocusIn
        ):
            if watched in (
                getattr(self, "file_browser", None),
                getattr(self, "left_browser_viewport", None)
            ):
                self.set_active_file_panel(self)

            secondary = getattr(self, "secondary_browser", None)

            if secondary is not None and watched in (
                secondary.file_browser,
                secondary.file_browser.viewport()
            ):
                self.set_active_file_panel(secondary)

        if watched in getattr(self, "w3d_drop_targets", ()):
            if event.type() in (
                QEvent.Type.DragEnter,
                QEvent.Type.DragMove
            ):
                if self.can_accept_w3d_drop(event.mimeData()):
                    event.setDropAction(Qt.DropAction.CopyAction)
                    event.accept()
                else:
                    event.ignore()

                return True

            if event.type() == QEvent.Type.Drop:
                if self.can_accept_w3d_drop(event.mimeData()):
                    self.assign_dropped_w3d_files(event.mimeData())
                    event.setDropAction(Qt.DropAction.CopyAction)
                    event.accept()
                else:
                    event.ignore()

                return True

        if watched is getattr(self, "left_browser_viewport", None):
            if event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.RightButton:
                    position = event.position().toPoint()
                    item = self.file_browser.itemAt(position)

                    if self.can_assign_left_animation(item):
                        return True

            if event.type() == QEvent.Type.MouseButtonRelease:
                if event.button() == Qt.MouseButton.RightButton:
                    position = event.position().toPoint()
                    item = self.file_browser.itemAt(position)

                    if self.can_assign_left_animation(item):
                        return True

            if event.type() == QEvent.Type.ContextMenu:
                position = event.pos()
                item = self.file_browser.itemAt(position)

                if self.can_assign_left_animation(item):
                    self.show_left_animation_menu(item, position)
                    return True

        if watched is getattr(self, "image_scroll_viewport", None):
            if event.type() == QEvent.Type.Resize:
                self.fit_image()
        return super().eventFilter(watched, event)


    def fit_image(self):
        if self.original_pixmap is None or self.original_pixmap.isNull():
            return
        available = self.image_scroll.viewport().size()
        if available.width() <= 0 or available.height() <= 0:
            return
        pixmap = self.original_pixmap
        if pixmap.width() > available.width() or pixmap.height() > available.height():
            pixmap = pixmap.scaled(
                available,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        self.image_preview.setPixmap(pixmap)

    def update_cursor_position(self):
        cursor = self.preview.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.positionInBlock() + 1
        self.cursor_position_label.setText(f"Ln {line}, Col {column}")

    def get_resource_path(self, filename):
        if getattr(sys, "frozen", False):
            if sys.platform == "darwin":
                return Path(sys.executable).parent.parent / "Resources" / filename

            if hasattr(sys, "_MEIPASS"):
                return Path(sys._MEIPASS) / "resources" / filename

            return Path(sys.executable).parent / "resources" / filename

        return Path(__file__).resolve().parent.parent / "resources" / filename

    def get_app_icon_path(self):
        if sys.platform == "win32":
            return self.get_resource_path("BigStudio.ico")

        return self.get_resource_path("BigStudio.icns")

    def get_about_icon_path(self):
        return self.get_resource_path("BigStudio-icon.png")

    #About
    def apply_editor_preferences(self):

        family, size, colors = load_editor_preferences(
            self.settings
        )

        apply_editor_font(
            self.preview,
            family,
            size
        )

        if self.highlighter is not None:
            self.highlighter.set_colors(colors)

    def show_about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("About BigStudio")
        dialog.setFixedWidth(420)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(30, 25, 30, 20)
        layout.setSpacing(12)
        logo = QLabel()
        icon = QPixmap(str(self.get_about_icon_path()))
        logo.setPixmap(icon.scaled(
            128, 128,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)
        title = QLabel("BigStudio")
        title.setStyleSheet("font-size: 26px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        version = QLabel("Version 0.2.2")
        version.setStyleSheet("color: #999999; font-size: 12px;")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        platform_name = {
            "darwin": "macOS",
            "win32": "Windows",
        }.get(sys.platform, "desktop")

        description = QLabel(
            f"A native {platform_name} utility for archive management, file editing, "
            "asset exploration and interactive 3D visualization."
            "<br><br>Featuring integrated text editing, image conversion, "
            "audio playback, and W3D model and animation visualization."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(description)
        credits = QLabel("Coded by DrDaher — Artis Ingenium")
        credits.setStyleSheet("color: #E88A35; font-weight: bold;")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(credits)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons, alignment=Qt.AlignmentFlag.AlignCenter)
        dialog.exec()

    def __init__(self):
        super().__init__()
        if sys.platform == "win32":
            from ui.theme import WINDOWS_STYLESHEET
            self.setStyleSheet(STYLESHEET + WINDOWS_STYLESHEET)
        else:
            self.setStyleSheet(STYLESHEET)
        self.audio_player = AudioPlayer(self)
        self.setWindowTitle("BigStudio")
        self.resize(1200, 800)
        self.active_file_panel = None
        self.current_path = Path.home()
        self.settings = QSettings("BigStudio", "BigStudio")
        self.extraction_path = self.settings.value(
            "extraction_path", "", type=str
        )
        self.current_archive = None
        self.archive_directory = ""
        self.editing_entry = None
        self.editing_path = None
        self.original_text = ""
        self.editing_encoding = "utf-8"
        self.editing_newline = "\n"
        self.icon_provider = QFileIconProvider()

        # Left panel
        self.path_label = QLabel()
        self.path_label.setObjectName("breadcrumb")
        self.path_label.setWordWrap(True)
        self.path_label.setTextFormat(Qt.TextFormat.RichText)
        self.path_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.path_label.setOpenExternalLinks(False)
        self.path_label.linkActivated.connect(self.navigate_breadcrumb)
        self.path_label.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.path_label.customContextMenuRequested.connect(self.show_path_menu)
        from ui.secondary_browser import SecondaryFileList

        self.file_browser = SecondaryFileList(self)
        self.file_browser.setIconSize(QSize(16, 16))
        self.file_browser.setSpacing(0)
        self.file_browser.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.file_browser.customContextMenuRequested.connect(
            self.show_context_menu
        )
        self.file_browser.currentItemChanged.connect(
            self.on_selection_changed
        )
        self.file_browser.itemDoubleClicked.connect(self.open_item)

        self.left_search_field = QLineEdit()
        self.left_search_field.setObjectName("fileFilter")
        self.left_search_field.setMinimumHeight(28)
        self.left_search_field.setPlaceholderText("Filter files...")
        self.left_search_field.setClearButtonEnabled(True)
        self.left_search_field.textChanged.connect(
            self.filter_left_files
        )

        left_panel = QWidget()
        left_panel.setMinimumWidth(180)
        left_layout = QVBoxLayout(left_panel)
        if sys.platform == "win32":
            from ui.drive_navigation import create_drive_button
            self.drive_button = create_drive_button(
                self, self.navigate_drive
            )
            left_layout.addWidget(self.drive_button)

        left_layout.setContentsMargins(4, 4, 4, 4)
        left_layout.setSpacing(4)
        from ui.favorites import FavoritesBar

        self.favorites_bar = FavoritesBar(
            self, self.path_label
        )
        left_layout.addWidget(self.favorites_bar)
        left_layout.addWidget(self.left_search_field)
        left_layout.addWidget(self.file_browser, 1)

        # Right panel
        self.preview = TextEditor()
        self.preview.setReadOnly(True)
        self.preview.setPlainText("No file selected")
        self.preview.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth
        )

        self.highlighter = IniHighlighter(
            self.preview.document()
        )
        self.apply_editor_preferences()

        # Image preview
        self.image_preview = QLabel()
        self.image_preview.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Ignored
        )
        self.original_pixmap = None
        self.image_preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.image_scroll = QScrollArea()
        self.image_scroll.setObjectName("imagePreview")
        self.image_scroll.viewport().setObjectName(
            "imagePreviewViewport"
        )
        self.image_scroll.setWidget(self.image_preview)
        self.image_scroll.setWidgetResizable(True)
        self.image_scroll_viewport = self.image_scroll.viewport()
        self.image_scroll_viewport.installEventFilter(self)

        # Preview stack

        # Find bar
        self.find_bar = QWidget()
        self.find_bar.setObjectName("editorSearchBar")
        self.find_layout = QHBoxLayout(self.find_bar)
        self.find_layout.setContentsMargins(4, 4, 4, 4)
        self.find_layout.setSpacing(4)
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("Find...")
        self.find_previous_button = QPushButton("↑")
        self.find_next_button = QPushButton("↓")
        self.find_case = QCheckBox("Match Case")
        self.find_whole_word = QCheckBox("Whole Word")
        self.find_count = QLabel("0 matches")
        self.find_close_button = QPushButton("×")

        for button in (
            self.find_previous_button,
            self.find_next_button,
            self.find_close_button
        ):
            button.setFixedSize(26, 26)

        self.find_previous_button.setToolTip(
            "Find Previous"
        )
        self.find_next_button.setToolTip(
            "Find Next"
        )
        self.find_close_button.setToolTip(
            "Close Search (Esc)"
        )

        self.find_count.setObjectName("searchMatchCount")
        if sys.platform == "win32":
            self.find_previous_button.setText("←")
            self.find_next_button.setText("→")

            self.find_input.setMinimumWidth(140)
            self.find_input.setMinimumHeight(26)

            for button in (
                self.find_previous_button,
                self.find_next_button,
                self.find_close_button,
            ):
                button.setFixedSize(28, 26)

            self.find_layout.setSpacing(6)

        self.find_layout.addWidget(self.find_input, 1)
        self.find_layout.addWidget(self.find_previous_button)
        self.find_layout.addWidget(self.find_next_button)
        self.find_layout.addWidget(self.find_case)
        self.find_layout.addWidget(self.find_whole_word)
        self.find_layout.addWidget(self.find_count)
        self.find_layout.addWidget(self.find_close_button)
        self.find_bar.hide()

        # Replace bar
        self.replace_bar = QWidget()
        self.replace_bar.setObjectName("editorReplaceBar")
        self.replace_layout = QHBoxLayout(self.replace_bar)
        self.replace_layout.setContentsMargins(4, 4, 4, 4)
        self.replace_layout.setSpacing(4)
        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("Replace with...")
        self.replace_button = QPushButton("Replace")
        self.replace_all_button = QPushButton("Replace All")
        self.replace_layout.addWidget(self.replace_input, 1)
        self.replace_layout.addWidget(self.replace_button)
        self.replace_layout.addWidget(self.replace_all_button)
        self.replace_bar.hide()
        self.preview_stack = QStackedWidget()
        self.text_panel = QWidget()
        self.text_layout = QVBoxLayout(self.text_panel)
        self.text_layout.setContentsMargins(0, 0, 0, 0)
        self.text_layout.setSpacing(0)
        self.text_layout.addWidget(self.find_bar)
        self.text_layout.addWidget(self.replace_bar)
        self.text_layout.addWidget(self.preview, 1)
        self.preview_stack.addWidget(self.text_panel)
        self.preview_stack.addWidget(self.image_scroll)
        self.w3d_panel = QWidget()
        w3d_layout = QVBoxLayout(self.w3d_panel)
        w3d_layout.setContentsMargins(0, 0, 0, 0)
        w3d_layout.setSpacing(0)
        self.w3d_info = W3DInfo()
        self.w3d_viewer = W3DViewer()
        self.w3d_animation_panel = W3DAnimationPanel()
        self.w3d_animation_controller = W3DAnimationController(
            self.w3d_viewer,
            self.w3d_animation_panel,
            self
        )
        self.w3d_animation_controller.errorOccurred.connect(
            lambda error: QMessageBox.warning(
                self, "W3D Animation", error
            )
        )
        self.w3d_info.object_list.itemChanged.connect(self.toggle_w3d_object)
        w3d_layout.addWidget(self.w3d_info)
        w3d_layout.addWidget(self.w3d_viewer, 1)
        w3d_layout.addWidget(self.w3d_animation_panel)
        self.preview_stack.addWidget(self.w3d_panel)

        self.w3d_drop_targets = [
            self.w3d_panel,
            self.w3d_info,
            self.w3d_viewer,
            self.w3d_animation_panel,
            self.w3d_info.texture_list,
            self.w3d_info.texture_list.viewport(),
            self.w3d_info.object_list,
            self.w3d_info.object_list.viewport(),
            self.w3d_animation_panel.animation_list,
            self.w3d_animation_panel.animation_list.viewport()
        ]

        for target in self.w3d_drop_targets:
            target.setAcceptDrops(True)
            target.installEventFilter(self)

        self.left_browser_viewport = self.file_browser.viewport()
        self.left_browser_viewport.installEventFilter(self)
        self.preview.cursorPositionChanged.connect(self.highlight_matches)

        # Find and Replace connections
        self.find_input.textChanged.connect(self.highlight_matches)
        self.find_input.returnPressed.connect(self.find_next)
        self.find_case.toggled.connect(self.highlight_matches)
        self.find_whole_word.toggled.connect(self.highlight_matches)
        self.find_next_button.clicked.connect(self.find_next)
        self.find_previous_button.clicked.connect(self.find_previous)
        self.find_close_button.clicked.connect(self.close_find_bar)
        self.replace_button.clicked.connect(self.replace_current)
        self.replace_all_button.clicked.connect(self.replace_all)
        self.replace_input.returnPressed.connect(self.replace_current)
        self.preview.textChanged.connect(self.highlight_matches)
        self.preview.cursorPositionChanged.connect(self.highlight_matches)
        self.preview_stack.currentChanged.connect(
            self.sync_search_panel
        )

        # Resizable panels
        from ui.splitter import StudioSplitter

        self.splitter = StudioSplitter(
            Qt.Orientation.Horizontal
        )
        self.splitter.addWidget(left_panel)
        self.splitter.addWidget(self.preview_stack)
        self.secondary_browser = SecondaryBrowser()
        self.secondary_browser.setMinimumWidth(180)

        from ui.favorites import FavoritesManager

        self.favorites_manager = FavoritesManager(self)
        self.favorites_bar.bind(self.favorites_manager)
        self.secondary_browser.favorites_bar.bind(
            self.favorites_manager
        )

        self.current_path = (
            self.favorites_manager.startup_location(self)
        )

        self.secondary_browser.current_path = (
            self.favorites_manager.startup_location(
                self.secondary_browser
            )
        )

        self.secondary_browser.load_directory()

        self.active_file_panel = self

        self.secondary_browser.file_browser.installEventFilter(self)
        self.secondary_browser.file_browser.viewport().installEventFilter(self)
        self.file_browser.installEventFilter(self)

        self.secondary_browser.file_browser.currentItemChanged.connect(
            self.update_extraction_actions
        )
        self.secondary_browser.file_browser.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.secondary_browser.file_browser.customContextMenuRequested.connect(self.show_secondary_context_menu)
        self.splitter.addWidget(self.secondary_browser)
        self.splitter.setSizes([300, 600, 300])
        self.splitter.setChildrenCollapsible(False)
        self.setCentralWidget(self.splitter)

        # Menu bar
        menu = self.menuBar()
        self.file_menu = menu.addMenu("File")
        self.file_menu.addAction(
            "New Archive...",
            self.new_archive,
            QKeySequence.StandardKey.New
        )
        self.file_menu.addAction(
            "Open Archive...",
            self.open_archive_dialog,
            QKeySequence.StandardKey.Open
        )
        self.file_menu.addSeparator()
        self.menu_save_action = self.file_menu.addAction(
            "Save",
            self.save_archive,
            QKeySequence.StandardKey.Save
        )
        self.menu_save_as_action = self.file_menu.addAction(
            "Save As...",
            self.save_archive_as,
            QKeySequence.StandardKey.SaveAs
        )
        self.file_menu.addSeparator()
        self.menu_close_action = self.file_menu.addAction(
            "Close Archive",
            self.close_archive,
            QKeySequence("Ctrl+W")
        )
        self.file_menu.addSeparator()

        self.settings_action = QAction("Settings…", self)

        self.settings_action.setMenuRole(
            QAction.MenuRole.PreferencesRole
        )

        self.settings_action.setShortcut(
            QKeySequence("Ctrl+,")
        )

        self.settings_action.triggered.connect(
            self.show_settings
        )

        self.file_menu.addAction(
            self.settings_action
        )

        self.edit_menu = menu.addMenu("Edit")

        self.menu_undo_action = self.edit_menu.addAction("Undo")
        self.menu_redo_action = self.edit_menu.addAction("Redo")

        self.edit_menu.addSeparator()

        self.menu_cut_action = self.edit_menu.addAction("Cut")
        self.menu_copy_action = self.edit_menu.addAction("Copy")
        self.menu_paste_action = self.edit_menu.addAction("Paste")

        self.edit_menu.addSeparator()

        self.menu_select_all_action = self.edit_menu.addAction("Select All")

        edit_commands = (
            (self.menu_undo_action, "undo", QKeySequence.StandardKey.Undo),
            (self.menu_redo_action, "redo", QKeySequence.StandardKey.Redo),
            (self.menu_cut_action, "cut", QKeySequence.StandardKey.Cut),
            (self.menu_copy_action, "copy", QKeySequence.StandardKey.Copy),
            (self.menu_paste_action, "paste", QKeySequence.StandardKey.Paste),
            (self.menu_select_all_action, "selectAll", QKeySequence.StandardKey.SelectAll),
        )

        for action, command, shortcut in edit_commands:
            action.setShortcuts(shortcut)
            action.triggered.connect(
                lambda checked=False, cmd=command:
                    self.dispatch_edit_command(cmd)
            )

        self.edit_menu.addSeparator()

        self.menu_find_action = self.edit_menu.addAction(
            "Find...", self.show_find_bar
        )
        self.menu_find_action.setShortcuts(
            QKeySequence.StandardKey.Find
        )

        self.menu_find_next_action = self.edit_menu.addAction(
            "Find Next", self.find_next
        )
        self.menu_find_next_action.setShortcuts(
            QKeySequence.StandardKey.FindNext
        )

        self.menu_find_previous_action = self.edit_menu.addAction(
            "Find Previous", self.find_previous
        )
        self.menu_find_previous_action.setShortcuts(
            QKeySequence.StandardKey.FindPrevious
        )

        self.menu_replace_action = self.edit_menu.addAction(
            "Replace...", self.show_replace_bar
        )
        self.menu_replace_action.setShortcut(
            QKeySequence("Ctrl+Alt+F")
        )

        self.edit_menu.addSeparator()

        self.menu_rename_action = self.edit_menu.addAction(
            "Rename", self.rename_selected_item
        )

        self.menu_rename_action.setShortcut(
            QKeySequence("Ctrl+R")
        )

        self.menu_trash_action = self.edit_menu.addAction(
            "Move to Trash",
            self.trash_selected_files
        )

        self.menu_trash_action.setShortcut(
            QKeySequence("Ctrl+Backspace")
        )

        self.menu_delete_action = self.edit_menu.addAction(
            "Delete Archive Item", self.delete_selected_item
        )

        self.edit_menu.aboutToShow.connect(self.update_edit_menu)

        self.view_menu = menu.addMenu("View")
        self.view_menu.addAction("Parent Directory", self.go_up)
        self.view_menu.addAction("Home Directory", self.go_home)
        self.tools_menu = menu.addMenu("Tools")
        self.menu_extract_action = self.tools_menu.addAction("Extract", self.extract_selected_item)
        self.menu_extract_to_action = self.tools_menu.addAction(
            "Extract to...", self.extract_selected_item_to
        )

        self.menu_extract_action.setShortcut(
            QKeySequence("Ctrl+E")
        )

        self.menu_extract_to_action.setShortcut(
            QKeySequence("Ctrl+Shift+E")
        )
        self.tools_menu.addSeparator()
        self.menu_add_action = self.tools_menu.addAction("Add Files...", self.add_files)
        self.menu_add_folder_action = self.tools_menu.addAction("Add Folder...", self.add_folder)
        self.tools_menu.addSeparator()
        self.conversion_menu = self.tools_menu.addMenu("Convert to")
        self.tools_menu.aboutToShow.connect(self.update_conversion_menu)
        help_menu = menu.addMenu("Help")
        about_action = QAction("About BigStudio", self)
        about_action.setMenuRole(QAction.MenuRole.AboutRole)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        # Keyboard navigation
        self.back_shortcut = QShortcut(
            QKeySequence("Backspace"), self.file_browser
        )
        self.back_shortcut.setContext(
            Qt.ShortcutContext.WidgetShortcut
        )
        self.back_shortcut.activated.connect(self.go_up)
        self.statusBar().showMessage("Ready")
        self.create_toolbar()
        self.file_browser.currentItemChanged.connect(self.update_toolbar)
        self.cursor_position_label = QLabel("Ln 1, Col 1")
        self.cursor_position_label.setStyleSheet("color: #999999; padding-right: 8px;")
        self.statusBar().addPermanentWidget(self.cursor_position_label)
        self.preview.cursorPositionChanged.connect(self.update_cursor_position)
        self.load_directory()
        self.update_toolbar()
        self.enter_shortcut = QShortcut(
            QKeySequence("Return"), self.file_browser

        )
        self.enter_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.enter_shortcut.activated.connect(self.open_selected_item)
        self.keypad_enter_shortcut = QShortcut(
            QKeySequence("Enter"), self.file_browser

        )
        self.keypad_enter_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.keypad_enter_shortcut.activated.connect(self.open_selected_item)

        # Find and Replace shortcuts
        self.find_escape_shortcut = QShortcut(
            QKeySequence("Escape"), self.text_panel
        )
        self.find_escape_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.find_escape_shortcut.activated.connect(self.close_find_bar)
        #Delete shortcut
        self.delete_shortcut = QShortcut(
            QKeySequence("Delete"), self.file_browser
        )
        self.delete_shortcut.setContext(
            Qt.ShortcutContext.WidgetShortcut
        )
        self.delete_shortcut.activated.connect(
            self.handle_file_delete
        )

        self.secondary_delete_shortcut = QShortcut(
            QKeySequence("Delete"),
            self.secondary_browser.file_browser
        )

        self.secondary_delete_shortcut.setContext(
            Qt.ShortcutContext.WidgetShortcut
        )

        self.secondary_delete_shortcut.activated.connect(
            self.handle_file_delete
        )
        self.restoreGeometry(
            self.settings.value("window_geometry", b"")
        )
        if self.settings.value(
            "layout_revision", 0, type=int
        ) < 1:
            self.splitter.setSizes([300, 600, 300])
            self.settings.setValue("layout_revision", 1)
        else:
            self.splitter.restoreState(
                self.settings.value("splitter_state", b"")
            )


        from PySide6.QtWidgets import QApplication

        QApplication.instance().focusChanged.connect(
            lambda *_: self.update_edit_menu()
        )

        QApplication.clipboard().dataChanged.connect(
            self.update_edit_menu
        )

        self.preview_stack.currentChanged.connect(
            lambda *_: self.update_edit_menu()
        )

        self.preview.selectionChanged.connect(
            self.update_edit_menu
        )

        self.preview.textChanged.connect(
            self.update_edit_menu
        )

        self.preview.undoAvailable.connect(
            lambda *_: self.update_edit_menu()
        )

        self.preview.redoAvailable.connect(
            lambda *_: self.update_edit_menu()
        )

        self.update_edit_menu()


        from PySide6.QtWidgets import QAbstractItemView

        for browser in (self, self.secondary_browser):
            browser.file_browser.itemSelectionChanged.connect(
                self.update_edit_menu
            )

        self.update_file_selection_modes()
        self.update_edit_menu()

        from ui.filesystem_monitor import FilesystemMonitor

        self._filesystem_monitor = FilesystemMonitor(self)
        self._filesystem_monitor.sync()


    def skip_single_folders(self):
        while True:
            prefix = self.archive_directory
            if prefix:
                prefix += "/"
            directories = set()
            has_files = False
            for entry in self.current_archive.entries:
                if not entry.name.startswith(prefix):
                    continue
                relative = entry.name[len(prefix):]
                if "/" in relative:
                    directories.add(relative.split("/", 1)[0])
                else:
                    has_files = True
            if has_files or len(directories) != 1:
                break
            self.archive_directory = prefix + next(iter(directories))

    def navigate_drive(self, path):
        self.audio_player.stop()
        if not self.stop_text_editing():
            return
        if self.current_archive is not None:
            if not self.confirm_archive_close():
                return
        self.current_archive = None
        self.archive_directory = ""
        self.current_path = path
        self.load_directory()
        self.file_browser.setFocus()

    def show_settings(self):
        from ui.settings_dialog import SettingsDialog

        dialog = SettingsDialog(self)
        dialog.exec()

    def show_path_menu(self, position):
        self.favorites_bar.show_path_menu(position)

    def navigate_breadcrumb(self, link):
        target = self.breadcrumb_targets[int(link)]
        self.audio_player.stop()
        if not self.stop_text_editing():
            return
        if isinstance(target, Path):
            if self.current_archive is not None:
                if not self.confirm_archive_close():
                    return
            self.current_archive = None
            self.archive_directory = ""
            self.current_path = target
            self.load_directory()
        else:
            self.archive_directory = target.removeprefix("archive:")
            self.load_archive_directory()        


    def update_breadcrumb(self):
        segments = []
        path = self.current_path
        for directory in reversed([path, *path.parents]):
            segments.append((directory.name or str(directory), directory))
        if self.current_archive is not None:
            segments.append((self.current_archive.path.name, "archive:"))
            parts = self.archive_directory.split("/")
            for index, part in enumerate(parts):
                if part:
                    target = "/".join(parts[:index + 1])
                    segments.append((part, f"archive:{target}"))
        self.breadcrumb_targets = []
        labels = []
        for index, (name, target) in enumerate(segments):
            self.breadcrumb_targets.append(target)
            name = escape(name)
            if index == len(segments) - 1:
                labels.append(f'<span style="color:{ACCENT};">{name}</span>')
            else:
                labels.append(
                    f'<a href="{index}" style="color:{TEXT};'
                    f'text-decoration:none;">{name}</a>'
                )
        separator = f'<span style="color:{SECONDARY_TEXT};"> › </span>'
        self.path_label.setText(separator.join(labels))

        if hasattr(self, "favorites_bar"):
            self.favorites_bar.update_state()

    def load_archive_directory(self):
        self.audio_player.stop()
        self.left_search_field.clear()
        self.file_browser.clear()
        prefix = self.archive_directory
        if prefix:
            prefix += "/"
        self.update_breadcrumb()
        directories = set()
        files = []
        for entry in self.current_archive.entries:
            if not entry.name.startswith(prefix):
                continue
            relative = entry.name[len(prefix):]
            if "/" in relative:
                directories.add(relative.split("/", 1)[0])
            else:
                files.append(entry)
        for directory in sorted(directories, key=str.lower):
            item = QListWidgetItem(directory)
            item.setIcon(file_icon(directory, is_directory=True))
            item.setData(Qt.ItemDataRole.UserRole, {
                "type": "directory",
                "path": prefix + directory
            })
            self.file_browser.addItem(item)
        for entry in sorted(files, key=lambda e: e.name.lower()):
            item = QListWidgetItem(entry.name.split("/")[-1])
            item.setIcon(file_icon(entry.name))
            item.setData(Qt.ItemDataRole.UserRole, {
                "type": "file",
                "entry": entry
            })
            self.file_browser.addItem(item)
        self.preview_stack.setCurrentWidget(self.text_panel)
        self.image_preview.clear()
        self.highlighter.setDocument(None)
        self.preview.setPlainText("No file selected")
        self.statusBar().showMessage(
            f"{self.current_archive.path.name} | "
            f"{self.file_browser.count()} items"
        )   
        self.file_browser.setFocus()
        self.update_toolbar()

        monitor = getattr(
            self,
            "_filesystem_monitor",
            None
        )

        if monitor is not None:
            monitor.sync()

    def create_toolbar(self):
        self.toolbar = QToolBar("Main Toolbar", self)
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.toolbar.setIconSize(QSize(20, 20))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.addToolBar(self.toolbar)
        self.up_action = QAction(
            toolbar_icon("up"),
            "Parent Directory",
            self
        )
        self.up_action.setToolTip("Parent Directory (Backspace)")
        self.up_action.triggered.connect(self.go_up)
        self.toolbar.addAction(self.up_action)
        self.home_action = QAction(
            toolbar_icon("home"),
            "Home",
            self
        )
        self.home_action.setToolTip("Go to Home Directory")
        self.home_action.triggered.connect(self.go_home)
        self.toolbar.addAction(self.home_action)
        self.toolbar.addSeparator()
        self.open_action = QAction(
            toolbar_icon("open"),
            "Open Archive",
            self
        )
        self.open_action.setToolTip("Open BIG Archive")
        self.open_action.triggered.connect(self.open_archive_dialog)
        self.new_action = QAction(
            toolbar_icon("new"),
            "New Archive",
            self
        )
        self.new_action.setToolTip("New BIG Archive")
        self.new_action.triggered.connect(self.new_archive)
        self.toolbar.addAction(self.new_action)
        self.toolbar.addAction(self.open_action)
        self.save_action = QAction(
            toolbar_icon("save"),
            "Save",
            self
        )
        self.save_action.setToolTip("Save Changes")
        self.save_action.triggered.connect(self.save_archive)
        self.toolbar.addAction(self.save_action)
        self.toolbar.addSeparator()
        self.extract_action = QAction(
            toolbar_icon("extract"),
            "Extract",
            self
        )
        self.extract_action.setToolTip("Extract Selected Item")
        self.extract_action.triggered.connect(self.extract_selected_item)
        self.toolbar.addAction(self.extract_action)
        self.add_action = QAction(
            toolbar_icon("add_file"),
            "Add Files",
            self
        )
        self.add_action.setToolTip("Add Files to Archive")
        self.add_action.triggered.connect(self.add_files)
        self.toolbar.addAction(self.add_action)
        self.add_folder_action = QAction(
            toolbar_icon("add_folder"),
            "Add Folder",
            self
        )
        self.add_folder_action.setToolTip("Add Folder to Archive")
        self.add_folder_action.triggered.connect(self.add_folder)
        self.toolbar.addAction(self.add_folder_action)

    def get_edit_target(self):
        from PySide6.QtWidgets import (
            QApplication,
            QLineEdit,
            QPlainTextEdit,
            QTextEdit
        )

        widget = QApplication.focusWidget()

        if isinstance(widget, (QLineEdit, QPlainTextEdit, QTextEdit)):
            return widget

        return None

    def update_file_selection_modes(self):
        from PySide6.QtWidgets import QAbstractItemView

        if not hasattr(self, "secondary_browser"):
            return

        for browser in (self, self.secondary_browser):
            mode = (
                QAbstractItemView.SelectionMode.ExtendedSelection
                if browser.current_archive is None
                else QAbstractItemView.SelectionMode.SingleSelection
            )

            if browser.file_browser.selectionMode() != mode:
                browser.file_browser.setSelectionMode(mode)

    def get_filesystem_panel(self):
        from PySide6.QtWidgets import QApplication

        widget = QApplication.focusWidget()

        for browser in (self, self.secondary_browser):
            view = browser.file_browser

            if widget is view or (
                widget is not None
                and view.isAncestorOf(widget)
            ):
                if browser.current_archive is None:
                    return browser

        return None

    def selected_local_paths(self, browser):
        if browser.current_archive is not None:
            return []

        paths = []

        for item in browser.file_browser.selectedItems():
            if item.isHidden():
                continue

            value = item.data(Qt.ItemDataRole.UserRole)

            if isinstance(value, str):
                path = Path(value)

                if path.exists() and not (path.is_symlink() or path.is_junction()):
                    paths.append(path)

        return paths

    def clipboard_local_paths(self):
        from PySide6.QtWidgets import QApplication

        mime = QApplication.clipboard().mimeData()

        if mime is None or not mime.hasUrls():
            return []

        paths = []

        for url in mime.urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())

                if path.exists() and not (path.is_symlink() or path.is_junction()):
                    paths.append(path)

        return paths

    def copy_files_to_clipboard(self, browser, cut=False):
        from PySide6.QtCore import QMimeData, QUrl
        from PySide6.QtWidgets import QApplication

        paths = self.selected_local_paths(browser)

        if not paths:
            return

        mime = QMimeData()

        mime.setUrls([
            QUrl.fromLocalFile(str(path))
            for path in paths
        ])

        if cut:
            mime.setData(
                "application/x-bigstudio-cut",
                b"1"
            )

        QApplication.clipboard().setMimeData(mime)

        operation = "Cut" if cut else "Copied"

        self.statusBar().showMessage(
            f"{operation}: {len(paths)} item(s)", 3000
        )

        self.update_edit_menu()

    def filesystem_signature(self, path):
        import stat

        path = Path(path)
        entries = []

        def inspect_entry(entry, relative):
            info = entry.lstat()

            if entry.is_junction():
                raise ValueError("Directory junctions are not supported in filesystem history.")
            if stat.S_ISLNK(info.st_mode):
                entries.append((
                    relative,
                    "link",
                    str(entry.readlink()),
                    info.st_mtime_ns,
                    info.st_ino,
                    info.st_dev
                ))

            elif stat.S_ISDIR(info.st_mode):
                entries.append((
                    relative,
                    "directory",
                    info.st_mtime_ns,
                    info.st_ino,
                    info.st_dev
                ))

                for child in sorted(
                    entry.iterdir(),
                    key=lambda p: p.name
                ):
                    inspect_entry(
                        child,
                        str(Path(relative) / child.name)
                    )

            elif stat.S_ISREG(info.st_mode):
                entries.append((
                    relative,
                    "file",
                    info.st_size,
                    info.st_mtime_ns,
                    info.st_ino,
                    info.st_dev
                ))

            else:
                raise ValueError(
                    f"Unsupported filesystem item: {entry}"
                )

        inspect_entry(path, ".")

        return tuple(entries)

    def filesystem_history(self):
        if not hasattr(self, "_filesystem_undo"):
            self._filesystem_undo = []
            self._filesystem_redo = []

        return (
            self._filesystem_undo,
            self._filesystem_redo
        )

    def record_filesystem_operation(self, records):
        undo, redo = self.filesystem_history()

        redo.clear()

        if not records:
            return

        undo.append(records)

        if len(undo) > 20:
            del undo[0]

    def clear_filesystem_history(self):
        undo, redo = self.filesystem_history()
        undo.clear()
        redo.clear()

    def history_path_exists(self, path):
        return path.exists() or (path.is_symlink() or path.is_junction())

    def history_path_protected(self, path):
        path = Path(path).resolve()

        for panel in (self, self.secondary_browser):
            archive = panel.current_archive

            if archive is not None:
                archive_path = getattr(
                    archive, "path", None
                )

                if archive_path is None:
                    return True

                archive_path = Path(
                    archive_path
                ).resolve()

                if (
                    archive_path == path
                    or archive_path.is_relative_to(path)
                ):
                    return True

            else:
                current = Path(
                    panel.current_path
                ).resolve()

                if (
                    current == path
                    or current.is_relative_to(path)
                ):
                    return True

        return False

    def history_copy_item(self, source, target):
        if self.history_path_exists(target):
            raise ValueError(
                f"Destination already exists: {target}"
            )

        if (source.is_symlink() or source.is_junction()):
            raise ValueError(
                "Symbolic link source is not supported."
            )

        if source.is_dir():
            for directory, dirs, files in os.walk(source, followlinks=False):
                if any((Path(directory) / name).is_junction() for name in dirs + files):
                    raise ValueError("Directory junctions are not supported in copied folders.")
            shutil.copytree(
                source,
                target,
                symlinks=True
            )
        else:
            with source.open("rb") as src:
                with target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)

            shutil.copystat(source, target)

    def apply_filesystem_history(self, redo=False):
        from PySide6.QtCore import QFile

        browser = self.get_filesystem_panel()

        if browser is None:
            return

        undo_stack, redo_stack = (
            self.filesystem_history()
        )

        origin = redo_stack if redo else undo_stack
        destination = undo_stack if redo else redo_stack

        if not origin:
            return

        if not self.stop_text_editing():
            return

        records = origin[-1]

        ordered = (
            list(records)
            if redo
            else list(reversed(records))
        )

        operation = "Redo" if redo else "Undo"

        try:
            for record in ordered:
                src = record["source"]
                dst = record["target"]
                kind = record["kind"]

                if redo:
                    if not self.history_path_exists(src):
                        raise ValueError(
                            f"Source no longer exists: {src}"
                        )

                    if self.history_path_exists(dst):
                        raise ValueError(
                            f"Destination already exists: {dst}"
                        )

                    if not dst.parent.is_dir():
                        raise ValueError(
                            f"Destination folder is missing: {dst.parent}"
                        )

                    if (
                        self.filesystem_signature(src)
                        != record["source_signature"]
                    ):
                        raise ValueError(
                            f"Source has changed: {src.name}"
                        )

                    if (
                        kind == "move"
                        and self.history_path_protected(src)
                    ):
                        raise ValueError(
                            f"Item is currently in use: {src.name}"
                        )

                else:
                    if not self.history_path_exists(dst):
                        raise ValueError(
                            f"Transferred item is missing: {dst}"
                        )

                    if (
                        self.filesystem_signature(dst)
                        != record["target_signature"]
                    ):
                        raise ValueError(
                            f"Transferred item has changed: {dst.name}"
                        )

                    if self.history_path_protected(dst):
                        raise ValueError(
                            f"Item is currently in use: {dst.name}"
                        )

                    if kind == "move":
                        if self.history_path_exists(src):
                            raise ValueError(
                                f"Original location is occupied: {src}"
                            )

                        if not src.parent.is_dir():
                            raise ValueError(
                                f"Original folder is missing: {src.parent}"
                            )

            completed = []

            for record in ordered:
                src = record["source"]
                dst = record["target"]
                kind = record["kind"]

                if redo:
                    if kind == "move":
                        if self.history_path_exists(dst):
                            raise ValueError(
                                f"Destination already exists: {dst}"
                            )

                        shutil.move(str(src), str(dst))

                    else:
                        self.history_copy_item(src, dst)

                    record["target_signature"] = (
                        self.filesystem_signature(dst)
                    )

                else:
                    if kind == "move":
                        if self.history_path_exists(src):
                            raise ValueError(
                                f"Original location is occupied: {src}"
                            )

                        shutil.move(str(dst), str(src))

                        record["source_signature"] = (
                            self.filesystem_signature(src)
                        )

                    else:
                        file = QFile(str(dst))

                        if not file.moveToTrash():
                            raise RuntimeError(
                                file.errorString()
                            )

                completed.append(record)

            origin.pop()
            destination.append(records)

            self.statusBar().showMessage(
                f"{operation}: {len(completed)} item(s)",
                5000
            )

        except Exception as error:
            if "completed" in locals():
                self.clear_filesystem_history()

                message = (
                    f"{error}\\n\\n"
                    f"{len(completed)} item(s) completed. "
                    "Filesystem history has been cleared for safety."
                )
            else:
                message = str(error)

            QMessageBox.warning(
                self,
                operation,
                message
            )

        finally:
            for panel in (self, self.secondary_browser):
                if panel.current_archive is None:
                    self._filesystem_monitor.refresh_panel(panel)

            highlighted = []

            for record in locals().get("completed", []):
                if redo:
                    highlighted.append(record["target"])

                elif record["kind"] == "move":
                    highlighted.append(record["source"])

            self._filesystem_monitor.highlight_destinations(
                highlighted
            )

            browser.file_browser.setFocus()
            self.update_edit_menu()

    def prepare_archive_drag(self, archive, value):
        import tempfile

        if not hasattr(self, "_archive_drag_storage"):
            self._archive_drag_storage = (
                tempfile.TemporaryDirectory(
                    prefix="BigStudio-Drag-"
                )
            )

        root = Path(
            self._archive_drag_storage.name
        ).resolve()

        destination = Path(
            tempfile.mkdtemp(
                prefix="extract-",
                dir=str(root)
            )
        ).resolve()

        if value["type"] == "file":
            entry = value["entry"]
            entries = [entry]
            prefix = None
            name = Path(entry.name).name

        elif value["type"] == "directory":
            prefix = value["path"] + "/"
            name = Path(value["path"]).name

            entries = [
                entry for entry in archive.entries
                if entry.name.startswith(prefix)
            ]

        else:
            raise ValueError("Unsupported archive item.")

        if not entries:
            raise ValueError("Archive item is empty.")

        if name in ("", ".", ".."):
            raise ValueError("Invalid archive item name.")

        target = destination / name

        if not target.resolve().is_relative_to(destination):
            raise ValueError("Unsafe archive item name.")

        try:
            from core.extraction_paths import safe_extraction_path, validate_output_collisions
            planned = [(entry, safe_extraction_path(
                destination, entry.name, single_file=prefix is None,
                folder=value["path"] if prefix is not None else None
            )) for entry in entries]
            validate_output_collisions(output for _, output in planned)
            for entry, output in planned:
                output.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                with output.open("xb") as stream:
                    stream.write(
                        archive.read_file(entry)
                    )

            return target

        except Exception:
            shutil.rmtree(
                destination,
                ignore_errors=True
            )
            raise

    def handle_archive_drop(
        self, browser, paths, destination
    ):
        if browser.current_archive is not None:
            return False

        if not hasattr(self, "_archive_drag_storage"):
            return False

        if not self.stop_text_editing():
            return False

        destination = Path(destination).resolve()

        if not destination.is_dir():
            return False

        root = Path(
            self._archive_drag_storage.name
        ).resolve()

        state = {
            "cancelled": False,
            "skip_all": False,
            "overwrite_all": False,
            "skipped_links": 0,
            "copied": 0
        }

        errors = []

        for path in paths:
            if state["cancelled"]:
                break

            try:
                path = Path(path).resolve()

                if not path.is_relative_to(root):
                    raise ValueError(
                        "Invalid archive drag source."
                    )

                target = destination / path.name

                if (
                    self.history_path_exists(target)
                    and self.history_path_protected(target)
                ):
                    raise ValueError(
                        "Destination item is currently in use."
                    )

                self.copy_local_item(
                    path,
                    destination,
                    state
                )

            except Exception as error:
                errors.append(
                    f"{path.name}: {error}"
                )

        if state["copied"]:
            self.clear_filesystem_history()

        for panel in (self, self.secondary_browser):
            if panel.current_archive is None:
                self._filesystem_monitor.refresh_panel(panel)

        self.set_active_file_panel(browser)
        browser.file_browser.setFocus()

        self.report_extraction(state)

        if errors:
            QMessageBox.warning(
                self,
                "Archive Drop",
                "\\n".join(errors)
            )

        self.update_edit_menu()

        return state["copied"] > 0

    def handle_filesystem_drop(
        self, browser, paths, destination
    ):
        if browser.current_archive is not None:
            return False

        destination = Path(destination).resolve()

        if not destination.is_dir():
            return False

        if not self.stop_text_editing():
            return False

        self.set_active_file_panel(browser)

        records = []
        errors = []
        completed = 0
        history_safe = True

        state = {
            "cancelled": False,
            "skip_all": False,
            "overwrite_all": False,
            "skipped_links": 0,
            "copied": 0
        }

        for path in paths:
            if state["cancelled"]:
                break

            try:
                path = Path(path)

                if not path.exists() or (path.is_symlink() or path.is_junction()):
                    continue

                source = path.resolve()
                target = destination / source.name

                if target.resolve() == source:
                    continue

                if (
                    source.is_dir()
                    and target.resolve().is_relative_to(source)
                ):
                    raise ValueError(
                        "Cannot copy a folder into itself."
                    )

                if (target.is_symlink() or target.is_junction()):
                    raise ValueError(
                        "Cannot overwrite a symbolic link."
                    )

                if self.history_path_exists(target):
                    if self.history_path_protected(target):
                        raise ValueError(
                            "Destination item is currently in use."
                        )

                    history_safe = False
                    before = state["copied"]

                    self.copy_local_item(
                        source,
                        destination,
                        state
                    )

                    if state["copied"] > before:
                        completed += 1

                else:
                    source_signature = (
                        self.filesystem_signature(source)
                    )

                    self.history_copy_item(source, target)

                    records.append({
                        "kind": "copy",
                        "source": source,
                        "target": target,
                        "source_signature": source_signature,
                        "target_signature":
                            self.filesystem_signature(target)
                    })

                    completed += 1

            except Exception as error:
                history_safe = False

                errors.append(
                    f"{path.name}: {error}"
                )

        if history_safe:
            if records:
                self.record_filesystem_operation(records)
        else:
            self.clear_filesystem_history()

        for panel in (self, self.secondary_browser):
            if panel.current_archive is None:
                self._filesystem_monitor.refresh_panel(panel)

        highlighted = set(
            state.get("destinations", ())
        )

        highlighted.update(
            record["target"]
            for record in records
        )

        self._filesystem_monitor.highlight_destinations(
            highlighted
        )

        browser.file_browser.setFocus()

        self.statusBar().showMessage(
            f"Copied {completed} item(s) by drag and drop",
            5000
        )

        if errors:
            QMessageBox.warning(
                self,
                "File Drop",
                "\\n".join(errors)
            )

        self.update_edit_menu()

        return completed > 0

    def duplicate_local_path(self, source_path):
        parent = source_path.parent

        if source_path.is_dir():
            stem = source_path.name
            suffix = ""
        else:
            stem = source_path.stem
            suffix = source_path.suffix

        candidate = parent / f"{stem} copy{suffix}"
        number = 2

        while candidate.exists() or (candidate.is_symlink() or candidate.is_junction()):
            candidate = parent / f"{stem} copy {number}{suffix}"
            number += 1

        return candidate

    def paste_files_from_clipboard(self, browser):
        from PySide6.QtCore import QMimeData, QUrl
        from PySide6.QtWidgets import QApplication

        if browser.current_archive is not None:
            return

        clipboard = QApplication.clipboard()
        mime = clipboard.mimeData()

        if mime is None:
            return

        cut = mime.hasFormat(
            "application/x-bigstudio-cut"
        )

        paths = self.clipboard_local_paths()

        if not paths:
            return

        destination = Path(browser.current_path).resolve()

        if not destination.is_dir():
            return

        if not self.stop_text_editing():
            return

        state = {
            "cancelled": False,
            "skip_all": False,
            "overwrite_all": False,
            "skipped_links": 0,
            "copied": 0
        }

        remaining = list(paths)
        completed = 0
        errors = []
        records = []
        history_safe = True

        for source_path in paths:
            if state["cancelled"]:
                break

            try:
                if source_path.is_symlink() or source_path.is_junction():
                    raise ValueError("Linked source is not supported.")
                source_path = source_path.resolve()
                target = destination / source_path.name

                if target.resolve() == source_path:
                    if cut:
                        continue

                    target = self.duplicate_local_path(
                        source_path
                    )

                    source_signature = (
                        self.filesystem_signature(source_path)
                    )

                    self.history_copy_item(
                        source_path,
                        target
                    )

                    records.append({
                        "kind": "copy",
                        "source": source_path,
                        "target": target,
                        "source_signature": source_signature,
                        "target_signature":
                            self.filesystem_signature(target)
                    })

                    completed += 1
                    continue

                if source_path.is_dir():
                    if target.resolve().is_relative_to(source_path):
                        raise ValueError(
                            "Cannot transfer a folder into itself."
                        )

                if (target.is_symlink() or target.is_junction()):
                    raise ValueError(
                        "Cannot overwrite a symbolic link."
                    )

                if cut:
                    if target.exists():
                        raise ValueError(
                            "Destination already exists. Move skipped."
                        )

                    if self.history_path_protected(source_path):
                        raise ValueError(
                            "Cannot move an item currently in use."
                        )

                    source_signature = (
                        self.filesystem_signature(source_path)
                    )

                    shutil.move(
                        str(source_path),
                        str(target)
                    )

                    records.append({
                        "kind": "move",
                        "source": source_path,
                        "target": target,
                        "source_signature": source_signature,
                        "target_signature":
                            self.filesystem_signature(target)
                    })

                    remaining = [
                        p for p in remaining
                        if p.resolve() != source_path
                    ]

                    completed += 1

                else:
                    if self.history_path_exists(target):
                        history_safe = False

                        before = state["copied"]

                        self.copy_local_item(
                            source_path,
                            destination,
                            state
                        )

                        if state["copied"] > before:
                            completed += 1

                    else:
                        source_signature = (
                            self.filesystem_signature(source_path)
                        )

                        self.history_copy_item(
                            source_path,
                            target
                        )

                        records.append({
                            "kind": "copy",
                            "source": source_path,
                            "target": target,
                            "source_signature": source_signature,
                            "target_signature":
                                self.filesystem_signature(target)
                        })

                        completed += 1

            except Exception as error:
                history_safe = False
                errors.append(
                    f"{source_path.name}: {error}"
                )

        if history_safe:
            if records:
                self.record_filesystem_operation(records)
        else:
            self.clear_filesystem_history()

        if cut:
            if remaining:
                new_mime = QMimeData()

                new_mime.setUrls([
                    QUrl.fromLocalFile(str(path))
                    for path in remaining
                    if path.exists()
                ])

                new_mime.setData(
                    "application/x-bigstudio-cut",
                    b"1"
                )

                clipboard.setMimeData(new_mime)
            else:
                clipboard.clear()

        for panel in (self, self.secondary_browser):
            if panel.current_archive is None:
                self._filesystem_monitor.refresh_panel(panel)

        highlighted = set(
            state.get("destinations", ())
        )

        highlighted.update(
            record["target"]
            for record in records
        )

        self._filesystem_monitor.highlight_destinations(
            highlighted
        )

        browser.file_browser.setFocus()

        self.statusBar().showMessage(
            f"Transferred {completed} item(s)", 5000
        )

        if errors:
            QMessageBox.warning(
                self,
                "File Transfer",
                "\n".join(errors)
            )

        self.update_edit_menu()

    def trash_selected_files(self, browser=None):
        from PySide6.QtCore import QFile

        if browser is None:
            browser = self.get_filesystem_panel()

        if browser is None:
            return

        if browser.current_archive is not None:
            return

        paths = self.selected_local_paths(browser)

        if not paths:
            return

        if not self.stop_text_editing():
            return

        open_archives = []

        for panel in (self, self.secondary_browser):
            archive = panel.current_archive

            if archive is not None:
                archive_path = getattr(
                    archive, "path", None
                )

                if archive_path is None:
                    QMessageBox.warning(
                        self,
                        "Move to Trash",
                        "Close open BIG archives before deleting files."
                    )
                    return

                open_archives.append(
                    Path(archive_path).resolve()
                )

        for selected in paths:
            resolved = selected.resolve()

            for archive_path in open_archives:
                if (
                    resolved == archive_path
                    or (
                        resolved.is_dir()
                        and archive_path.is_relative_to(resolved)
                    )
                ):
                    QMessageBox.warning(
                        self,
                        "Move to Trash",
                        "The selection contains an open BIG archive. "
                        "Close the archive first."
                    )
                    return

        if len(paths) == 1:
            message = (
                f"Move '{paths[0].name}' to Trash?"
            )
        else:
            message = (
                f"Move {len(paths)} selected items to Trash?"
            )

        answer = QMessageBox.question(
            self,
            "Move to Trash",
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        completed = 0
        errors = []

        for selected in paths:
            try:
                file = QFile(str(selected))

                if file.moveToTrash():
                    completed += 1
                else:
                    errors.append(
                        f"{selected.name}: {file.errorString()}"
                    )

            except Exception as error:
                errors.append(
                    f"{selected.name}: {error}"
                )

        for panel in (self, self.secondary_browser):
            if panel.current_archive is None:
                self._filesystem_monitor.refresh_panel(panel)

        browser.file_browser.setFocus()

        if completed:
            self.clear_filesystem_history()

        self.statusBar().showMessage(
            f"Moved {completed} item(s) to Trash",
            5000
        )

        if errors:
            QMessageBox.warning(
                self,
                "Move to Trash",
                "\\n".join(errors)
            )

        self.update_edit_menu()

    def handle_file_delete(self):
        browser = self.get_filesystem_panel()

        if browser is not None:
            self.trash_selected_files(browser)
            return

        if self.file_browser.hasFocus():
            if self.current_archive is not None:
                self.delete_selected_item()

    def dispatch_edit_command(self, command):
        target = self.get_edit_target()

        if target is not None:
            if command in {"undo", "redo", "cut", "paste"}:
                if target.isReadOnly():
                    return

            handler = getattr(target, command, None)

            if callable(handler):
                handler()

            self.update_edit_menu()
            return

        browser = self.get_filesystem_panel()

        if browser is None:
            return

        if command == "undo":
            self.apply_filesystem_history()

        elif command == "redo":
            self.apply_filesystem_history(redo=True)

        elif command == "copy":
            self.copy_files_to_clipboard(browser)

        elif command == "cut":
            self.copy_files_to_clipboard(browser, cut=True)

        elif command == "paste":
            self.paste_files_from_clipboard(browser)

        elif command == "selectAll":
            for index in range(browser.file_browser.count()):
                item = browser.file_browser.item(index)

                if not item.isHidden():
                    item.setSelected(True)

        self.update_edit_menu()

    def update_edit_menu(self):
        from PySide6.QtWidgets import QLineEdit, QApplication

        target = self.get_edit_target()

        visible = (
            self.preview_stack.currentWidget() == self.text_panel
        )

        editable = (
            visible and not self.preview.isReadOnly()
        )

        can_undo = False
        can_redo = False
        can_cut = False
        can_copy = False
        can_paste = False
        can_select_all = False

        if target is not None:
            writable = not target.isReadOnly()

            if isinstance(target, QLineEdit):
                selected = target.hasSelectedText()

                can_undo = writable and target.isUndoAvailable()
                can_redo = writable and target.isRedoAvailable()
                can_paste = (
                    writable
                    and bool(QApplication.clipboard().text())
                )
                can_select_all = bool(target.text())

            else:
                selected = target.textCursor().hasSelection()

                can_undo = (
                    writable
                    and target.document().isUndoAvailable()
                )

                can_redo = (
                    writable
                    and target.document().isRedoAvailable()
                )

                can_paste = writable and target.canPaste()
                can_select_all = not target.document().isEmpty()

            can_cut = writable and selected
            can_copy = selected

        browser = self.get_filesystem_panel()

        if target is None and browser is not None:
            undo, redo = self.filesystem_history()

            can_undo = bool(undo)
            can_redo = bool(redo)

            selected = bool(
                self.selected_local_paths(browser)
            )

            can_cut = selected
            can_copy = selected

            can_paste = bool(
                self.clipboard_local_paths()
            )

            can_select_all = any(
                not browser.file_browser.item(index).isHidden()
                for index in range(browser.file_browser.count())
            )

        self.menu_undo_action.setEnabled(can_undo)
        self.menu_redo_action.setEnabled(can_redo)
        self.menu_cut_action.setEnabled(can_cut)
        self.menu_copy_action.setEnabled(can_copy)
        self.menu_paste_action.setEnabled(can_paste)
        self.menu_select_all_action.setEnabled(can_select_all)

        self.menu_rename_action.setEnabled(
            self.can_rename_selected_item()
        )

        filesystem_panel = self.get_filesystem_panel()

        self.menu_trash_action.setEnabled(
            filesystem_panel is not None
            and bool(
                self.selected_local_paths(filesystem_panel)
            )
        )

        self.menu_find_action.setEnabled(visible)
        self.menu_find_next_action.setEnabled(visible)
        self.menu_find_previous_action.setEnabled(visible)
        self.menu_replace_action.setEnabled(editable)

    def update_toolbar(self):
        in_archive = self.current_archive is not None
        item = self.file_browser.currentItem()
        can_extract = False
        if item is not None:
            if in_archive:
                can_extract = True
            else:
                value = item.data(Qt.ItemDataRole.UserRole)
                path = Path(value)
                can_extract = path.is_file() or path.is_dir()
        self.save_action.setEnabled(in_archive or not self.preview.isReadOnly())
        self.add_action.setEnabled(in_archive)
        self.add_folder_action.setEnabled(in_archive)
        self.menu_save_action.setEnabled(
            in_archive or not self.preview.isReadOnly()
        )
        self.menu_save_as_action.setEnabled(in_archive)
        self.menu_close_action.setEnabled(in_archive)
        self.update_extraction_actions()
        self.menu_add_action.setEnabled(in_archive)
        self.menu_add_folder_action.setEnabled(in_archive)
        self.menu_delete_action.setEnabled(
            in_archive and item is not None
        )

    def filter_left_files(self, text):
        text = text.strip().casefold()

        previous_state = self.file_browser.blockSignals(True)

        try:
            for index in range(self.file_browser.count()):
                item = self.file_browser.item(index)
                item.setHidden(
                    text not in item.text().casefold()
                )
        finally:
            self.file_browser.blockSignals(previous_state)

    def load_directory(self):
        self.audio_player.stop()
        self.left_search_field.clear()
        self.file_browser.clear()
        self.update_breadcrumb()
        try:
            entries = sorted(
                self.current_path.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower())
            )
            for entry in entries:
                # Hide hidden files
                if entry.name.startswith("."):
                    continue
                item = QListWidgetItem(entry.name)
                item.setData(Qt.ItemDataRole.UserRole, str(entry))
                item.setIcon(file_icon(entry.name, entry.is_dir()))
                self.file_browser.addItem(item)
            self.preview_stack.setCurrentWidget(self.text_panel)
            self.image_preview.clear()
            self.highlighter.setDocument(None)
            self.preview.setPlainText("No file selected")
            self.statusBar().showMessage(
                f"{self.file_browser.count()} items"
            )
            self.file_browser.setFocus()
            self.update_toolbar()
        except OSError as error:
            self.statusBar().showMessage(str(error))

        monitor = getattr(
            self,
            "_filesystem_monitor",
            None
        )

        if monitor is not None:
            monitor.sync()


    def stop_text_editing(self):
        if not self.confirm_text_close():
            return False
        self.editing_entry = None
        self.editing_path = None
        self.original_text = ""
        self.preview.setReadOnly(True)
        self.update_toolbar()
        self.replace_bar.hide()
        self.statusBar().showMessage("Ready")
        return True
    
    def confirm_text_close(self):
        if self.editing_entry is None and self.editing_path is None:
            return True
        if self.preview.toPlainText() == self.original_text:
            return True
        answer = QMessageBox.question(
            self,
            "Unsaved Text Changes",
            "Do you want to keep your text changes?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.apply_text_changes()
        if answer == QMessageBox.StandardButton.Discard:
            self.preview.setPlainText(self.original_text)
            return True
        return False
    
    def apply_text_changes(self):

        if self.editing_entry is None and self.editing_path is None:

            return True

        if self.preview.toPlainText() == self.original_text:

            return True

        try:

            data = self.encode_edited_text()

            if self.editing_entry is not None:

                self.current_archive.replace_file(

                    self.editing_entry, data

                )

            else:

                self.editing_path.write_bytes(data)

            self.original_text = self.preview.toPlainText()

            self.statusBar().showMessage("Text changes applied", 3000)

            return True

        except Exception as error:

            QMessageBox.critical(self, "Editing Error", str(error))

            return False
        
    def encode_edited_text(self):

        text = self.preview.toPlainText()

        text = text.replace("\n", self.editing_newline)

        data = text.encode(self.editing_encoding)

        if self.editing_encoding == "utf-16-le":

            data = b"\xff\xfe" + data

        elif self.editing_encoding == "utf-16-be":

            data = b"\xfe\xff" + data

        return data
    
    def detect_text_format(self, data):

        if data.startswith(b"\xff\xfe"):

            encoding = "utf-16-le"

        elif data.startswith(b"\xfe\xff"):

            encoding = "utf-16-be"

        elif data.startswith(b"\xef\xbb\xbf"):

            encoding = "utf-8-sig"

        else:

            try:

                data.decode("utf-8")

                encoding = "utf-8"

            except UnicodeDecodeError:

                encoding = "cp1252"

        text = data.decode(encoding)

        if "\r\n" in text:

            newline = "\r\n"

        elif "\r" in text:

            newline = "\r"

        else:

            newline = "\n"

        return encoding, newline
    
    def start_text_editing(self, item):
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if self.current_archive is not None:
                entry = value["entry"]
                path = None
                data = self.current_archive.read_file(entry)
            else:
                entry = None
                path = Path(value)
                data = path.read_bytes()
            encoding, newline = self.detect_text_format(data)
            text = data.decode(encoding)
            if encoding in {"utf-16-le", "utf-16-be"}:
                text = text.removeprefix("\ufeff")
        except Exception as error:
            QMessageBox.critical(self, "Editing Error", str(error))
            return
        self.editing_entry = entry
        self.editing_path = path
        self.editing_encoding = encoding
        self.editing_newline = newline
        self.preview_item(item)
        self.preview.setPlainText(text)
        self.original_text = self.preview.toPlainText()
        self.preview.setReadOnly(False)
        self.update_toolbar()
        self.preview.setFocus()
        self.statusBar().showMessage("Editing file")


    def open_selected_item(self):

        item = self.file_browser.currentItem()

        if item is not None:

            self.open_item(item)

    def play_audio_item(self, item):
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if self.current_archive is not None:
                entry = value["entry"]
                data = self.current_archive.read_file(entry)
            else:
                data = Path(value).read_bytes()
            self.audio_player.play(data, item.text())
        except Exception as error:
            QMessageBox.critical(
                self,
                "Audio Playback Error",
                str(error)
            )

    def open_archive_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open BIG Archive",
            str(self.current_path),
            "BIG Archives (*.big *.BIG)"
        )
        if not filename:
            return
        if not self.stop_text_editing():
            return
        if self.current_archive is not None:
            if not self.confirm_archive_close():
                return
        try:
            path = Path(filename)
            archive = BigArchive(path)
            self.current_archive = archive
            self.current_path = path.parent
            self.archive_directory = ""
            self.skip_single_folders()
            self.load_archive_directory()
        except Exception as error:
            QMessageBox.critical(self, "Open Archive Error", str(error))        

    def open_item(self, item):
        if not self.stop_text_editing():
            return

        value = item.data(Qt.ItemDataRole.UserRole)
        if self.current_archive is not None:
            is_ini = (
                value["type"] == "file"
                and Path(value["entry"].name).suffix.lower() == ".ini"
            )
        else:
            path = Path(value)
            is_ini = path.is_file() and path.suffix.lower() == ".ini"
        self.highlighter.setDocument(
            self.preview.document() if is_ini else None
        )

        if self.current_archive is not None:
            if value["type"] == "directory":
                self.archive_directory = value["path"]
                self.skip_single_folders()
                self.load_archive_directory()
            elif value["type"] == "file":
                extension = Path(value["entry"].name).suffix.lower()
                if extension in {".wav", ".mp3"}:
                    self.play_audio_item(item)
                elif extension in {".ini", ".txt", ".str", ".xml"}:
                    self.start_text_editing(item)
            return

        path = Path(value)
        if path.is_file() and path.suffix.lower() in {
            ".wav", ".mp3"
        }:
            self.play_audio_item(item)
            return
        if path.is_file() and path.suffix.lower() in {
            ".ini", ".txt", ".str", ".xml"
        }:
            self.start_text_editing(item)
            return
        if path.is_dir():
            self.current_path = path
            self.load_directory()
        elif path.suffix.lower() == ".big":
            try:
                self.current_archive = BigArchive(path)
                self.archive_directory = ""
                self.skip_single_folders()
                self.load_archive_directory()
            except Exception as error:
                self.statusBar().showMessage(str(error))

    def open_external_archive(self, filename):
        path = Path(filename).expanduser().resolve()

        if not path.is_file() or path.suffix.lower() != ".big":
            return

        if not self.stop_text_editing():
            return

        if not self.confirm_archive_close():
            return

        try:
            archive = BigArchive(path)
        except Exception as error:
            QMessageBox.warning(self, "Open Archive", str(error))
            return

        self.current_path = path.parent
        self.current_archive = archive
        self.archive_directory = ""
        self.skip_single_folders()
        self.load_archive_directory()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def on_selection_changed(self, current, previous):

        if not self.stop_text_editing():

            self.file_browser.blockSignals(True)

            self.file_browser.setCurrentItem(previous)

            self.file_browser.blockSignals(False)

            self.preview.setFocus()

            return

        self.preview_item(current)

    def load_w3d_file_texture(self, name, folder):
        stem = Path(name).stem.casefold()
        folders = [folder, folder.parent / "Textures"]
        for directory in folders:
            if not directory.is_dir():
                continue
            for path in directory.iterdir():
                if path.is_file() and path.stem.casefold() == stem:
                    if path.suffix.lower() in {".dds", ".tga", ".png"}:
                        return path.read_bytes()
        return None

    def load_w3d_archive_texture(self, name):
        if self.current_archive is None:
            return None
        stem = Path(name).stem.casefold()
        for entry in self.current_archive.entries:
            path = Path(entry.name.replace("\\", "/"))
            if path.stem.casefold() == stem:
                if path.suffix.lower() in {".dds", ".tga", ".png"}:
                    return self.current_archive.read_file(entry)
        return None

    def load_w3d_file_skeleton(self, name, folder):
        stem = Path(name).stem.casefold()
        for path in folder.iterdir():
            if path.is_file() and path.stem.casefold() == stem:
                if path.suffix.lower() == ".w3d":
                    return path.read_bytes()
        return None

    def load_w3d_archive_skeleton(self, name):
        if self.current_archive is None:
            return None
        stem = Path(name).stem.casefold()
        for entry in self.current_archive.entries:
            path = Path(entry.name.replace("\\", "/"))
            if path.stem.casefold() == stem:
                if path.suffix.lower() == ".w3d":
                    return self.current_archive.read_file(entry)
        return None

    def toggle_w3d_object(self, item):
        index = item.data(Qt.ItemDataRole.UserRole)
        visible = item.checkState() == Qt.CheckState.Checked
        self.w3d_viewer.set_object_visible(index, visible)

    def load_embedded_w3d_animations(self, data):
        try:
            animations = parse_animations(data)
        except Exception as error:
            self.statusBar().showMessage(
                f"Embedded animation parsing failed: {error}",
                5000
            )
            return

        for animation in animations:
            try:
                self.w3d_animation_controller.append_animation(animation)
            except Exception as error:
                self.statusBar().showMessage(
                    f"Animation {animation.name}: {error}",
                    5000
                )

    def preview_w3d(self, data, texture_loader=None, skeleton_loader=None):
        self.w3d_animation_controller.clear()
        try:
            model = parse_w3d(data)
            self.current_w3d_data = data
            self.current_w3d_texture_loader = texture_loader
            if model.skeleton is None and model.skeleton_name and skeleton_loader:
                skeleton_data = skeleton_loader(model.skeleton_name)
                if skeleton_data is not None:
                    skeleton_name = parse_hierarchy_name(skeleton_data)
                    if skeleton_name.casefold() == model.skeleton_name.casefold():
                        model.skeleton = parse_skeleton(skeleton_data)
                        apply_skinning(model.meshes, model.skeleton)
            self.w3d_info.set_model(model)
            self.w3d_viewer.set_model(model, texture_loader)
            self.load_embedded_w3d_animations(data)
            self.preview_stack.setCurrentWidget(self.w3d_panel)
        except Exception as error:
            self.w3d_viewer.clear()
            self.preview_stack.setCurrentWidget(self.text_panel)
            self.preview.setPlainText(f"W3D preview failed:\n{error}")

    def preview_item(self, item):
        self.audio_player.stop()
        self.w3d_animation_controller.clear()
        self.w3d_viewer.clear()
        self.preview.setReadOnly(True)
        self.preview_stack.setCurrentWidget(self.text_panel)
        self.image_preview.clear()
        self.original_pixmap = None
        if item is None:
            return
        text_extensions = {".ini", ".txt", ".str", ".xml"}
        image_extensions = {".dds", ".tga", ".png"}
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if self.current_archive is not None:
                if value["type"] == "directory":
                    self.preview.setPlainText(
                        f"Folder\n\n{value['path']}"
                    )
                    return
                entry = value["entry"]
                extension = Path(entry.name).suffix.lower()
                if extension == ".w3d":
                    data = self.current_archive.read_file(entry)
                    self.preview_w3d(
                        data,
                        self.load_w3d_archive_texture,
                        self.load_w3d_archive_skeleton
                    )
                elif extension in image_extensions:
                    data = self.current_archive.read_file(entry)
                    pixmap = load_image(data)
                    self.original_pixmap = pixmap
                    self.preview_stack.setCurrentWidget(
                        self.image_scroll
                    )
                    self.fit_image()
                elif extension in text_extensions:
                    data = self.current_archive.read_file(entry)
                    self.preview.setPlainText(self.decode_text(data))
                    self.highlighter.rehighlight()
                else:
                    self.preview.setPlainText(
                        f"{entry.name}\n\n"
                        f"Size: {entry.size:,} bytes"
                    )
            else:
                path = Path(value)
                if path.is_dir():
                    self.preview.setPlainText(
                        f"Folder\n\n{path.name}"
                    )
                elif path.suffix.lower() == ".w3d":
                    self.preview_w3d(
                        path.read_bytes(),
                        lambda name: self.load_w3d_file_texture(name, path.parent),
                        lambda name: self.load_w3d_file_skeleton(name, path.parent)
                    )
                elif path.suffix.lower() in image_extensions:
                    pixmap = load_image(path.read_bytes())
                    self.original_pixmap = pixmap
                    self.preview_stack.setCurrentWidget(
                        self.image_scroll
                    )
                    self.fit_image()
                elif path.suffix.lower() in text_extensions:
                    self.preview.setPlainText(
                        self.decode_text(path.read_bytes())
                    )
                else:
                    self.preview.setPlainText(
                        f"{path.name}\n\n"
                        f"Type: {path.suffix}\n"
                        f"Size: {path.stat().st_size:,} bytes"
                    )
        except Exception as error:
            self.preview_stack.setCurrentWidget(self.text_panel)
            self.preview.setPlainText(str(error))


    def get_find_flags(self, backward=False):

        flags = QTextDocument.FindFlag(0)

        if self.find_case.isChecked():

            flags |= QTextDocument.FindFlag.FindCaseSensitively

        if self.find_whole_word.isChecked():

            flags |= QTextDocument.FindFlag.FindWholeWords

        if backward:

            flags |= QTextDocument.FindFlag.FindBackward

        return flags
     
    def find_next(self):

        self.find_text(backward=False)

    def find_previous(self):

        self.find_text(backward=True)

    def find_text(self, backward=False):

        if self.preview_stack.currentWidget() != self.text_panel:
            return

        query = self.find_input.text()

        if not query:
            return

        document = self.preview.document()
        cursor = self.preview.textCursor()
        flags = self.get_find_flags(backward)

        position = cursor.selectionStart()

        current_match = document.find(
            query,
            position,
            self.get_find_flags()
        )

        at_match = (
            not current_match.isNull()
            and current_match.selectionStart() == position
        )

        if not backward and at_match:
            position = current_match.selectionEnd()

        match = document.find(
            query,
            position,
            flags
        )

        if match.isNull():
            boundary = QTextCursor(document)

            boundary.movePosition(
                QTextCursor.MoveOperation.End
                if backward
                else QTextCursor.MoveOperation.Start
            )

            match = document.find(
                query,
                boundary,
                flags
            )

        if match.isNull():
            self.highlight_matches()
            return

        cursor = QTextCursor(document)
        cursor.setPosition(match.selectionStart())

        self.preview.setTextCursor(cursor)
        self.preview.ensureCursorVisible()
        self.preview.setFocus()
        self.highlight_matches()
     

    def highlight_matches(self):

        selections = []

        editor_cursor = self.preview.textCursor()

        current_line = QTextEdit.ExtraSelection()
        current_line.cursor = QTextCursor(editor_cursor)
        current_line.cursor.clearSelection()

        current_line.format.setBackground(
            QColor(CURRENT_LINE)
        )

        current_line.format.setProperty(
            QTextFormat.Property.FullWidthSelection,
            True
        )

        selections.append(current_line)

        query = self.find_input.text()
        count = 0

        if query and self.find_bar.isVisible():

            document = self.preview.document()
            cursor = QTextCursor(document)
            flags = self.get_find_flags()

            while True:

                cursor = document.find(
                    query,
                    cursor,
                    flags
                )

                if cursor.isNull():
                    break

                selection = QTextEdit.ExtraSelection()
                selection.cursor = QTextCursor(cursor)

                active = (
                    cursor.selectionStart()
                    <= editor_cursor.position()
                    < cursor.selectionEnd()
                )

                selection.format.setBackground(
                    QColor(
                        "#D99B50" if active else "#66552A"
                    )
                )

                selection.format.setForeground(
                    QColor(
                        "#202020" if active else "#FFFFFF"
                    )
                )

                selections.append(selection)
                count += 1

        self.preview.setExtraSelections(selections)

        self.find_count.setText(
            f"{count} match"
            if count == 1
            else f"{count} matches"
        )

    def replace_current(self):

        if self.preview.isReadOnly():
            return

        query = self.find_input.text()

        if not query:
            return

        cursor = self.preview.textCursor()
        document = self.preview.document()

        match = document.find(
            query,
            cursor.selectionStart(),
            self.get_find_flags()
        )

        if (
            match.isNull()
            or match.selectionStart()
            != cursor.selectionStart()
        ):
            self.find_next()
            return

        if (
            cursor.hasSelection()
            and match.selectionEnd()
            != cursor.selectionEnd()
        ):
            self.find_next()
            return

        match.insertText(self.replace_input.text())

        self.preview.setTextCursor(match)
        self.highlight_matches()
        self.find_next()

    def replace_all(self):

        if self.preview.isReadOnly():

            return

        query = self.find_input.text()

        if not query:

            return

        replacement = self.replace_input.text()

        document = self.preview.document()

        flags = self.get_find_flags()

        cursor = QTextCursor(document)

        cursor.beginEditBlock()

        count = 0

        while True:

            match = document.find(query, cursor, flags)

            if match.isNull():

                break

            match.insertText(replacement)

            cursor.setPosition(match.position())

            count += 1

        cursor.endEditBlock()

        self.highlight_matches()

        self.statusBar().showMessage(

            f"{count} occurrences replaced", 3000

        )
    def sync_search_panel(self):
        if self.preview_stack.currentWidget() != self.text_panel:
            self.find_bar.hide()
            self.replace_bar.hide()
            self.preview.setExtraSelections([])
        else:
            self.highlight_matches()

    def show_find_bar(self):
        if self.preview_stack.currentWidget() != self.text_panel:
            return
        self.find_bar.show()
        self.replace_bar.hide()
        self.find_input.setFocus()
        self.find_input.selectAll()
        self.highlight_matches()

    def show_replace_bar(self):

        if self.preview_stack.currentWidget() != self.text_panel:

            return

        if self.preview.isReadOnly():

            return

        self.find_bar.show()

        self.replace_bar.show()

        self.find_input.setFocus()

        self.find_input.selectAll()

    def close_find_bar(self):

        self.find_bar.hide()
        self.replace_bar.hide()

        self.highlight_matches()
        self.preview.setFocus()

    def decode_text(self, data):

        if data.startswith((b"\xff\xfe", b"\xfe\xff")):

            return data.decode("utf-16")

        try:

            return data.decode("utf-8-sig")

        except UnicodeDecodeError:

            return data.decode("cp1252", errors="replace")   

    def convert_image_item(self, item, target_format, browser=None):
        if browser is None:
            browser = self

        if item is None:
            return

        value = item.data(Qt.ItemDataRole.UserRole)
        target_format = target_format.upper()

        try:
            source_path = None

            if browser.current_archive is not None:
                entry = value["entry"]
                source_name = Path(entry.name).name
                data = browser.current_archive.read_file(entry)
            else:
                source_path = Path(value)
                source_name = source_path.name
                data = source_path.read_bytes()

            output_name = Path(source_name).with_suffix(
                f".{target_format.lower()}"
            )

            destination = self.extraction_destination()

            if destination is None:
                return

            from core.extraction_paths import safe_extraction_path
            output_path = safe_extraction_path(destination, str(output_name), single_file=True)

            if (output_path.is_symlink() or output_path.is_junction()):
                QMessageBox.warning(
                    self,
                    "Conversion",
                    "Cannot overwrite a symbolic link."
                )
                return

            if source_path is not None:
                same_source = (
                    source_path.resolve() == output_path.resolve()
                )

                if output_path.exists():
                    same_source = (
                        same_source
                        or source_path.samefile(output_path)
                    )

                if same_source:
                    QMessageBox.warning(
                        self,
                        "Conversion",
                        "The original image cannot be overwritten."
                    )
                    return

            if output_path.exists():
                if not output_path.is_file():
                    QMessageBox.warning(
                        self,
                        "Conversion",
                        "The output path is not a regular file."
                    )
                    return

                with output_path.open("rb") as existing:
                    if existing.read(4) in (b"BIGF", b"BIG4"):
                        QMessageBox.warning(
                            self,
                            "Conversion",
                            "Cannot overwrite a BIG archive."
                        )
                        return

                answer = QMessageBox.question(
                    self,
                    "Confirm Overwrite",
                    f"{output_path.name} already exists.\n"
                    "Do you want to overwrite it?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )

                if answer != QMessageBox.StandardButton.Yes:
                    return

            compression = None

            if target_format == "DDS":
                choice, accepted = QInputDialog.getItem(
                    self,
                    "DDS Compression",
                    "Select compression format:",
                    [
                        "Uncompressed RGBA",
                        "DXT1",
                        "DXT3",
                        "DXT5"
                    ],
                    3,
                    False
                )

                if not accepted:
                    return

                if choice != "Uncompressed RGBA":
                    compression = choice

            mipmaps = False

            if target_format == "DDS":
                answer = QMessageBox.question(
                    self,
                    "DDS Mipmaps",
                    "Generate mipmaps?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No
                    | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes
                )

                if answer == QMessageBox.StandardButton.Cancel:
                    return

                mipmaps = answer == QMessageBox.StandardButton.Yes

            convert_image(
                data,
                output_path,
                compression,
                mipmaps=mipmaps
            )

            self._filesystem_monitor.highlight_destinations(
                [output_path]
            )

            self.statusBar().showMessage(
                f"Image converted: {output_path}", 5000
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Conversion Error", str(error)
            )

    def set_active_file_panel(self, browser):
        self.active_file_panel = browser
        self.update_extraction_actions()

    def get_active_file_panel(self):
        return self.active_file_panel or self

    def update_extraction_actions(self, *args):
        self.update_file_selection_modes()
        if not hasattr(self, "extract_action"):
            return

        browser = self.get_active_file_panel()
        item = browser.file_browser.currentItem()
        enabled = False

        if item is not None:
            value = item.data(Qt.ItemDataRole.UserRole)

            if browser.current_archive is not None:
                enabled = True
            elif value:
                path = Path(value)
                enabled = path.is_file() or path.is_dir()

        self.extract_action.setEnabled(enabled)
        self.menu_extract_action.setEnabled(enabled)
        self.menu_extract_to_action.setEnabled(enabled)

    def extract_selected_item(self):
        browser = self.get_active_file_panel()
        item = browser.file_browser.currentItem()

        if item is not None:
            self.extract_item(item, browser=browser)


    def extraction_destination(self, choose_destination=False):
        desktop = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation
        )
        destination = Path(desktop) if desktop else Path.home() / "Desktop"

        if choose_destination:
            selected = QFileDialog.getExistingDirectory(
                self,
                "Select Extraction Directory",
                str(destination)
            )
            if not selected:
                return None
            destination = Path(selected)

        return destination.resolve()

    def confirm_extraction_overwrite(self, output_path, state):
        if not output_path.exists():
            return True

        if state["skip_all"]:
            return False

        if state["overwrite_all"]:
            return True

        answer = QMessageBox.question(
            self,
            "Confirm Overwrite",
            f"{output_path.name} already exists.\n"
            "Do you want to overwrite it?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.YesToAll |
            QMessageBox.StandardButton.No |
            QMessageBox.StandardButton.NoToAll |
            QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Cancel:
            state["cancelled"] = True
            return False

        if answer == QMessageBox.StandardButton.NoToAll:
            state["skip_all"] = True
            return False

        if answer == QMessageBox.StandardButton.YesToAll:
            state["overwrite_all"] = True
            return True

        return answer == QMessageBox.StandardButton.Yes

    def copy_local_item(self, source_path, destination, state):
        if source_path.is_symlink() or source_path.is_junction():
            raise ValueError("Linked source is not supported.")
        source_path = source_path.resolve()
        target = destination / source_path.name

        if target.resolve() == source_path:
            raise ValueError(
                "The source and destination are the same."
            )

        if source_path.is_dir():
            if target.resolve().is_relative_to(source_path):
                raise ValueError(
                    "Cannot copy a folder into itself."
                )

        def copy_entry(src, dst):
            if state["cancelled"]:
                return

            if (src.is_symlink() or src.is_junction()):
                state["skipped_links"] += 1
                return

            if (dst.is_symlink() or dst.is_junction()):
                raise ValueError(
                    f"Cannot overwrite a symbolic link: {dst}"
                )

            if src.is_dir():
                if dst.exists() and not dst.is_dir():
                    raise ValueError(
                        f"Destination is not a folder: {dst}"
                    )

                created = not dst.exists()

                dst.mkdir(parents=True, exist_ok=True)

                if created:
                    state.setdefault(
                        "destinations", set()
                    ).add(dst)

                for child in src.iterdir():
                    copy_entry(child, dst / child.name)
                    if state["cancelled"]:
                        break

            elif src.is_file():
                if dst.exists() and not dst.is_file():
                    raise ValueError(
                        f"Destination is not a file: {dst}"
                    )

                if dst.exists() and self.history_path_protected(dst):
                    raise ValueError("Destination item is currently in use.")
                if not self.confirm_extraction_overwrite(dst, state):
                    return

                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                state["copied"] += 1

                state.setdefault(
                    "destinations", set()
                ).add(dst)

        copy_entry(source_path, target)

    def extract_item(self, item, choose_destination=False, browser=None):
        value = item.data(Qt.ItemDataRole.UserRole)

        archive = (
            self.current_archive
            if browser is None
            else browser.current_archive
        )

        state = {
            "overwrite_all": False,
            "skip_all": False,
            "cancelled": False,
            "copied": 0,
            "skipped_links": 0
        }

        try:
            destination = self.extraction_destination(
                choose_destination
            )

            if destination is None:
                return

            destination.mkdir(parents=True, exist_ok=True)
            whole_archive = archive is None

            if whole_archive:
                path = Path(value)

                if (path.is_symlink() or path.is_junction()):
                    raise ValueError(
                        "Symbolic links are not supported for extraction."
                    )

                if path.is_file() and path.suffix.lower() == ".big":
                    archive = BigArchive(path)
                else:
                    self.copy_local_item(path, destination, state)
                    self.report_extraction(state)
                    return

            if whole_archive:
                entries = archive.entries

            elif value["type"] == "file":
                entries = [value["entry"]]

            else:
                prefix = value["path"] + "/"
                entries = [
                    entry for entry in archive.entries
                    if entry.name.startswith(prefix)
                ]

            from core.extraction_paths import (
                safe_extraction_path,
                validate_output_collisions
            )

            planned_outputs = []

            for entry in entries:
                output_path = safe_extraction_path(
                    destination,
                    entry.name,
                    single_file=(
                        not whole_archive
                        and value["type"] == "file"
                    ),
                    folder=(
                        None
                        if whole_archive or value["type"] == "file"
                        else value["path"]
                    )
                )

                if output_path.exists() and not output_path.is_file():
                    raise ValueError(
                        f"Destination is not a file: {output_path}"
                    )

                planned_outputs.append((entry, output_path))

            validate_output_collisions(
                output_path
                for _, output_path in planned_outputs
            )

            for entry, output_path in planned_outputs:
                if state["cancelled"]:
                    break

                if (output_path.resolve() == archive.path.resolve()
                    or (output_path.exists() and output_path.samefile(archive.path))
                    or self.history_path_protected(output_path)):
                    raise ValueError(
                        "Cannot overwrite the source archive."
                    )

                if not self.confirm_extraction_overwrite(
                    output_path, state
                ):
                    if state["cancelled"]:
                        break
                    continue

                output_path.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                data = archive.read_file(entry)
                output_path.write_bytes(data)
                state["copied"] += 1

                state.setdefault(
                    "destinations", set()
                ).add(output_path)

            self.report_extraction(state)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Extraction Error",
                str(error)
            )

    def report_extraction(self, state):
        count = state["copied"]

        self._filesystem_monitor.highlight_destinations(
            state.get("destinations", ())
        )

        if state["cancelled"]:
            message = f"Extraction cancelled — {count} file(s) copied"
        else:
            message = f"Extraction complete — {count} file(s) copied"

        if state["skipped_links"]:
            message += (
                f" | {state['skipped_links']} symbolic link(s) skipped"
            )

        self.statusBar().showMessage(message, 6000)



    def delete_item(self, item):
        if not self.stop_text_editing():
            return
        if self.current_archive is None:
            return
        value = item.data(Qt.ItemDataRole.UserRole)
        try:
            if value["type"] == "file":
                self.current_archive.delete_file(value["entry"])
            else:
                self.current_archive.delete_folder(value["path"])
            self.load_archive_directory()
        except Exception as error:
            QMessageBox.critical(self, "Deletion Error", str(error))





    def get_rename_panel(self):
        from PySide6.QtWidgets import QApplication

        widget = QApplication.focusWidget()

        for browser in (self, self.secondary_browser):

            view = browser.file_browser

            if widget is view or (
                widget is not None
                and view.isAncestorOf(widget)
            ):
                return browser

        return None

    def can_rename_selected_item(self):

        browser = self.get_rename_panel()

        if browser is None:
            return False

        if browser.current_archive is None:
            return self.can_rename_local_item(browser)

        if browser is not self:
            return False

        selected = browser.file_browser.selectedItems()

        if len(selected) != 1:
            return False

        item = selected[0]

        if item.isHidden():
            return False

        value = item.data(Qt.ItemDataRole.UserRole)

        if not isinstance(value, dict):
            return False

        if value.get("type") not in {"file", "directory"}:
            return False

        if value.get("type") == "file":
            if value.get("entry") is None:
                return False

        return (
            self.get_item_extension(item, browser)
            != ".w3d"
        )

    def rename_selected_item(self):

        if not self.can_rename_selected_item():
            return

        browser = self.get_rename_panel()

        if browser.current_archive is None:
            self.rename_local_item(browser)

        else:
            item = browser.file_browser.selectedItems()[0]
            self.rename_item(item)

    def can_rename_local_item(self, browser):

        if browser.current_archive is not None:
            return False

        selected = browser.file_browser.selectedItems()

        if len(selected) != 1:
            return False

        paths = self.selected_local_paths(browser)

        if len(paths) != 1:
            return False

        path = paths[0]

        try:
            return (
                (path.is_file() or path.is_dir())
                and not (
                    path.is_file()
                    and path.suffix.lower() == ".w3d"
                )
                and not self.history_path_protected(path)
            )

        except (OSError, RuntimeError):
            return False

    def rename_local_item(self, browser):

        if not self.can_rename_local_item(browser):
            return

        source = self.selected_local_paths(browser)[0]

        if not self.stop_text_editing():
            return

        from PySide6.QtWidgets import (
            QInputDialog, QLineEdit
        )

        dialog = QInputDialog(self)
        dialog.setWindowTitle("Rename")
        dialog.setLabelText("New name:")
        dialog.setTextValue(source.name)
        dialog.resize(420, 120)

        from PySide6.QtCore import QTimer

        def position_rename_cursor():
            field = dialog.findChild(QLineEdit)

            if field is None:
                return

            field.setFocus()
            field.deselect()

            if source.is_file() and source.suffix:
                position = len(source.stem)
            else:
                position = len(source.name)

            field.setCursorPosition(position)

        QTimer.singleShot(0, position_rename_cursor)

        if not dialog.exec():
            return

        new_name = dialog.textValue()

        if new_name == source.name:
            return

        if (
            not new_name.strip()
            or new_name in {".", ".."}
            or new_name.startswith(".")
            or new_name != new_name.strip()
            or any(
                character in new_name
                for character in '/\\:'
            )
            or any(
                ord(character) < 32
                for character in new_name
            )
        ):
            QMessageBox.warning(
                self,
                "Rename",
                "Please enter a valid file or folder name."
            )
            return

        target = source.parent / new_name

        if source.is_file():
            if source.suffix.lower() != target.suffix.lower():

                answer = QMessageBox.question(
                    self,
                    "Change File Extension",
                    "Changing the file extension may affect "
                    "how the file is opened. Continue?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )

                if answer != QMessageBox.StandardButton.Yes:
                    return

        renamed = False

        try:

            if not source.exists() or (source.is_symlink() or source.is_junction()):
                raise ValueError(
                    "The original item is no longer available."
                )

            if self.history_path_protected(source):
                raise ValueError(
                    "Cannot rename an item currently in use."
                )

            if self.history_path_exists(target):
                raise ValueError(
                    "An item with this name already exists."
                )

            signature = self.filesystem_signature(source)

            source.rename(target)
            renamed = True

            self.record_filesystem_operation([{
                "kind": "move",
                "source": source,
                "target": target,
                "source_signature": signature,
                "target_signature":
                    self.filesystem_signature(target)
            }])

        except Exception as error:

            if renamed:
                self.clear_filesystem_history()

                message = (
                    f"The item was renamed, but undo history "
                    f"could not be recorded: {error}"
                )

            else:
                message = str(error)

            QMessageBox.warning(
                self,
                "Rename",
                message
            )

        if renamed:

            for panel in (self, self.secondary_browser):

                if panel.current_archive is None:
                    self._filesystem_monitor.refresh_panel(panel)

            self._filesystem_monitor.highlight_destinations(
                [target]
            )

            browser.file_browser.setFocus()

            self.statusBar().showMessage(
                f"Renamed: {source.name} → {target.name}",
                5000
            )

        self.update_edit_menu()

    def rename_item(self, item):
        if not self.stop_text_editing():

            return

        if self.current_archive is None:

            return

        value = item.data(Qt.ItemDataRole.UserRole)

        new_name, accepted = QInputDialog.getText(

            self,

            "Rename",

            "New name:",

            text=item.text()

        )

        if not accepted or new_name == item.text():

            return

        try:

            if value["type"] == "file":

                self.current_archive.rename_file(

                    value["entry"], new_name

                )

            else:

                self.current_archive.rename_folder(

                    value["path"], new_name

                )

            self.load_archive_directory()

        except Exception as error:

            QMessageBox.critical(self, "Rename Error", str(error))

    def replace_item(self, item):
        if not self.stop_text_editing():

            return

        if self.current_archive is None:

            return

        value = item.data(Qt.ItemDataRole.UserRole)

        if value["type"] != "file":

            return

        filename, _ = QFileDialog.getOpenFileName(

            self,

            "Select Replacement File"

        )

        if not filename:

            return

        try:

            data = Path(filename).read_bytes()

            self.current_archive.replace_file(

                value["entry"], data

            )

            self.preview_item(item)

        except Exception as error:

            QMessageBox.critical(self, "Replacement Error", str(error))

    def add_files(self):
        if not self.stop_text_editing():
            return
        if self.current_archive is None:
            return
        filenames, _ = QFileDialog.getOpenFileNames(
            self, "Select Files to Add"
        )
        if not filenames:
            return
        replace_all = False
        skip_all = False
        try:
            for filename in filenames:
                path = Path(filename)
                name = (
                    f"{self.archive_directory}/{path.name}"
                    if self.archive_directory
                    else path.name
                )
                existing = next(
                    (entry for entry in self.current_archive.entries
                    if entry.name.casefold() == name.casefold()),
                    None
                )
                if existing is not None:
                    if skip_all:
                        continue
                    if not replace_all:
                        answer = QMessageBox.question(
                            self,
                            "Confirm Replacement",
                            f"{name} already exists.\n"
                            "Do you want to replace it?",
                            QMessageBox.StandardButton.Yes |
                            QMessageBox.StandardButton.YesToAll |
                            QMessageBox.StandardButton.No |
                            QMessageBox.StandardButton.NoToAll |
                            QMessageBox.StandardButton.Cancel,
                            QMessageBox.StandardButton.No
                        )
                        if answer == QMessageBox.StandardButton.Cancel:
                            break
                        if answer == QMessageBox.StandardButton.No:
                            continue
                        if answer == QMessageBox.StandardButton.NoToAll:
                            skip_all = True
                            continue
                        if answer == QMessageBox.StandardButton.YesToAll:
                            replace_all = True
                    self.current_archive.replace_file(
                        existing, path.read_bytes()
                    )
                else:
                    self.current_archive.add_file(
                        name, path.read_bytes()
                    )
        except Exception as error:
            QMessageBox.critical(self, "Addition Error", str(error))
        self.load_archive_directory()


    def add_folder(self):
        if not self.stop_text_editing():
            return
        if self.current_archive is None:
            return
        directory = QFileDialog.getExistingDirectory(
            self, "Select Folder to Add"
        )
        if not directory:
            return
        folder = Path(directory)
        replace_all = False
        skip_all = False
        try:
            for path in folder.rglob("*"):
                if not path.is_file():
                    continue
                relative = path.relative_to(folder.parent).as_posix()
                name = (
                    f"{self.archive_directory}/{relative}"
                    if self.archive_directory
                    else relative
                )
                existing = next(
                    (entry for entry in self.current_archive.entries
                     if entry.name.casefold() == name.casefold()),
                    None
                )
                if existing is not None:
                    if skip_all:
                        continue
                    if not replace_all:
                        answer = QMessageBox.question(
                            self,
                            "Confirm Replacement",
                            f"{name} already exists.\n"
                            "Do you want to replace it?",
                            QMessageBox.StandardButton.Yes |
                            QMessageBox.StandardButton.YesToAll |
                            QMessageBox.StandardButton.No |
                            QMessageBox.StandardButton.NoToAll |
                            QMessageBox.StandardButton.Cancel,
                            QMessageBox.StandardButton.No
                        )
                        if answer == QMessageBox.StandardButton.Cancel:
                            break
                        if answer == QMessageBox.StandardButton.No:
                            continue
                        if answer == QMessageBox.StandardButton.NoToAll:
                            skip_all = True
                            continue
                        if answer == QMessageBox.StandardButton.YesToAll:
                            replace_all = True
                    self.current_archive.replace_file(
                        existing, path.read_bytes()
                    )
                else:
                    self.current_archive.add_file(
                        name, path.read_bytes()
                    )
        except Exception as error:
            QMessageBox.critical(self, "Addition Error", str(error))
        self.load_archive_directory()


    def new_archive(self):
        if not self.stop_text_editing():
            return
        if not self.confirm_archive_close():
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Create New Archive",
            str(self.current_path / "Untitled.big"),
            "BIG Archives (*.big)"
        )
        if not filename:
            return
        path = Path(filename)
        if path.suffix.lower() != ".big":
            path = path.with_name(path.name + ".big")
        if path.exists():
            QMessageBox.warning(
                self,
                "New Archive",
                "A file with this name already exists."
            )
            return
        self.current_archive = BigArchive.create(path)
        self.current_path = path.parent
        self.archive_directory = ""
        self.load_archive_directory()
        
        

    def save_archive(self):
        if not self.apply_text_changes():

            return False

        if self.current_archive is None:

            return True

        if not self.current_archive.modified:

            return True

        try:

            self.current_archive.save()

            self.statusBar().showMessage("Archive saved", 3000)

            return True

        except Exception as error:

            QMessageBox.critical(

                self,

                "Save Error",

                str(error)

            )

            return False
        


    def save_archive_as(self):
        if not self.stop_text_editing():
            return False
        if self.current_archive is None:
            return False
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Archive As",
            str(self.current_archive.path),
            "BIG Archives (*.big)"
        )
        if not filename:
            return False
        path = Path(filename)
        if path.suffix.lower() != ".big":
            path = path.with_name(path.name + ".big")
        try:
            self.current_archive.save(path)
            self.current_path = path.parent
            self.load_archive_directory()
            self.statusBar().showMessage("Archive saved", 3000)
            return True
        except Exception as error:
            QMessageBox.critical(
                self,
                "Save Error",
                str(error)
            )
            return False
        


    def confirm_archive_close(self):
        if self.current_archive is None:
            return True
        if not self.current_archive.modified:
            return True
        answer = QMessageBox.question(
            self,
            "Unsaved Changes",
            "Do you want to save your changes?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save_archive()
        if answer == QMessageBox.StandardButton.Discard:
            return True
        return False


    def get_item_extension(self, item, browser=None):
        if browser is None:
            browser = self

        if item is None:
            return ""

        value = item.data(Qt.ItemDataRole.UserRole)

        if browser.current_archive is not None:
            if value["type"] != "file":
                return ""

            return Path(value["entry"].name).suffix.lower()

        path = Path(value)

        if not path.is_file():
            return ""

        return path.suffix.lower()

    def populate_conversion_menu(self, menu, item, browser):
        extension = self.get_item_extension(item, browser)
        formats = {".dds", ".tga", ".png"}

        if extension not in formats:
            return False

        for target in sorted(formats - {extension}):
            target_format = target[1:].upper()

            menu.addAction(
                target_format,
                lambda checked=False, fmt=target_format:
                    self.convert_image_item(item, fmt, browser)
            )

        return True

    def update_conversion_menu(self):
        self.conversion_menu.clear()

        browser = self.get_active_file_panel()
        item = browser.file_browser.currentItem()

        enabled = self.populate_conversion_menu(
            self.conversion_menu,
            item,
            browser
        )

        self.conversion_menu.setEnabled(enabled)


    def add_conversion_menu(
        self, menu, item, extension, browser=None
    ):
        if browser is None:
            browser = self

        if extension not in {".dds", ".tga", ".png"}:
            return

        convert_menu = menu.addMenu("Convert to")

        self.populate_conversion_menu(
            convert_menu,
            item,
            browser
        )




    def show_context_menu(self, position):
        item = self.file_browser.itemAt(position)

        if item is not None:
            self.show_file_context_menu(
                self, item, position
            )

    def show_file_context_menu(
        self, browser, item, position
    ):
        self.set_active_file_panel(browser)

        value = item.data(Qt.ItemDataRole.UserRole)
        extension = self.get_item_extension(item, browser)

        w3d_active = (
            self.preview_stack.currentWidget() == self.w3d_panel
            and self.w3d_viewer.model is not None
        )

        preserve_preview = (
            browser is self
            and w3d_active
            and extension in {
                ".w3d", ".dds", ".tga", ".png"
            }
        )

        if (
            not preserve_preview
            and not (
                browser.current_archive is None
                and item.isSelected()
            )
        ):
            browser.file_browser.setCurrentItem(item)

            if browser.file_browser.currentItem() != item:
                return

        menu = QMenu(self)

        if browser.current_archive is None:
            if not item.isSelected():
                browser.file_browser.clearSelection()
                item.setSelected(True)

            menu.addAction(
                "Cut",
                lambda: self.copy_files_to_clipboard(
                    browser, cut=True
                )
            )

            menu.addAction(
                "Copy",
                lambda: self.copy_files_to_clipboard(
                    browser
                )
            )

            paste_action = menu.addAction(
                "Paste",
                lambda: self.paste_files_from_clipboard(
                    browser
                )
            )

            paste_action.setEnabled(
                bool(self.clipboard_local_paths())
            )

            menu.addSeparator()

            rename_action = menu.addAction(
                "Rename",
                lambda: self.rename_local_item(browser)
            )

            rename_action.setEnabled(
                self.can_rename_local_item(browser)
            )

            trash_action = menu.addAction(
                "Move to Trash",
                lambda: self.trash_selected_files(browser)
            )

            trash_action.setEnabled(
                bool(self.selected_local_paths(browser))
            )

            menu.addSeparator()


        if browser.current_archive is not None:
            can_extract = True
        else:
            path = Path(value)
            can_extract = path.is_file() or path.is_dir()

        if can_extract:
            menu.addAction(
                "Extract",
                lambda: self.extract_item(
                    item, False, browser
                )
            )

            menu.addAction(
                "Extract to...",
                lambda: self.extract_item(
                    item, True, browser
                )
            )

        if extension in {".dds", ".tga", ".png"}:
            if not menu.isEmpty():
                menu.addSeparator()

            self.add_conversion_menu(
                menu, item, extension, browser
            )

        if w3d_active:
            if extension in {".dds", ".tga", ".png"}:
                if not menu.isEmpty():
                    menu.addSeparator()

                menu.addAction(
                    "Assign Texture",
                    lambda: self.assign_w3d_texture(
                        item, browser
                    )
                )

            elif extension == ".w3d":
                if not menu.isEmpty():
                    menu.addSeparator()

                menu.addAction(
                    "Assign Skeleton",
                    lambda: self.assign_w3d_skeleton(
                        item, browser
                    )
                )

                menu.addAction(
                    "Assign Animation",
                    lambda: self.assign_w3d_animation(
                        item, browser
                    )
                )

        if browser is self and self.current_archive is not None:
            if not menu.isEmpty():
                menu.addSeparator()

            if value["type"] == "file":
                menu.addAction(
                    "Replace...",
                    lambda: self.replace_item(item)
                )

            if extension != ".w3d":
                menu.addAction(
                    "Rename",
                    lambda: self.rename_item(item)
                )

            menu.addAction(
                "Delete",
                lambda: self.confirm_context_delete(item)
            )

        if not menu.isEmpty():
            menu.exec(
                browser.file_browser.viewport().mapToGlobal(position)
            )

    def confirm_context_delete(self, item):
        if self.current_archive is None:
            return

        answer = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Delete '{item.text()}' from the archive?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.delete_item(item)


    def closeEvent(self, event):
        if not self.stop_text_editing():
            event.ignore()
            return
        if self.confirm_archive_close():
            self.settings.setValue("window_geometry", self.saveGeometry())
            self.settings.setValue("splitter_state", self.splitter.saveState())
            event.accept()
        else:
            event.ignore()

    def go_home(self):
        self.audio_player.stop()
        if not self.stop_text_editing():
            return
        if self.current_archive is not None:
            if not self.confirm_archive_close():
                return
        self.current_archive = None
        self.archive_directory = ""
        self.current_path = Path.home()
        self.load_directory()           

    def go_up(self):
        self.audio_player.stop()
        if not self.stop_text_editing():
            return
        if self.current_archive is not None:
            previous_directory = self.archive_directory
            while self.archive_directory:
                parent = self.archive_directory.rpartition("/")[0]
                self.archive_directory = parent
                self.skip_single_folders()
                if self.archive_directory == parent:
                    self.load_archive_directory()
                    return
                self.archive_directory = parent
            if not self.confirm_archive_close():
                self.archive_directory = previous_directory
                return
            self.current_archive = None
            self.archive_directory = ""
            self.load_directory()
            return
        if self.current_path != self.current_path.parent:
            self.current_path = self.current_path.parent
            self.load_directory()