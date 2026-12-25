from __future__ import annotations

import threading
from typing import Optional

from core.tts.base_tts import BaseTTS, TTSResult
from core.tts.speech_formatter import SpeechFormatter


class TTSManager:
    def __init__(
        self,
        edge: Optional[BaseTTS] = None,
        offline: Optional[BaseTTS] = None,
        preferred_provider: str = "auto",
        auto_fallback: bool = True,
        formatter: Optional[SpeechFormatter] = None,
        enabled: bool = True,
        logger: Optional[object] = None,
    ) -> None:
        self.edge = edge
        self.offline = offline
        self.preferred_provider = preferred_provider
        self.auto_fallback = auto_fallback
        self.formatter = formatter or SpeechFormatter()
        self.enabled = enabled
        self.logger = logger
        self._lock = threading.Lock()
        self._speaking = False

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    def set_manual_provider(self, provider: Optional[str]) -> bool:
        if provider not in {None, "edge", "offline"}:
            return False
        self.preferred_provider = provider or "auto"
        return True

    def get_status(self) -> dict[str, object]:
        return {
            "active": self.preferred_provider,
            "edge_available": bool(self.edge and self.edge.is_available()),
            "offline_available": bool(self.offline and self.offline.is_available()),
            "enabled": self.enabled,
        }

    def speak(self, text: str) -> TTSResult:
        if not self.enabled:
            return TTSResult(False, "disabled", error="TTS is disabled")
        formatted = self.formatter.format(text)
        if not formatted:
            return TTSResult(False, "none", error="Empty text")
        with self._lock:
            if self._speaking:
                return TTSResult(False, "none", error="Speech already in progress")
            self._speaking = True
        try:
            selected = self.preferred_provider
            if selected == "edge" and self.edge:
                result = self.edge.speak(formatted)
                if result.success:
                    return result
                if self.auto_fallback and self.offline:
                    return self.offline.speak(formatted)
                return result
            if selected == "offline" and self.offline:
                return self.offline.speak(formatted)
            if selected in {"auto", "edge"} and self.edge and self.edge.is_available():
                result = self.edge.speak(formatted)
                if result.success:
                    return result
                if self.auto_fallback and self.offline:
                    return self.offline.speak(formatted)
            if self.offline:
                return self.offline.speak(formatted)
            return TTSResult(False, "none", error="Both TTS engines unavailable")
        finally:
            with self._lock:
                self._speaking = False

    def stop(self) -> None:
        if self.edge:
            self.edge.stop()
        if self.offline:
            self.offline.stop()
        with self._lock:
            self._speaking = False

    def close(self) -> None:
        self.stop()
        if self.edge:
            self.edge.close()
        if self.offline:
            self.offline.close()
