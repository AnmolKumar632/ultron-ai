from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class VoiceVisualizer(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.state = "IDLE"
        layout = QVBoxLayout(self)
        self.indicator = QLabel("○")
        self.indicator.setAlignment(Qt.AlignCenter)
        self.indicator.setStyleSheet(
            "font-size: 72px; color: #E50914;"
        )
        self.label = QLabel("IDLE")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.indicator)
        layout.addWidget(self.label)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._pulse)
        self._tick = False

    def set_state(self, state: str) -> None:
        self.state = state
        self.label.setText(state)
        active = state not in {"IDLE", "STOPPED", "ERROR", "INTERRUPTED"}
        if active and not self.timer.isActive():
            self.timer.start(650)
        if not active:
            self.timer.stop()
            self.indicator.setText("○")

    def _pulse(self) -> None:
        self._tick = not self._tick
        self.indicator.setText("●" if self._tick else "◉")
