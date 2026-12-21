import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from core.w3d_parser import parse_w3d
from viewers.w3d_viewer import W3DViewer
folder = Path.home() / "Desktop"
def load_texture(name):
    stem = Path(name).stem.casefold()
    for path in folder.iterdir():
        if path.is_file() and path.stem.casefold() == stem:
            if path.suffix.lower() in {".tga", ".dds", ".png"}:
                return path.read_bytes()
    print(f"Missing texture: {name}")
    return None
app = QApplication(sys.argv)
model = parse_w3d((folder / "UVMig29.w3d").read_bytes())
viewer = W3DViewer()
viewer.setWindowTitle("W3D Textured Rendering Test")
viewer.resize(900, 700)
viewer.set_model(model, load_texture)
viewer.show()
sys.exit(app.exec())