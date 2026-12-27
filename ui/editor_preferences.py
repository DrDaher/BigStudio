import sys
from PySide6.QtGui import QColor, QFont


DEFAULT_FONT = "Consolas" if sys.platform == "win32" else "Menlo"
DEFAULT_SIZE = 12

DEFAULT_COLORS = {
    "purple": "#AD8BC9",
    "blue": "#809EE0",
    "white": "#DDDDDD",
    "grey": "#767676",
}

COLOR_LABELS = {
    "purple": "Keys and declarations",
    "blue": "Values",
    "white": "Assignment operator",
    "grey": "Comments",
}


def load_editor_preferences(settings):
    family = settings.value(
        "editor/font_family", DEFAULT_FONT, type=str
    )

    try:
        size = int(settings.value(
            "editor/font_size", DEFAULT_SIZE
        ))
    except (ValueError, TypeError):
        size = DEFAULT_SIZE

    size = max(8, min(32, size))

    colors = {}

    for key, default in DEFAULT_COLORS.items():
        value = settings.value(
            f"editor/colors/{key}", default, type=str
        )

        color = QColor(value)

        colors[key] = (
            color.name().upper()
            if color.isValid()
            else default
        )

    return family, size, colors


def apply_editor_font(editor, family, size):
    font = QFont(editor.font())
    font.setFamily(family)
    font.setPointSize(size)
    editor.setFont(font)
