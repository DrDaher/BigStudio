
from pathlib import Path

from PySide6.QtGui import QColor, QFont

from PySide6.QtWidgets import (
    QWidget,
    QTabWidget,
    QFontComboBox,
    QSpinBox,
    QColorDialog,
    QFormLayout
)

from viewers.text_editor import TextEditor
from viewers.ini_highlighter import IniHighlighter

from ui.editor_preferences import (
    DEFAULT_FONT,
    DEFAULT_SIZE,
    DEFAULT_COLORS,
    COLOR_LABELS,
    load_editor_preferences,
    apply_editor_font
)

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QFrame,
    QMessageBox
)

from ui.theme import ACCENT, SECONDARY_TEXT, BORDER


class SettingsDialog(QDialog):

    def __init__(self, window):
        super().__init__(window)

        self.main_window = window
        self.manager = window.favorites_manager

        self.setWindowTitle("Settings")
        self.setModal(True)
        self.setMinimumWidth(620)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("preferencesTabs")
        self.tabs.setDocumentMode(False)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setDrawBase(False)
        layout.addWidget(self.tabs)

        general_tab = QWidget()
        general_layout = QVBoxLayout(general_tab)
        general_layout.setContentsMargins(12, 12, 12, 12)
        general_layout.setSpacing(10)

        self.tabs.addTab(general_tab, "General")

        heading = QLabel("GENERAL")
        heading.setStyleSheet(
            f"color: {ACCENT};"
            "font-size: 13px;"
            "font-weight: bold;"
        )

        general_layout.addWidget(heading)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(
            f"color: {BORDER};"
        )

        general_layout.addWidget(separator)

        title = QLabel("Startup Locations")
        title.setStyleSheet(
            "font-size: 15px;"
            "font-weight: bold;"
        )

        general_layout.addWidget(title)

        self.left_field = self.add_location_field(
            general_layout,
            "Left Panel",
            self.manager.preferred_location(window)
        )

        self.right_field = self.add_location_field(
            general_layout,
            "Right Panel",
            self.manager.preferred_location(
                window.secondary_browser
            )
        )

        note = QLabel(
            "Changes apply the next time BigStudio opens. "
            "You can also return to a preferred location "
            "through the breadcrumb context menu."
        )

        note.setWordWrap(True)
        note.setStyleSheet(
            f"color: {SECONDARY_TEXT};"
            "font-size: 12px;"
        )

        general_layout.addWidget(note)
        general_layout.addStretch(1)

        self.create_editor_tab()

        layout.addSpacing(6)

        buttons = QHBoxLayout()

        defaults_button = QPushButton("Restore Startup Defaults")
        defaults_button.clicked.connect(
            self.restore_defaults
        )

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)

        save_button = QPushButton("Save")
        save_button.setDefault(True)
        save_button.clicked.connect(self.save_settings)

        save_button.setObjectName("primaryDialogButton")

        self.tabs.currentChanged.connect(
            lambda index: defaults_button.setVisible(index == 0)
        )

        buttons.addWidget(defaults_button)
        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)


    def create_editor_tab(self):

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        family, size, colors = load_editor_preferences(
            self.main_window.settings
        )

        self.editor_colors = dict(colors)
        self.color_buttons = {}

        heading = QLabel("EDITOR APPEARANCE")
        heading.setStyleSheet(
            f"color: {ACCENT}; font-weight: bold;"
        )
        layout.addWidget(heading)

        form = QFormLayout()
        form.setSpacing(8)

        self.editor_font = QFontComboBox()
        self.editor_font.setFontFilters(
            QFontComboBox.FontFilter.MonospacedFonts
        )
        self.editor_font.setCurrentFont(QFont(family))

        self.editor_size = QSpinBox()
        self.editor_size.setRange(8, 32)
        self.editor_size.setSuffix(" pt")
        self.editor_size.setValue(size)

        form.addRow("Font family", self.editor_font)
        form.addRow("Font size", self.editor_size)

        for key, label in COLOR_LABELS.items():
            button = QPushButton()
            button.setMinimumWidth(120)

            button.clicked.connect(
                lambda checked=False, name=key:
                    self.choose_editor_color(name)
            )

            self.color_buttons[key] = button
            form.addRow(label, button)
            self.update_color_button(key)

        layout.addLayout(form)

        layout.addWidget(QLabel("Live Preview"))

        self.editor_sample = TextEditor()
        self.editor_sample.setReadOnly(True)
        self.editor_sample.setMinimumHeight(180)

        self.editor_sample.setPlainText(
            chr(10).join([
                "; Vehicle configuration",
                "Object ExampleVehicle",
                "  DisplayName = Example",
                "  MaxHealth = 500",
                "  Speed = 45 ; Movement speed",
                "End"
            ])
        )

        self.sample_highlighter = IniHighlighter(
            self.editor_sample.document(),
            self.editor_colors
        )

        layout.addWidget(self.editor_sample, 1)

        defaults = QPushButton("Restore Editor Defaults")
        defaults.clicked.connect(self.restore_editor_defaults)

        row = QHBoxLayout()
        row.addWidget(defaults)
        row.addStretch(1)

        layout.addLayout(row)

        self.editor_font.currentFontChanged.connect(
            self.update_editor_sample
        )
        self.editor_size.valueChanged.connect(
            self.update_editor_sample
        )

        self.tabs.addTab(tab, "Editor")
        self.update_editor_sample()

    def update_color_button(self, key):

        color = QColor(self.editor_colors[key])

        luminance = (
            0.2126 * color.red()
            + 0.7152 * color.green()
            + 0.0722 * color.blue()
        )

        foreground = (
            "#202020" if luminance > 140 else "#FFFFFF"
        )

        button = self.color_buttons[key]
        button.setText(color.name().upper())

        button.setStyleSheet(
            f"QPushButton {{"
            f"background-color: {color.name()};"
            f"color: {foreground};"
            "border: 1px solid #555555;"
            "border-radius: 4px;"
            "padding: 5px 12px;"
            "font-weight: bold;"
            "}"
        )

    def choose_editor_color(self, key):

        color = QColorDialog.getColor(
            QColor(self.editor_colors[key]),
            self,
            COLOR_LABELS[key]
        )

        if color.isValid():
            self.editor_colors[key] = color.name().upper()
            self.update_color_button(key)
            self.update_editor_sample()

    def update_editor_sample(self, *args):

        apply_editor_font(
            self.editor_sample,
            self.editor_font.currentFont().family(),
            self.editor_size.value()
        )

        self.sample_highlighter.set_colors(
            self.editor_colors
        )

    def restore_editor_defaults(self):

        self.editor_colors = dict(DEFAULT_COLORS)

        self.editor_font.setCurrentFont(
            QFont(DEFAULT_FONT)
        )

        self.editor_size.setValue(DEFAULT_SIZE)

        for key in self.editor_colors:
            self.update_color_button(key)

        self.update_editor_sample()

    def save_editor_preferences(self):

        settings = self.main_window.settings

        settings.setValue(
            "editor/font_family",
            self.editor_font.currentFont().family()
        )

        settings.setValue(
            "editor/font_size",
            self.editor_size.value()
        )

        for key, color in self.editor_colors.items():
            settings.setValue(
                f"editor/colors/{key}",
                color
            )

        settings.sync()
        self.main_window.apply_editor_preferences()

    def add_location_field(self, layout, title, path):

        label = QLabel(title)
        layout.addWidget(label)

        row = QHBoxLayout()

        field = QLineEdit(str(path))
        field.setClearButtonEnabled(True)
        field.setMinimumHeight(28)

        browse_button = QPushButton("Browse…")

        browse_button.clicked.connect(
            lambda checked=False:
                self.browse_location(field)
        )

        row.addWidget(field, 1)
        row.addWidget(browse_button)

        layout.addLayout(row)

        return field

    def browse_location(self, field):

        current = Path(
            field.text().strip()
        ).expanduser()

        if not current.is_dir():
            current = self.manager.default_location()

        if not current.is_dir():
            current = Path.home()

        selected = QFileDialog.getExistingDirectory(
            self,
            "Select Startup Location",
            str(current)
        )

        if selected:
            field.setText(selected)

    def restore_defaults(self):

        default = str(
            self.manager.default_location()
        )

        self.left_field.setText(default)
        self.right_field.setText(default)

    def save_settings(self):

        locations = []

        for name, browser, field in (
            (
                "Left",
                self.main_window,
                self.left_field
            ),
            (
                "Right",
                self.main_window.secondary_browser,
                self.right_field
            )
        ):

            try:
                value = field.text().strip()

                if not value:
                    raise ValueError("Empty directory")

                path = Path(value).expanduser()

                if not path.is_absolute():
                    raise ValueError("Absolute path required")

                path = path.resolve()

                if not path.is_dir():
                    raise ValueError("Directory unavailable")

                next(path.iterdir(), None)

            except (OSError, RuntimeError, ValueError):

                QMessageBox.warning(
                    self,
                    "Invalid Startup Location",
                    f"{name} panel: select an existing, "
                    "accessible directory."
                )

                field.setFocus()
                return

            locations.append((browser, path))

        for browser, path in locations:

            self.manager.settings.setValue(
                self.manager.settings_key(browser),
                str(path)
            )

        self.manager.settings.sync()
        self.manager.changed.emit()

        self.save_editor_preferences()

        self.main_window.statusBar().showMessage(
            "Settings saved.",
            5000
        )

        self.accept()
