import os
import sys

if sys.platform == "darwin":
    os.environ.setdefault("QT_MEDIA_BACKEND", "darwin")
elif sys.platform == "win32":
    os.environ.setdefault("QT_OPENGL", "software")

from PySide6.QtGui import QIcon, QColor, QPalette
from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import QApplication
def configure_windows_opengl():
    if sys.platform != "win32":
        return

    if os.environ.get("QT_OPENGL", "").lower() != "software":
        return

    import ctypes
    import logging
    import PySide6
    from pathlib import Path

    library = (
        Path(PySide6.__file__).resolve().parent
        / "opengl32sw.dll"
    )

    if not library.is_file():
        raise RuntimeError(
            f"Software OpenGL library not found: {library}"
        )

    if "OpenGL.platform" in sys.modules:
        raise RuntimeError(
            "PyOpenGL platform was initialized prematurely"
        )

    from OpenGL.plugins import PlatformPlugin

    PlatformPlugin(
        "bigstudio_software",
        "core.windows_opengl.SoftwarePlatform"
    )

    os.environ["BIGSTUDIO_OPENGL_LIBRARY"] = str(library)
    os.environ["PYOPENGL_PLATFORM"] = "bigstudio_software"

    logging.info("Selected software OpenGL library: %s", library)


if sys.platform == "win32":
    import logging
    from pathlib import Path

    log_directory = (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
        / "BigStudio"
    )
    log_directory.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=str(log_directory / "diagnostics.log"),
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    logging.info("BigStudio Windows diagnostic session")
    logging.info("QT_OPENGL: %s", os.environ.get("QT_OPENGL"))

    def log_uncaught_exception(exc_type, exc_value, traceback):
        logging.critical(
            "Unhandled exception",
            exc_info=(exc_type, exc_value, traceback)
        )
        sys.__excepthook__(exc_type, exc_value, traceback)

    sys.excepthook = log_uncaught_exception

configure_windows_opengl()

from ui.main_window import MainWindow

class BigStudioApplication(QApplication):
    def __init__(self, argv):
        self.window = None
        self.pending_files = []
        super().__init__(argv)

    def event(self, event):
        if event.type() == QEvent.Type.FileOpen:
            path = event.file()
            if path:
                self.pending_files.append(path)
                QTimer.singleShot(0, self.open_pending_files)
            return True
        return super().event(event)

    def open_pending_files(self):
        if self.window is None:
            return
        while self.pending_files:
            path = self.pending_files.pop(0)
            self.window.open_external_archive(path)


def main():
    app = BigStudioApplication(sys.argv)
    app.setApplicationName("BigStudio")

    if sys.platform == "win32":
        from ui import windows_controls_rc
        app.setStyle("Fusion")

        palette = QPalette()
        colors = {
            "Window": "#202020",
            "WindowText": "#E6E6E6",
            "Base": "#1E1E1E",
            "AlternateBase": "#252525",
            "Text": "#E6E6E6",
            "Button": "#2B2B2B",
            "ButtonText": "#E6E6E6",
            "BrightText": "#FFFFFF",
            "Highlight": "#594536",
            "HighlightedText": "#FFFFFF",
            "ToolTipBase": "#2B2B2B",
            "ToolTipText": "#E6E6E6",
            "PlaceholderText": "#999999",
            "Light": "#505050",
            "Midlight": "#404040",
            "Mid": "#383838",
            "Dark": "#151515",
            "Shadow": "#101010",
        }

        for role, color in colors.items():
            palette.setColor(
                getattr(QPalette.ColorRole, role),
                QColor(color)
            )

        for role in ("WindowText", "Text", "ButtonText"):
            palette.setColor(
                QPalette.ColorGroup.Disabled,
                getattr(QPalette.ColorRole, role),
                QColor("#777777")
            )

        app.setPalette(palette)

    window = MainWindow()

    if sys.platform == "win32":
        icon = QIcon(str(window.get_app_icon_path()))
        app.setWindowIcon(icon)
        window.setWindowIcon(icon)

    app.window = window
    window.show()
    QTimer.singleShot(0, app.open_pending_files)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()