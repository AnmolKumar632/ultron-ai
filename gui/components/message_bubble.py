from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class MessageBubble(QWidget):
    def __init__(self, role: str, text: str, provider: str = "") -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(label.textInteractionFlags())
        meta = QLabel(
            f"{'ULTRON' if role == 'assistant' else 'USER'}"
            f"{' • ' + provider if provider else ''}"
        )
        meta.setStyleSheet("color: #A0A0A0; font-size: 10px;")
        layout.addWidget(meta)
        layout.addWidget(label)
        self.setStyleSheet(
            "background: #1D1D1D; border-radius: 10px; "
            "border: 1px solid #303030; padding: 8px;"
            if role == "assistant"
            else "background: #26090B; border-radius: 10px; "
            "border: 1px solid #641116; padding: 8px;"
        )
