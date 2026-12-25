from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget


class ToolActivityPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        layout.addWidget(self.list)

    def add_activity(self, tool_name: str, success: bool, duration: float) -> None:
        state = "SUCCESS" if success else "FAILED"
        item = QListWidgetItem(
            f"{tool_name} • {state} • {duration:.3f}s"
        )
        self.list.insertItem(0, item)
