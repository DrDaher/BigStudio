from pathlib import Path
from tempfile import TemporaryDirectory


_arrow_directory = TemporaryDirectory(
    prefix="BigStudio-Icons-"
)


def _create_arrow(name, points, color="#BFBFBF"):
    path = Path(_arrow_directory.name) / f"{name}.svg"

    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="12" height="12" viewBox="0 0 12 12">'
        f'<polyline points="{points}" '
        f'fill="none" stroke="{color}" '
        'stroke-width="1.5" '
        'stroke-linecap="round" '
        'stroke-linejoin="round"/>'
        '</svg>',
        encoding="utf-8"
    )

    return path.as_posix()


ARROW_DOWN = _create_arrow(
    "arrow-down", "3,4.5 6,7.5 9,4.5"
)

ARROW_UP = _create_arrow(
    "arrow-up", "3,7.5 6,4.5 9,7.5"
)


ARROW_DOWN_ACTIVE = _create_arrow(
    "arrow-down-active",
    "3,4.5 6,7.5 9,4.5",
    "#E88A35"
)

ARROW_UP_ACTIVE = _create_arrow(
    "arrow-up-active",
    "3,7.5 6,4.5 9,7.5",
    "#E88A35"
)


BACKGROUND = "#202020"
BROWSER = "#252525"
EDITOR = "#1E1E1E"
CURRENT_LINE = "#2C2C2C"
TOOLBAR = "#2B2B2B"
ACCENT = "#E88A35"
SELECTION = "#40352B"
TEXT = "#E6E6E6"
SECONDARY_TEXT = "#999999"
BORDER = "#383838"

