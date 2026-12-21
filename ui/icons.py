from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from ui.theme import TEXT
from pathlib import Path
from functools import lru_cache

def svg_icon(content, color=TEXT):
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="24" height="24" viewBox="0 0 24 24"
         fill="none" stroke="{color}"
         stroke-width="1.6"
         stroke-linecap="round"
         stroke-linejoin="round">
        {content}
    </svg>
    """
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return QIcon(pixmap)

ICON_PATHS = {
    "up": '<path d="M12 20V4 M5 11L12 4L19 11"/>',
    "home": '<path d="M3 10L12 3L21 10 M5 9V21H19V9 M9 21V14H15V21"/>',
    "open": '<path d="M3 19V5H10L13 8H21V11 M3 19L7 11H23L19 19Z"/>',
    "new": '<path d="M5 3H14L19 8V21H5Z M14 3V8H19 M8 14H16 M12 10V18"/>',
    "save": '<path d="M4 3H17L21 7V21H3V3Z M7 3V10H16V3 M7 21V14H17V21"/>',
    "extract": '<path d="M3 12V21H21V12 M12 16V3 M7 8L12 3L17 8"/>',
    "add_file": '<path d="M4 3H13L18 8V11 M13 3V8H18 M4 3V21H11 M17 13V21 M13 17H21"/>',
    "add_folder": '<path d="M3 19V5H10L13 8H21V11 M3 19H11 M17 13V21 M13 17H21"/>',
}
def toolbar_icon(name):
    return svg_icon(ICON_PATHS[name])

FILE_ICONS = {
    "folder": ('<path d="M3 5H10L13 8H21V20H3Z"/>', "#E88A35"),
    "big": ('<path d="M3 7L12 3L21 7V17L12 21L3 17Z M3 7L12 11L21 7 M12 11V21"/>', "#E88A35"),
    "text": ('<path d="M5 3H14L19 8V21H5Z M14 3V8H19 M8 12H16 M8 15H16 M8 18H13"/>', "#A58ACB"),
    "image": ('<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8" cy="8" r="2"/><path d="M3 18L9 12L13 16L17 11L21 16"/>', "#6A9FD8"),
    "audio": ('<path d="M9 18V5L20 3V16 M9 9L20 7"/><ellipse cx="6" cy="18" rx="3" ry="2.5"/><ellipse cx="17" cy="16" rx="3" ry="2.5"/>', "#8FB89A"),
    "w3d": ('<path d="M12 3L21 8V17L12 22L3 17V8Z M3 8L12 13L21 8 M12 13V22 M12 3V13"/>', "#D4B478"),
    "generic": ('<path d="M5 3H14L19 8V21H5Z M14 3V8H19"/>', "#999999"),
}

@lru_cache(maxsize=None)
def get_file_icon(category):
    content, color = FILE_ICONS[category]
    return svg_icon(content, color)
def file_icon(name, is_directory=False):
    if is_directory:
        return get_file_icon("folder")
    extension = Path(name).suffix.lower()
    if extension == ".big":
        category = "big"
    elif extension in {".ini", ".txt", ".str", ".xml", ".cfg"}:
        category = "text"
    elif extension in {".dds", ".tga", ".png", ".jpg", ".jpeg", ".bmp"}:
        category = "image"
    elif extension in {".wav", ".mp3"}:
        category = "audio"
    elif extension == ".w3d":
        category = "w3d"
    else:
        category = "generic"
    return get_file_icon(category)