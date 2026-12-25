from PySide6.QtGui import (
    QSyntaxHighlighter,
    QTextCharFormat,
    QColor,
)


from ui.editor_preferences import DEFAULT_COLORS


class IniHighlighter(QSyntaxHighlighter):
    def __init__(self, document, colors=None):
        super().__init__(document)
        self.set_colors(colors or DEFAULT_COLORS)

    def set_colors(self, colors):
        for key, default in DEFAULT_COLORS.items():
            color = QColor(colors.get(key, default))

            if not color.isValid():
                color = QColor(default)

            setattr(
                self,
                key,
                self.make_format(color)
            )

        self.rehighlight()

    def make_format(self, color):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        return fmt

    def highlightBlock(self, text):
        self.setFormat(0, len(text), self.purple)
        comment_pos = text.find(";")
        code_end = (
            comment_pos if comment_pos >= 0 else len(text)
        )
        equals_pos = text.find("=", 0, code_end)
        if equals_pos >= 0:
            self.setFormat(equals_pos, 1, self.white)
            self.setFormat(
                equals_pos + 1,
                code_end - equals_pos - 1,
                self.blue
            )
        if comment_pos >= 0:
            self.setFormat(
                comment_pos,
                len(text) - comment_pos,
                self.grey
            )