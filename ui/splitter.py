
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import QSplitter, QSplitterHandle

from ui.theme import BACKGROUND, BORDER, ACCENT


class StudioSplitterHandle(QSplitterHandle):

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)

        self._hovered = False
        self._dragging = False

        self.setAttribute(
            Qt.WidgetAttribute.WA_Hover,
            True
        )

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.update()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._dragging = False
        self.update()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            self._dragging = False

            splitter = self.splitter()

            if splitter.count() == 3:
                splitter.setSizes([300, 600, 300])

            self.update()
            event.accept()
            return

        super().mouseDoubleClickEvent(event)

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.fillRect(
            self.rect(),
            QColor(BACKGROUND)
        )

        horizontal = (
            self.orientation()
            == Qt.Orientation.Horizontal
        )

        cx = self.width() / 2
        cy = self.height() / 2

        painter.setPen(QColor(BORDER))

        if horizontal:
            painter.drawLine(
                QPointF(cx, 0),
                QPointF(cx, self.height())
            )
        else:
            painter.drawLine(
                QPointF(0, cy),
                QPointF(self.width(), cy)
            )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setPen(Qt.PenStyle.NoPen)

        color = (
            ACCENT
            if self._hovered or self._dragging
            else "#666666"
        )

        painter.setBrush(QColor(color))

        for offset in (-8, 0, 8):

            x = cx if horizontal else cx + offset
            y = cy + offset if horizontal else cy

            diamond = QPolygonF([
                QPointF(x, y - 2.5),
                QPointF(x + 2.5, y),
                QPointF(x, y + 2.5),
                QPointF(x - 2.5, y)
            ])

            painter.drawPolygon(diamond)

        painter.end()


class StudioSplitter(QSplitter):

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)

        self.setHandleWidth(7)

    def createHandle(self):
        return StudioSplitterHandle(
            self.orientation(),
            self
        )
