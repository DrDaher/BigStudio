from PySide6.QtGui import (
    QSyntaxHighlighter,
    QTextCharFormat,
    QColor,
)


class IniHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.purple = self.make_format("#AD8BC9")
        self.blue = self.make_format("#809EE0")
        self.white = self.make_format("#DDDDDD")
        self.grey = self.make_format("#767676")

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