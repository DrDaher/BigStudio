import os
import sys

if sys.platform == "darwin":
    os.environ.setdefault("QT_MEDIA_BACKEND", "darwin")

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("BigStudio")
    window = MainWindow()

    if sys.platform == "win32":
        icon = QIcon(str(window.get_app_icon_path()))
        app.setWindowIcon(icon)
        window.setWindowIcon(icon)

    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()