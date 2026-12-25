from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
)


class SettingsPanel(QWidget):
    provider_changed = Signal(str)
    settings_applied = Signal(dict)

    def __init__(self, config: object) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        ai_row = QHBoxLayout()
        ai_row.addWidget(QLabel("AI provider"))
        self.provider = QComboBox()
        self.provider.addItems(["Automatic", "Gemini", "Ollama"])
        ai_row.addWidget(self.provider)
        layout.addLayout(ai_row)

        tts_row = QHBoxLayout()
        tts_row.addWidget(QLabel("TTS provider"))
        self.tts_provider = QComboBox()
        self.tts_provider.addItems(["Automatic", "Edge", "Offline"])
        tts_row.addWidget(self.tts_provider)
        layout.addLayout(tts_row)

        self.memory_enabled = QCheckBox("Enable persistent memory")
        self.memory_enabled.setChecked(bool(getattr(config, "memory_enabled", True)))
        self.auto_extract = QCheckBox("Enable automatic memory extraction")
        self.auto_extract.setChecked(bool(getattr(config, "memory_auto_extract", True)))
        self.tts_enabled = QCheckBox("Enable voice output")
        self.tts_enabled.setChecked(bool(getattr(config, "tts_enabled", True)))
        layout.addWidget(self.memory_enabled)
        layout.addWidget(self.auto_extract)
        layout.addWidget(self.tts_enabled)

        voice_row = QHBoxLayout()
        voice_row.addWidget(QLabel("Speech volume"))
        self.volume = QDoubleSpinBox()
        self.volume.setRange(0.0, 1.0)
        self.volume.setSingleStep(0.1)
        self.volume.setValue(float(getattr(config, "speech_volume", 1.0)))
        voice_row.addWidget(self.volume)
        layout.addLayout(voice_row)

        rate_row = QHBoxLayout()
        rate_row.addWidget(QLabel("Speech rate"))
        self.rate = QSpinBox()
        self.rate.setRange(50, 400)
        self.rate.setValue(int(getattr(config, "offline_speech_rate", 165)))
        rate_row.addWidget(self.rate)
        layout.addLayout(rate_row)

        layout.addStretch()
        apply_button = QPushButton("Apply settings")
        layout.addWidget(apply_button)
        self.provider.currentTextChanged.connect(
            lambda text: self.provider_changed.emit(text.lower())
        )
        apply_button.clicked.connect(self._apply)

    def _apply(self) -> None:
        self.settings_applied.emit({
            "provider": self.provider.currentText(),
            "tts_provider": self.tts_provider.currentText(),
            "memory_enabled": self.memory_enabled.isChecked(),
            "memory_auto_extract": self.auto_extract.isChecked(),
            "tts_enabled": self.tts_enabled.isChecked(),
            "speech_volume": self.volume.value(),
            "offline_speech_rate": self.rate.value(),
        })
