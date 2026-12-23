import os
import sys

if sys.platform == "darwin":
    os.environ.setdefault("QT_MEDIA_BACKEND", "darwin")

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import QApplication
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
    window = MainWindow()
    app.window = window
    window.show()
    QTimer.singleShot(0, app.open_pending_files)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()