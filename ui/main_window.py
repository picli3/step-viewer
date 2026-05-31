import os
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QMenuBar, QMenu, QToolBar, QLabel, QComboBox,
    QProgressBar, QDialog, QLineEdit, QPushButton,
    QFileDialog, QMessageBox, QStatusBar
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QAction

from models.step_file import StepFile
from services.cache_manager import CacheManager
from services.step_scanner import StepScanner
from services.thumbnail_gen import ThumbnailGenerator
from ui.file_grid import FileGrid
from utils.freecad_runner import FreeCADRunner


class ThumbnailWorker(QThread):
    progress = Signal(int, str)
    finished = Signal()
    thumbnail_ready = Signal(str, str)

    def __init__(self, files: list[StepFile], generator: ThumbnailGenerator):
        super().__init__()
        self.files = files
        self.generator = generator

    def run(self):
        for i, step_file in enumerate(self.files):
            self.progress.emit(int((i / len(self.files)) * 100), step_file.name)
            thumb = self.generator.generate_thumbnail(step_file)
            if thumb:
                self.thumbnail_ready.emit(str(step_file.path), str(thumb))
        self.finished.emit()


class RenameDialog(QDialog):
    def __init__(self, current_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Rename File")
        self.setModal(True)
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        self.input = QLineEdit(current_name)
        layout.addWidget(QLabel("New name:"))
        layout.addWidget(self.input)

        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton("Rename")
        self.btn_cancel = QPushButton("Cancel")
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_ok)

        layout.addLayout(btn_layout)

        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_folder: Path | None = None
        self.files: list[StepFile] = []
        self.cache = CacheManager()
        self.thumbnail_gen = ThumbnailGenerator(self.cache)
        self.thumbnail_worker: ThumbnailWorker | None = None
        self.sort_mode = "name"

        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()

    def _setup_ui(self):
        self.setWindowTitle("StepViewer")
        self.setMinimumSize(900, 600)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumHeight(4)
        layout.addWidget(self.progress_bar)

        self.file_grid = FileGrid()
        self.file_grid.open_requested = self.on_open
        self.file_grid.copy_path_requested = self.on_copy_path
        self.file_grid.rename_requested = self.on_rename
        self.file_grid.delete_requested = self.on_delete
        layout.addWidget(self.file_grid)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Open a folder to start (File → Open Folder)")

    def _setup_menu(self):
        menu_bar = QMenuBar(self)
        self.setMenuBar(menu_bar)

        file_menu = QMenu("File", self)
        menu_bar.addMenu(file_menu)

        open_action = QAction("Open Folder...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_folder)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        view_menu = QMenu("View", self)
        menu_bar.addMenu(view_menu)

        refresh_action = QAction("Refresh", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh)
        view_menu.addAction(refresh_action)

    def _setup_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self.sort_label = QLabel("Sort by:")
        toolbar.addWidget(self.sort_label)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Name", "Date", "Size"])
        self.sort_combo.currentTextChanged.connect(self.on_sort_changed)
        toolbar.addWidget(self.sort_combo)

        toolbar.addSeparator()

        self.view_label = QLabel("View:")
        toolbar.addWidget(self.view_label)

        self.view_combo = QComboBox()
        self.view_combo.addItems(["Grid", "List"])
        self.view_combo.currentTextChanged.connect(self.on_view_changed)
        toolbar.addWidget(self.view_combo)

        toolbar.addSeparator()

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_btn)

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder with .step files",
            str(Path.home())
        )

        if folder:
            self.current_folder = Path(folder)
            self.load_folder()

    def load_folder(self):
        if not self.current_folder:
            return

        self.status_bar.showMessage(f"Scanning {self.current_folder}...")
        self.files = StepScanner.scan_directory(self.current_folder)

        if not self.files:
            self.status_bar.showMessage("No .step files found in this folder")
            return

        self.file_grid.clear()

        for step_file in self.files:
            cached_thumb = self.cache.get_cached_thumbnail(step_file.path, step_file.mtime)
            thumb_path = str(cached_thumb) if cached_thumb else None
            self.file_grid.add_file(step_file, thumb_path)

        self.apply_sort()
        self.status_bar.showMessage(f"Found {len(self.files)} files. Generating previews...")

        self.start_thumbnail_generation()

    def start_thumbnail_generation(self):
        if self.thumbnail_worker and self.thumbnail_worker.isRunning():
            self.thumbnail_worker.terminate()
            self.thumbnail_worker.wait()

        files_needing_thumb = []
        for step_file in self.files:
            cached = self.cache.get_cached_thumbnail(step_file.path, step_file.mtime)
            if not cached:
                files_needing_thumb.append(step_file)

        if not files_needing_thumb:
            self.progress_bar.setVisible(False)
            self.status_bar.showMessage(f"Ready - {len(self.files)} files loaded")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        self.thumbnail_worker = ThumbnailWorker(files_needing_thumb, self.thumbnail_gen)
        self.thumbnail_worker.progress.connect(self.on_thumbnail_progress)
        self.thumbnail_worker.thumbnail_ready.connect(self.on_thumbnail_ready)
        self.thumbnail_worker.finished.connect(self.on_thumbnail_finished)
        self.thumbnail_worker.start()

    def on_thumbnail_progress(self, percent: int, filename: str):
        self.progress_bar.setValue(percent)
        self.status_bar.showMessage(f"Generating: {filename}")

    def on_thumbnail_ready(self, file_path: str, thumb_path: str):
        self.file_grid.update_thumbnail(file_path, thumb_path)

    def on_thumbnail_finished(self):
        self.progress_bar.setVisible(False)
        self.status_bar.showMessage(f"Ready - {len(self.files)} files loaded")

    def on_sort_changed(self, text: str):
        sort_key = text.lower()
        if sort_key == "name":
            self.sort_mode = "name"
        elif sort_key == "date":
            self.sort_mode = "date"
        elif sort_key == "size":
            self.sort_mode = "size"

        if self.files:
            self.apply_sort()

    def on_view_changed(self, text: str):
        self.file_grid.set_view_mode(text.lower())

    def apply_sort(self):
        if self.sort_mode == "name":
            self.files.sort(key=lambda f: f.name.lower())
        elif self.sort_mode == "date":
            self.files.sort(key=lambda f: f.mtime, reverse=True)
        elif self.sort_mode == "size":
            self.files.sort(key=lambda f: f.size, reverse=True)

        self.file_grid.clear()
        for step_file in self.files:
            cached_thumb = self.cache.get_cached_thumbnail(step_file.path, step_file.mtime)
            thumb_path = str(cached_thumb) if cached_thumb else None
            self.file_grid.add_file(step_file, thumb_path)

    def refresh(self):
        if self.current_folder:
            self.cache.invalidate_all()
            self.load_folder()

    def on_open(self, step_file: StepFile):
        if FreeCADRunner.open_in_freecad(step_file.path):
            self.status_bar.showMessage(f"Opening {step_file.name} in FreeCAD...")
        else:
            QMessageBox.warning(
                self,
                "Error",
                f"Could not open FreeCAD.\n\n"
                f"Make sure the AppImage exists at:\n"
                f"{Path.home() / 'repos-Web' / 'visor_step' / 'FreeCAD_1.1.0-Linux-x86_64-py311.AppImage'}"
            )

    def on_copy_path(self, step_file: StepFile):
        path = str(step_file.path.resolve())
        QApplication.clipboard().setText(path)
        self.status_bar.showMessage(f"Copied path: {path}")

    def on_rename(self, step_file: StepFile):
        dialog = RenameDialog(step_file.name, self)
        if dialog.exec():
            new_name = dialog.input.text().strip()
            if new_name and new_name != step_file.name:
                old_path = step_file.path
                new_path = step_file.path.parent / new_name
                try:
                    step_file.path.rename(new_path)
                    self.cache.remove_from_cache(old_path)

                    step_file.path = new_path
                    step_file.name = new_name

                    card = self.file_grid.get_card(str(old_path))
                    if card:
                        del self.file_grid.cards[str(old_path)]
                        self.file_grid.cards[str(new_path)] = card
                        self.file_grid.items.pop(str(old_path), None)
                        self.file_grid.items[str(new_path)] = (step_file, getattr(card, "thumbnail_path", None))
                        card.update_file(step_file)

                    self.status_bar.showMessage(f"Renamed to {new_name}")
                except Exception as e:
                    QMessageBox.warning(self, "Error", f"Could not rename file:\n{str(e)}")

    def on_delete(self, step_file: StepFile):
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Move '{step_file.name}' to trash?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.cache.move_to_trash(step_file.path):
                card = self.file_grid.get_card(str(step_file.path))
                if card:
                    card.setParent(None)
                    card.deleteLater()
                    del self.file_grid.cards[str(step_file.path)]
                    self.file_grid.items.pop(str(step_file.path), None)

                if step_file in self.files:
                    self.files.remove(step_file)

                self.status_bar.showMessage(f"Moved '{step_file.name}' to trash")
            else:
                QMessageBox.warning(self, "Error", "Could not move file to trash")

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.is_dir():
                self.current_folder = path
                self.load_folder()
                break
