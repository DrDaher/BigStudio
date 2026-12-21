from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtGui import QPainter, QPen, QColor

class TextEditor(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.indent_width = 2
        self.guide_color = QColor("#3B3B3B")
    
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self.viewport())
        painter.setPen(QPen(self.guide_color, 1))
        space_width = self.fontMetrics().horizontalAdvance(" ")
        block = self.firstVisibleBlock()
        offset = self.contentOffset()
        margin = self.document().documentMargin()
        while block.isValid():
            rect = self.blockBoundingGeometry(block).translated(offset)
            top = rect.top()
            bottom = top + self.blockBoundingRect(block).height()
            if top > self.viewport().height():
                break
            if block.isVisible() and bottom >= 0:
                text = block.text()
                expanded = text.expandtabs(self.indent_width)
                indent = len(expanded) - len(expanded.lstrip(" "))
                for level in range(indent // self.indent_width):
                    x = offset.x() + margin + level * self.indent_width * space_width
                    painter.drawLine(
                        int(x), int(top), int(x), int(bottom)
                    )
            block = block.next()
        painter.end()