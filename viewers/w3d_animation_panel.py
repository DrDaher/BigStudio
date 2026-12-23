import sys
from PySide6.QtCore import QSize, QByteArray
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QToolButton,
    QStyle
)


class AnimationList(QListWidget):
    keyboardActivated = Signal(int)

    def keyPressEvent(self, event):
        key = event.key()

        super().keyPressEvent(event)

        if key in (
            Qt.Key.Key_Up,
            Qt.Key.Key_Down
        ):
            row = self.currentRow()

            if row >= 0:
                self.keyboardActivated.emit(row)


class W3DAnimationPanel(QWidget):
    animationActivated = Signal(int)
    previousFrameRequested = Signal()
    playRequested = Signal()
    pauseRequested = Signal()
    stopRequested = Signal()
    nextFrameRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)

        self.label = QLabel("Animations")
        self.animation_list = AnimationList()

        layout.addWidget(self.label)
        layout.addWidget(self.animation_list, 1)

        controls = QHBoxLayout()
        controls.setSpacing(6)
        controls.addStretch()

        self.previous_button = self.create_button(
            QStyle.StandardPixmap.SP_MediaSkipBackward,
            "Previous Frame",
            self.previousFrameRequested
        )

        self.play_button = self.create_button(
            QStyle.StandardPixmap.SP_MediaPlay,
            "Play",
            self.playRequested
        )

        self.pause_button = self.create_button(
            QStyle.StandardPixmap.SP_MediaPause,
            "Pause",
            self.pauseRequested
        )

        self.stop_button = self.create_button(
            QStyle.StandardPixmap.SP_MediaStop,
            "Stop",
            self.stopRequested
        )

        self.next_button = self.create_button(
            QStyle.StandardPixmap.SP_MediaSkipForward,
            "Next Frame",
            self.nextFrameRequested
        )

        self.buttons = [
            self.previous_button,
            self.play_button,
            self.pause_button,
            self.stop_button,
            self.next_button
        ]

        for button in self.buttons:
            controls.addWidget(button)

        controls.addStretch()
        layout.addLayout(controls)

        self.animation_list.itemDoubleClicked.connect(
            self.activate_item
        )

        self.animation_list.keyboardActivated.connect(
            self.animationActivated.emit
        )

        self.setFixedHeight(125)
        self.update_controls()

    def create_button(self, icon, tooltip, signal):
        button = QToolButton()
        if sys.platform == "win32":
            shapes = {
                QStyle.StandardPixmap.SP_MediaSkipBackward:
                    '<path d="M5 4h2v16H5z M19 4L8 12l11 8z"/>',
                QStyle.StandardPixmap.SP_MediaPlay:
                    '<path d="M6 3l15 9L6 21z"/>',
                QStyle.StandardPixmap.SP_MediaPause:
                    '<path d="M5 4h5v16H5z M14 4h5v16h-5z"/>',
                QStyle.StandardPixmap.SP_MediaStop:
                    '<rect x="5" y="5" width="14" height="14"/>',
                QStyle.StandardPixmap.SP_MediaSkipForward:
                    '<path d="M17 4h2v16h-2z M5 4l11 8-11 8z"/>',
            }

            custom_icon = QIcon()

            for mode, color in (
                (QIcon.Mode.Normal, "#E6E6E6"),
                (QIcon.Mode.Disabled, "#777777"),
            ):
                svg = (
                    '<svg xmlns="http://www.w3.org/2000/svg" '
                    'viewBox="0 0 24 24">'
                    f'<g fill="{color}">{shapes[icon]}</g></svg>'
                )

                renderer = QSvgRenderer(
                    QByteArray(svg.encode("utf-8"))
                )

                pixmap = QPixmap(40, 40)
                pixmap.fill(Qt.GlobalColor.transparent)

                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()

                pixmap.setDevicePixelRatio(2.0)
                custom_icon.addPixmap(pixmap, mode)

            button.setIcon(custom_icon)
            button.setIconSize(QSize(20, 20))
            button.setFixedSize(30, 28)
        else:
            button.setIcon(self.style().standardIcon(icon))
        button.setToolTip(tooltip)
        button.clicked.connect(lambda checked=False: signal.emit())
        return button

    def activate_item(self, item):
        row = self.animation_list.row(item)

        if row >= 0:
            self.animationActivated.emit(row)

    def append_animation(self, name):
        self.animation_list.addItem(name)

        if self.animation_list.currentRow() < 0:
            self.animation_list.setCurrentRow(0)

        self.update_controls()

    def current_index(self):
        return self.animation_list.currentRow()

    def clear(self):
        self.animation_list.clear()
        self.update_controls()

    def update_controls(self):
        enabled = self.animation_list.count() > 0

        for button in self.buttons:
            button.setEnabled(enabled)
