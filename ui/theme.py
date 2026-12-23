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
    spacing: 4px;
    padding: 3px;
}}
QToolBar QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 4px;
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
QLabel#breadcrumb {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 5px 8px;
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