STYLESHEET = f"""
QMainWindow {{
    background-color: {BACKGROUND};
    color: {TEXT};
}}

QDialog {{
    background-color: {BACKGROUND};
    color: {TEXT};
}}
QDialog QLabel {{
    color: {TEXT};
}}
QDialog QLineEdit,
QDialog QComboBox {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 5px 8px;
    min-height: 18px;
    selection-background-color: #594536;
    selection-color: #FFFFFF;
}}
QDialog QLineEdit:focus,
QDialog QComboBox:focus {{
    border-color: {ACCENT};
}}
QDialog QLineEdit:hover,
QDialog QComboBox:hover {{
    border-color: #555555;
}}
QDialog QComboBox QAbstractItemView {{
    background-color: {BROWSER};
    color: {TEXT};
    selection-background-color: {SELECTION};
    selection-color: {TEXT};
    border: 1px solid {BORDER};
}}
QDialog QPushButton {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 5px 14px;
    min-height: 18px;
}}
QDialog QPushButton:default {{
    border-color: {ACCENT};
}}
QDialog QPushButton:hover {{
    background-color: {SELECTION};
    border-color: {ACCENT};
}}
QDialog QPushButton:pressed {{
    background-color: {BORDER};
}}
QDialog QPushButton:disabled {{
    background-color: {BROWSER};
    color: #666666;
    border-color: {BORDER};
}}
QDialog QPushButton#primaryDialogButton {{
    background-color: {ACCENT};
    color: {BACKGROUND};
    border-color: {ACCENT};
    font-weight: bold;
    padding: 5px 20px;
}}
QDialog QPushButton#primaryDialogButton:hover {{
    background-color: #F0A15B;
}}
QDialog QPushButton#primaryDialogButton:pressed {{
    background-color: #C9772D;
}}
QDialog QPushButton#primaryDialogButton:disabled {{
    background-color: {BROWSER};
    color: #666666;
    border-color: {BORDER};
}}
QDialog QCheckBox {{
    color: {TEXT};
    spacing: 5px;
}}


QTabWidget#preferencesTabs::pane {{
    background-color: {BACKGROUND};
    border: 1px solid {BORDER};
    border-radius: 4px;
    top: -1px;
}}
QTabWidget#preferencesTabs QTabBar::tab {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    padding: 7px 20px;
    margin-right: 3px;
    min-width: 80px;
}}
QTabWidget#preferencesTabs QTabBar::tab:!selected:hover {{
    background-color: {SELECTION};
    border-color: {ACCENT};
}}
QTabWidget#preferencesTabs QTabBar::tab:selected {{
    background-color: {ACCENT};
    color: {BACKGROUND};
    border-color: {ACCENT};
    font-weight: bold;
}}
QTabWidget#preferencesTabs QFontComboBox,
QTabWidget#preferencesTabs QSpinBox {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 4px 8px;
    padding-right: 24px;
    min-height: 20px;
}}
QTabWidget#preferencesTabs QFontComboBox:hover,
QTabWidget#preferencesTabs QSpinBox:hover {{
    border-color: #555555;
}}
QTabWidget#preferencesTabs QFontComboBox:focus,
QTabWidget#preferencesTabs QSpinBox:focus {{
    border-color: {ACCENT};
}}
QTabWidget#preferencesTabs QFontComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: center right;
    width: 26px;
    border: none;
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
    background-color: transparent;
}}
QTabWidget#preferencesTabs QFontComboBox::down-arrow {{
    image: url("{ARROW_DOWN}");
    width: 12px;
    height: 12px;
}}
QTabWidget#preferencesTabs QFontComboBox::drop-down:hover,
QTabWidget#preferencesTabs QFontComboBox::drop-down:pressed {{
    background-color: transparent;
}}
QTabWidget#preferencesTabs QFontComboBox QAbstractItemView {{
    background-color: {BROWSER};
    color: {TEXT};
    border: 1px solid {BORDER};
    selection-background-color: {SELECTION};
    selection-color: {TEXT};
    outline: none;
    padding: 3px;
}}
QTabWidget#preferencesTabs QSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid {BORDER};
    border-top-right-radius: 4px;
    background-color: {TOOLBAR};
}}
QTabWidget#preferencesTabs QSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    border-left: 1px solid {BORDER};
    border-bottom-right-radius: 4px;
    background-color: {TOOLBAR};
}}
QTabWidget#preferencesTabs QSpinBox::up-button:hover,
QTabWidget#preferencesTabs QSpinBox::down-button:hover,
QTabWidget#preferencesTabs QSpinBox::up-button:pressed,
QTabWidget#preferencesTabs QSpinBox::down-button:pressed {{
    background-color: {TOOLBAR};
}}


QTabWidget#preferencesTabs QSpinBox::up-arrow {{
    image: url("{ARROW_UP}");
    width: 10px;
    height: 10px;
}}
QTabWidget#preferencesTabs QSpinBox::down-arrow {{
    image: url("{ARROW_DOWN}");
    width: 10px;
    height: 10px;
}}


QTabWidget#preferencesTabs QFontComboBox::down-arrow:pressed,
QTabWidget#preferencesTabs QFontComboBox::down-arrow:on {{
    image: url("{ARROW_DOWN_ACTIVE}");
}}
QTabWidget#preferencesTabs QSpinBox::up-arrow:pressed {{
    image: url("{ARROW_UP_ACTIVE}");
}}
QTabWidget#preferencesTabs QSpinBox::down-arrow:pressed {{
    image: url("{ARROW_DOWN_ACTIVE}");
}}

QListWidget {{
    background-color: {BROWSER};
    color: {TEXT};
    border: none;
    outline: none;
}}
QListWidget::item {{
    padding: 1px 4px;
    border-left: 3px solid transparent;
}}
QListWidget::item:selected {{
    background-color: {SELECTION};
    color: {TEXT};
    border-left: 3px solid {ACCENT};
}}
QPlainTextEdit {{
    background-color: {EDITOR};
    color: {TEXT};
    border: none;
    selection-background-color: #594536;
    selection-color: #FFFFFF;
}}
QToolBar {{
    background-color: {TOOLBAR};
    border: none;
    border-bottom: 1px solid {BORDER};
    spacing: 3px;
    padding: 2px;
}}
QToolBar QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 3px;
}}
QToolBar::separator {{
    background-color: {BORDER};
    width: 1px;
    margin: 4px 5px;
}}
QToolBar QToolButton:hover {{
    background-color: {SELECTION};
    border: 1px solid {ACCENT};
}}
QToolBar QToolButton:pressed {{
    background-color: {BORDER};
}}
QStatusBar {{
    background-color: {BACKGROUND};
    color: {SECONDARY_TEXT};
}}
QSplitter::handle {{
    background-color: {BORDER};
}}
QLineEdit#fileFilter {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 12px;
    selection-background-color: #594536;
    selection-color: #FFFFFF;
}}
QLineEdit#fileFilter:hover {{
    border-color: #555555;
}}
QLineEdit#fileFilter:focus {{
    border-color: {ACCENT};
}}

QScrollArea#imagePreview {{
    background-color: {BACKGROUND};
    border: none;
}}
QWidget#imagePreviewViewport {{
    background-color: {BACKGROUND};
}}
QWidget#editorSearchBar,
QWidget#editorReplaceBar {{
    background-color: {BROWSER};
}}
QWidget#editorSearchBar QLineEdit,
QWidget#editorReplaceBar QLineEdit {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 3px 6px;
    min-height: 18px;
    font-size: 12px;
    selection-background-color: #594536;
}}
QWidget#editorSearchBar QLineEdit:focus,
QWidget#editorReplaceBar QLineEdit:focus {{
    border-color: {ACCENT};
}}
QWidget#editorSearchBar QPushButton,
QWidget#editorReplaceBar QPushButton {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 3px;
    font-size: 12px;
}}
QWidget#editorSearchBar QPushButton:hover,
QWidget#editorReplaceBar QPushButton:hover {{
    background-color: {SELECTION};
    border-color: {ACCENT};
}}
QWidget#editorSearchBar QPushButton:pressed,
QWidget#editorReplaceBar QPushButton:pressed {{
    background-color: {BORDER};
}}
QWidget#editorSearchBar QCheckBox {{
    color: {TEXT};
    font-size: 11px;
    spacing: 3px;
}}
QLabel#searchMatchCount {{
    color: {SECONDARY_TEXT};
    font-size: 11px;
    padding: 0px 3px;
}}

QLabel#breadcrumb {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 3px 7px;
    font-size: 12px;
}}
"""

WINDOWS_STYLESHEET = """
QCheckBox {
    color: #E6E6E6;
    spacing: 5px;
}
QCheckBox::indicator,
QListWidget::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #999999;
    border-radius: 3px;
    background-color: #252525;
}
QCheckBox::indicator:checked,
QListWidget::indicator:checked {
    background-color: #E88A35;
    border: 1px solid #E88A35;
    image: url(:/bigstudio/check.svg);
}
QCheckBox::indicator:unchecked:hover,
QListWidget::indicator:unchecked:hover {
    border: 1px solid #E88A35;
}
"""
