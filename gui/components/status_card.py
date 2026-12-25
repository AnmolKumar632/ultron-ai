from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class StatusCard(QWidget):
    def __init__(self, title: str, value: str = "Unavailable") -> None:
        super().__init__()
        self.setObjectName("panel")
        layout = QVBoxLayout(self)
        title_label = QLabel(title.upper())
        title_label.setStyleSheet("color: #A0A0A0; font-size: 11px;")
        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)
