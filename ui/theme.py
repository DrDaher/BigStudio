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
QLabel#breadcrumb {{
    background-color: {TOOLBAR};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 3px 7px;
    font-size: 12px;
}}
"""