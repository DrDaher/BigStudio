
from pathlib import Path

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

        heading = QLabel("GENERAL")
        heading.setStyleSheet(
            f"color: {ACCENT};"
            "font-size: 13px;"
            "font-weight: bold;"
        )

        layout.addWidget(heading)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(
            f"color: {BORDER};"
        )

        layout.addWidget(separator)

        title = QLabel("Startup Locations")
        title.setStyleSheet(
            "font-size: 15px;"
            "font-weight: bold;"
        )

        layout.addWidget(title)

        self.left_field = self.add_location_field(
            layout,
            "Left Panel",
            self.manager.preferred_location(window)
        )

        self.right_field = self.add_location_field(
            layout,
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

        layout.addWidget(note)
        layout.addSpacing(12)

        buttons = QHBoxLayout()

        defaults_button = QPushButton("Restore Defaults")
        defaults_button.clicked.connect(
            self.restore_defaults
        )

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)

        save_button = QPushButton("Save")
        save_button.setDefault(True)
        save_button.clicked.connect(self.save_settings)

        save_button.setStyleSheet(
            f"QPushButton {{"
            f"background-color: {ACCENT};"
            "color: #202020;"
            "font-weight: bold;"
            "border-radius: 4px;"
            "padding: 6px 20px;"
            "}"
        )

        buttons.addWidget(defaults_button)
        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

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

        self.main_window.statusBar().showMessage(
            "Startup locations saved.",
            5000
        )

        self.accept()
