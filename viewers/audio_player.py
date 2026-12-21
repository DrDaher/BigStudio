from PySide6.QtCore import QObject, QBuffer, QByteArray, QIODevice, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class AudioPlayer(QObject):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.output = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.output)
        self.output.setVolume(1.0)

        self.buffer = QBuffer(self)

    def play(self, data, filename):
        self.stop()
        self.player.setSource(QUrl())
        self.buffer.close()
        self.buffer.setData(QByteArray(data))
        self.buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        self.player.setSourceDevice(self.buffer, QUrl.fromLocalFile(filename))
        self.player.play()

    def stop(self):
        self.player.stop()