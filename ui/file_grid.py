from PySide6.QtWidgets import QWidget, QGridLayout, QScrollArea, QVBoxLayout
from PySide6.QtCore import Qt

from models.step_file import StepFile
from ui.file_card import FileCard
from ui.file_list_item import FileListItem


class FileGrid(QWidget):
    open_requested = None
    copy_path_requested = None
    rename_requested = None
    delete_requested = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cards: dict[str, FileCard] = {}
        self.items: dict[str, tuple[StepFile, str | None]] = {}
        self.view_mode = "grid"
        self._columns = 0
        self._setup_ui()

    def _setup_ui(self):
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none;")

        self.container = QWidget()
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setSpacing(12)
        self.grid_layout.setContentsMargins(12, 12, 12, 12)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        self.scroll.setWidget(self.container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.scroll)

    def clear(self):
        for card in self.cards.values():
            card.setParent(None)
            card.deleteLater()
        self.cards.clear()
        self.items.clear()
        self._columns = 0

    def add_file(self, step_file: StepFile, thumbnail_path: str = None) -> FileCard:
        self.items[str(step_file.path)] = (step_file, thumbnail_path)
        card = self._create_widget(step_file, thumbnail_path)
        self._relayout_cards(force=True)

        return card

    def set_view_mode(self, view_mode: str):
        if view_mode == self.view_mode:
            return

        self.view_mode = view_mode
        self._rebuild_widgets()
        self._relayout_cards(force=True)

    def get_card(self, file_path: str) -> FileCard | None:
        return self.cards.get(file_path)

    def update_thumbnail(self, file_path: str, thumbnail_path: str):
        if file_path in self.items:
            step_file, _ = self.items[file_path]
            self.items[file_path] = (step_file, thumbnail_path)

        if file_path in self.cards:
            self.cards[file_path].update_thumbnail(thumbnail_path)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._relayout_cards()

    def _calculate_columns(self) -> int:
        if self.view_mode == "list":
            return 1

        card_width = 180
        spacing = self.grid_layout.spacing()
        margins = self.grid_layout.contentsMargins()
        available = self.scroll.viewport().width() - margins.left() - margins.right()
        return max(1, (available + spacing) // (card_width + spacing))

    def _relayout_cards(self, force: bool = False):
        if not self.cards:
            return

        columns = self._calculate_columns()
        if not force and columns == self._columns:
            return

        self._columns = columns

        while self.grid_layout.count():
            self.grid_layout.takeAt(0)

        for index, card in enumerate(self.cards.values()):
            row = index // columns
            col = index % columns
            self.grid_layout.addWidget(card, row, col)

        self.container.adjustSize()

    def _create_widget(self, step_file: StepFile, thumbnail_path: str | None):
        if self.view_mode == "list":
            card = FileListItem(step_file, thumbnail_path)
        else:
            card = FileCard(step_file, thumbnail_path)

        if self.open_requested:
            card.open_requested.connect(self.open_requested)
        if self.copy_path_requested:
            card.copy_path_requested.connect(self.copy_path_requested)
        if self.rename_requested:
            card.rename_requested.connect(self.rename_requested)
        if self.delete_requested:
            card.delete_requested.connect(self.delete_requested)

        self.cards[str(step_file.path)] = card
        return card

    def _rebuild_widgets(self):
        for card in self.cards.values():
            card.setParent(None)
            card.deleteLater()
        self.cards.clear()
        self._columns = 0

        for step_file, thumbnail_path in self.items.values():
            self._create_widget(step_file, thumbnail_path)
