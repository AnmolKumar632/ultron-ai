from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QInputDialog, QMessageBox,
)


class MemoryPanel(QWidget):
    add_requested = Signal(str)
    delete_requested = Signal(int)
    clear_requested = Signal()

    def __init__(self, manager: object) -> None:
        super().__init__()
        self.manager = manager
        layout = QVBoxLayout(self)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search stored memories...")
        search_button = QPushButton("Search")
        add_button = QPushButton("Add memory")
        clear_button = QPushButton("Clear all")
        search_row.addWidget(self.search)
        search_row.addWidget(search_button)
        search_row.addWidget(add_button)
        search_row.addWidget(clear_button)
        layout.addLayout(search_row)
        self.list = QListWidget()
        layout.addWidget(self.list)

        search_button.clicked.connect(self.refresh_search)
        add_button.clicked.connect(self._add)
        clear_button.clicked.connect(self.clear_requested.emit)
        self.refresh()

    def refresh(self) -> None:
        self._render(self.manager.list_memories())

    def refresh_search(self) -> None:
        query = self.search.text().strip()
        records = (
            self.manager.search_memories(query)
            if query
            else self.manager.list_memories()
        )
        self._render(records)

    def _render(self, records) -> None:
        self.list.clear()
        for record in records:
            item = QListWidgetItem(
                f"[{record.id}] {record.category}/{record.key}: {record.value}"
            )
            item.setData(32, record.id)
            self.list.addItem(item)

    def _add(self) -> None:
        value, accepted = QInputDialog.getText(
            self,
            "Add memory",
            "Value:",
        )
        if accepted and value.strip():
            self.add_requested.emit(value.strip())
