from io import BytesIO

from PIL import Image
from PIL.ImageQt import ImageQt
from PySide6.QtGui import QPixmap


def load_image(data):
    with Image.open(BytesIO(data)) as image:
        image = image.convert("RGBA")
        return QPixmap.fromImage(ImageQt(image))