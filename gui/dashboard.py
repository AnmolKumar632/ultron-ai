from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from gui.components.status_card import StatusCard
from gui.voice_visualizer import VoiceVisualizer


class Dashboard(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QGridLayout(self)
        self.provider_card = StatusCard("AI provider")
        self.voice_card = StatusCard("Voice engine")
        self.memory_card = StatusCard("Persistent memory")
        self.visualizer = VoiceVisualizer()
        self.startup_label = QLabel("ULTRON SYSTEMS INITIALIZING")
        self.startup_label.setAlignment(Qt.AlignCenter)
        self.startup_label.setStyleSheet("color: #A0A0A0;")
        self.startup_label.setMaximumHeight(36)
        for card in (
            self.provider_card,
            self.voice_card,
            self.memory_card,
        ):
            card.setMaximumHeight(150)
        layout.addWidget(self.provider_card, 0, 0)
        layout.addWidget(self.voice_card, 0, 1)
        layout.addWidget(self.memory_card, 0, 2)
        layout.addWidget(self.visualizer, 1, 0, 1, 3)
        layout.addWidget(self.startup_label, 2, 0, 1, 3)
        layout.setRowStretch(1, 1)
