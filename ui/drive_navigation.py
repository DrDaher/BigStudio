from pathlib import Path
from PySide6.QtCore import QDir
from PySide6.QtWidgets import QPushButton, QMenu, QMessageBox


def create_drive_button(parent, navigate):
    button = QPushButton("Drives", parent)
    menu = QMenu(button)

    def select_drive(path):
        try:
            if not path.is_dir():
                raise OSError("Drive is not accessible.")
        except OSError as error:
            QMessageBox.warning(
                parent, "Drive Navigation", str(error)
            )
            return

        navigate(path)

    def refresh_drives():
        menu.clear()

        for drive in QDir.drives():
            path = Path(drive.absoluteFilePath())
            menu.addAction(
                str(path),
                lambda checked=False, target=path:
                    select_drive(target)
            )

        if menu.isEmpty():
            action = menu.addAction("No drives available")
            action.setEnabled(False)

    menu.aboutToShow.connect(refresh_drives)
    button.setMenu(menu)
    return button
