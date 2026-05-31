from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStyle
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap

from models.step_file import StepFile


class FileCard(QWidget):
    open_requested = Signal(StepFile)
    copy_path_requested = Signal(StepFile)
    rename_requested = Signal(StepFile)
    delete_requested = Signal(StepFile)

    def __init__(self, step_file: StepFile, thumbnail_path: str = None, parent=None):
        super().__init__(parent)
        self.step_file = step_file
        self.thumbnail_path = thumbnail_path
        self._setup_ui()

    def _setup_ui(self):
        self.setFixedSize(180, 220)
        self.setStyleSheet("""
            QWidget {
                background-color: #2d2d2d;
                border-radius: 8px;
                border: 1px solid #3d3d3d;
            }
            QPushButton {
                background-color: #3d3d3d;
                border: none;
                border-radius: 4px;
                color: #ffffff;
                padding: 4px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #4d4d4d;
            }
            QPushButton#btn_open { background-color: #2d7d46; }
            QPushButton#btn_open:hover { background-color: #3d9d56; }
            QPushButton#btn_delete { background-color: #7d2d2d; }
            QPushButton#btn_delete:hover { background-color: #9d3d3d; }
            QLabel {
                color: #ffffff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        self.thumbnail_label = QLabel()
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setFixedSize(164, 140)
        self.thumbnail_label.setStyleSheet("background-color: #1d1d1d; border-radius: 4px;")

        if self.thumbnail_path:
            pixmap = QPixmap(self.thumbnail_path)
            scaled = pixmap.scaled(160, 136, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.thumbnail_label.setPixmap(scaled)
        else:
            self.thumbnail_label.setText("3D preview\n(Open to view)")

        layout.addWidget(self.thumbnail_label)

        self.name_label = QLabel(self.step_file.name)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setStyleSheet("font-size: 11px; font-weight: bold; padding: 2px;")
        layout.addWidget(self.name_label)

        info_text = f"{self.step_file.size_mb:.1f} MB"
        self.info_label = QLabel(info_text)
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setStyleSheet("font-size: 9px; color: #888;")
        layout.addWidget(self.info_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(4)

        self.btn_open = QPushButton()
        self.btn_open.setObjectName("btn_open")
        self.btn_open.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogOpenButton))
        self.btn_open.setToolTip("Open in FreeCAD")
        self.btn_open.setFixedSize(36, 24)
        self.btn_open.clicked.connect(lambda: self.open_requested.emit(self.step_file))

        self.btn_copy_path = QPushButton()
        self.btn_copy_path.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogContentsView))
        self.btn_copy_path.setToolTip("Copy full path")
        self.btn_copy_path.setFixedSize(36, 24)
        self.btn_copy_path.clicked.connect(lambda: self.copy_path_requested.emit(self.step_file))

        self.btn_rename = QPushButton()
        self.btn_rename.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))
        self.btn_rename.setToolTip("Rename")
        self.btn_rename.setFixedSize(36, 24)
        self.btn_rename.clicked.connect(lambda: self.rename_requested.emit(self.step_file))

        self.btn_delete = QPushButton()
        self.btn_delete.setObjectName("btn_delete")
        self.btn_delete.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        self.btn_delete.setToolTip("Move to trash")
        self.btn_delete.setFixedSize(36, 24)
        self.btn_delete.clicked.connect(lambda: self.delete_requested.emit(self.step_file))

        btn_layout.addWidget(self.btn_open)
        btn_layout.addWidget(self.btn_copy_path)
        btn_layout.addWidget(self.btn_rename)
        btn_layout.addWidget(self.btn_delete)

        layout.addLayout(btn_layout)

    def update_thumbnail(self, thumbnail_path: str):
        self.thumbnail_path = thumbnail_path
        if thumbnail_path:
            pixmap = QPixmap(thumbnail_path)
            scaled = pixmap.scaled(160, 136, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.thumbnail_label.setPixmap(scaled)
        else:
            self.thumbnail_label.setText("3D preview\n(Open to view)")

    def update_file(self, step_file: StepFile):
        self.step_file = step_file
        self.name_label.setText(step_file.name)
        self.info_label.setText(f"{step_file.size_mb:.1f} MB")
