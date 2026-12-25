from __future__ import annotations

import time
from typing import Optional

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

from core.tts.base_tts import BaseTTS, TTSResult


class OfflineTTSEngine(BaseTTS):
    provider_name = "offline"

    def __init__(
        self,
        rate: int = 165,
        volume: float = 1.0,
        voice_id: str = "",
        logger: Optional[object] = None,
    ) -> None:
        self.rate = rate
        self.volume = volume
        self.voice_id = voice_id
        self.logger = logger
        self.engine = None

    def is_available(self) -> bool:
        if pyttsx3 is None:
            return False
        if self.engine is None:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty("rate", self.rate)
                self.engine.setProperty("volume", max(0.0, min(1.0, self.volume)))
                if self.voice_id:
                    voices = self.engine.getProperty("voices") or []
                    matching = [
                        voice for voice in voices
                        if self.voice_id in str(getattr(voice, "id", ""))
                    ]
                    if matching:
                        self.engine.setProperty("voice", matching[0].id)
            except Exception:
                self.engine = None
                return False
        return self.engine is not None

    def set_rate(self, rate: int) -> None:
        self.rate = max(50, min(400, int(rate)))
        if self.is_available():
            self.engine.setProperty("rate", self.rate)

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, float(volume)))
        if self.is_available():
            self.engine.setProperty("volume", self.volume)

    def speak(self, text: str) -> TTSResult:
        text = str(text or "").strip()
        if not text:
            return TTSResult(False, "offline", error="Empty text")
        if not self.is_available():
            return TTSResult(False, "offline", error="Offline TTS unavailable")
        started = time.monotonic()
        try:
            self.engine.say(text)
            self.engine.runAndWait()
            return TTSResult(
                True,
                "offline",
                duration=time.monotonic() - started,
            )
        except Exception as exc:
            if self.logger is not None:
                self.logger.warning("Offline TTS failed: %s", type(exc).__name__)
            return TTSResult(False, "offline", error="Offline speech failed")

    def stop(self) -> None:
        if self.engine is not None:
            try:
                self.engine.stop()
            except Exception:
                pass

    def close(self) -> None:
        self.stop()
        self.engine = None
