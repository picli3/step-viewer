from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QSizePolicy, QStyle
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap

from models.step_file import StepFile


class FileListItem(QWidget):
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
        self.setFixedHeight(96)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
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
                padding: 5px 10px;
                font-size: 11px;
            }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton#btn_open { background-color: #2d7d46; }
            QPushButton#btn_open:hover { background-color: #3d9d56; }
            QPushButton#btn_delete { background-color: #7d2d2d; }
            QPushButton#btn_delete:hover { background-color: #9d3d3d; }
            QLabel { color: #ffffff; border: none; }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(12)

        self.thumbnail_label = QLabel()
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setFixedSize(80, 80)
        self.thumbnail_label.setStyleSheet("background-color: #1d1d1d; border-radius: 4px;")
        layout.addWidget(self.thumbnail_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        self.name_label = QLabel(self.step_file.name)
        self.name_label.setStyleSheet("font-size: 13px; font-weight: bold;")

        self.path_label = QLabel(str(self.step_file.path.parent))
        self.path_label.setStyleSheet("font-size: 10px; color: #999999;")

        self.meta_label = QLabel(self._meta_text())
        self.meta_label.setStyleSheet("font-size: 10px; color: #bbbbbb;")

        info_layout.addWidget(self.name_label)
        info_layout.addWidget(self.path_label)
        info_layout.addWidget(self.meta_label)
        info_layout.addStretch(1)
        layout.addLayout(info_layout, 1)

        self.btn_open = QPushButton()
        self.btn_open.setObjectName("btn_open")
        self.btn_open.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogOpenButton))
        self.btn_open.setToolTip("Open in FreeCAD")
        self.btn_open.setFixedSize(36, 28)
        self.btn_open.clicked.connect(lambda: self.open_requested.emit(self.step_file))

        self.btn_copy_path = QPushButton()
        self.btn_copy_path.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogContentsView))
        self.btn_copy_path.setToolTip("Copy full path")
        self.btn_copy_path.setFixedSize(36, 28)
        self.btn_copy_path.clicked.connect(lambda: self.copy_path_requested.emit(self.step_file))

        self.btn_rename = QPushButton()
        self.btn_rename.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))
        self.btn_rename.setToolTip("Rename")
        self.btn_rename.setFixedSize(36, 28)
        self.btn_rename.clicked.connect(lambda: self.rename_requested.emit(self.step_file))

        self.btn_delete = QPushButton()
        self.btn_delete.setObjectName("btn_delete")
        self.btn_delete.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        self.btn_delete.setToolTip("Move to trash")
        self.btn_delete.setFixedSize(36, 28)
        self.btn_delete.clicked.connect(lambda: self.delete_requested.emit(self.step_file))

        layout.addWidget(self.btn_open)
        layout.addWidget(self.btn_copy_path)
        layout.addWidget(self.btn_rename)
        layout.addWidget(self.btn_delete)

        self.update_thumbnail(self.thumbnail_path)

    def _meta_text(self) -> str:
        return f"{self.step_file.size_mb:.1f} MB | {self.step_file.mtime_datetime:%Y-%m-%d %H:%M}"

    def update_file(self, step_file: StepFile):
        self.step_file = step_file
        self.name_label.setText(step_file.name)
        self.path_label.setText(str(step_file.path.parent))
        self.meta_label.setText(self._meta_text())

    def update_thumbnail(self, thumbnail_path: str):
        self.thumbnail_path = thumbnail_path
        if thumbnail_path:
            pixmap = QPixmap(thumbnail_path)
            scaled = pixmap.scaled(76, 76, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.thumbnail_label.setPixmap(scaled)
        else:
            self.thumbnail_label.setText("No\npreview")
