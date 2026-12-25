from PySide6.QtWidgets import QStatusBar, QLabel


class StatusBar(QStatusBar):
    def __init__(self) -> None:
        super().__init__()
        self.provider = QLabel("Provider: Unknown")
        self.network = QLabel("Network: Unknown")
        self.voice = QLabel("Voice: IDLE")
        self.microphone = QLabel("Microphone: Stopped")
        for label in (self.provider, self.network, self.voice, self.microphone):
            self.addPermanentWidget(label)

    def update_status(
        self,
        provider: str,
        network: str,
        voice: str,
        microphone: str,
    ) -> None:
        self.provider.setText(f"Provider: {provider}")
        self.network.setText(f"Network: {network}")
        self.voice.setText(f"Voice: {voice}")
        self.microphone.setText(f"Microphone: {microphone}")
