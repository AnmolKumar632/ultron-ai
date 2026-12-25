from PySide6.QtCore import Qt, Signal, QEvent, QObject
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QWidget, QLabel, QScrollArea,
    QPlainTextEdit, QPushButton,
)

from gui.components.message_bubble import MessageBubble


class ChatPanel(QWidget):
    send_requested = Signal(str)
    clear_requested = Signal()
    voice_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("ULTRON CONVERSATION")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.history = QWidget()
        self.history_layout = QVBoxLayout(self.history)
        self.history_layout.addStretch()
        self.scroll.setWidget(self.history)
        layout.addWidget(self.scroll)

        composer = QHBoxLayout()
        self.input = QPlainTextEdit()
        self.input.setMaximumHeight(90)
        self.input.setPlaceholderText("Type a command or question...")
        self.input.installEventFilter(self)
        self.send_button = QPushButton("Send")
        self.voice_button = QPushButton("Microphone")
        clear_button = QPushButton("Clear")
        composer.addWidget(self.input)
        composer.addWidget(self.send_button)
        composer.addWidget(self.voice_button)
        composer.addWidget(clear_button)
        layout.addLayout(composer)

        self.send_button.clicked.connect(self._send)
        clear_button.clicked.connect(self.clear_requested.emit)
        self.voice_button.clicked.connect(self.voice_requested.emit)

    def eventFilter(self, watched: QObject, event) -> bool:
        if watched is self.input and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (
                event.modifiers() & Qt.ShiftModifier
            ):
                self._send()
                return True
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (
            event.modifiers() & Qt.ShiftModifier
        ):
            self._send()
            return
        super().keyPressEvent(event)

    def _send(self) -> None:
        text = self.input.toPlainText().strip()
        if text:
            self.input.clear()
            self.send_requested.emit(text)

    def add_message(self, role: str, text: str, provider: str = "") -> None:
        bubble = MessageBubble(role, text, provider)
        stretch = self.history_layout.takeAt(self.history_layout.count() - 1)
        if stretch:
            stretch = None
        self.history_layout.addWidget(bubble)
        self.history_layout.addStretch()
        self.scroll.verticalScrollBar().setValue(
            self.scroll.verticalScrollBar().maximum()
        )

    def clear(self) -> None:
        while self.history_layout.count():
            item = self.history_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.history_layout.addStretch()
