from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem, QSplitter
class W3DInfo(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        textures_panel = QWidget()
        textures_layout = QVBoxLayout(textures_panel)
        textures_layout.setContentsMargins(0, 0, 0, 0)
        self.textures_label = QLabel("Textures (0)")
        self.texture_list = QListWidget()
        textures_layout.addWidget(self.textures_label)
        textures_layout.addWidget(self.texture_list)
        objects_panel = QWidget()
        objects_layout = QVBoxLayout(objects_panel)
        objects_layout.setContentsMargins(0, 0, 0, 0)
        self.objects_label = QLabel("Objects (0)")
        self.object_list = QListWidget()
        objects_layout.addWidget(self.objects_label)
        objects_layout.addWidget(self.object_list)
        splitter.addWidget(textures_panel)
        splitter.addWidget(objects_panel)
        splitter.setSizes([300, 300])
        splitter.setChildrenCollapsible(False)
        layout.addWidget(splitter)
        self.skeleton_label = QLabel()
        self.skeleton_label.hide()
        layout.addWidget(self.skeleton_label)
        self.setFixedHeight(175)
    def set_model(self, model):
        self.model = model
        if model.skeleton_name:
            if model.skeleton is not None:
                status = f"Loaded — {len(model.skeleton)} bones"
            else:
                status = "External skeleton not loaded"
            self.skeleton_label.setText(
                f"Skeleton: {model.skeleton_name} — {status}"
            )
            self.skeleton_label.show()
        else:
            self.skeleton_label.hide()
        self.texture_names = sorted({
            mesh.texture_name.casefold()
            for mesh in model.meshes
            if mesh.texture_name
        })
        self.textures_label.setText(f"Textures ({len(self.texture_names)})")
        self.objects_label.setText(f"Objects ({len(model.meshes)})")
        self.texture_list.clear()
        self.texture_list.addItems(self.texture_names)
        self.object_list.blockSignals(True)
        self.object_list.clear()
        for index, mesh in enumerate(model.meshes):
            item = QListWidgetItem(mesh.name)
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self.object_list.addItem(item)
        self.object_list.blockSignals(False)