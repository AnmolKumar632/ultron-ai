from PySide6.QtWidgets import QListWidget, QListWidgetItem, QWidget, QVBoxLayout, QLabel


class Sidebar(QWidget):
    navigation_requested = None

    def __init__(self) -> None:
        super().__init__()
        self.setFixedWidth(210)
        layout = QVBoxLayout(self)
        logo = QLabel("ULTRON")
        logo.setStyleSheet("font-size: 22px; font-weight: bold; color: #E50914;")
        layout.addWidget(logo)
        self.items = QListWidget()
        for name in (
            "Dashboard",
            "Chat",
            "Memory",
            "System Monitor",
            "Tool Activity",
            "Settings",
        ):
            QListWidgetItem(name, self.items)
        layout.addWidget(self.items)
        version = QLabel("ULTRON AI • 1.0")
        version.setStyleSheet("color: #A0A0A0;")
        layout.addWidget(version)
