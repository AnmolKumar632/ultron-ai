"""Hybrid Google and Faster Whisper speech-to-text routing."""

from __future__ import annotations

from dataclasses import dataclass
import threading
from typing import Optional

import numpy as np

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

from core.logger import get_logger


@dataclass(frozen=True)
class TranscriptionResult:
    success: bool
    text: str
    engine: Optional[str]
    mode: str
    error: Optional[str] = None

    def to_dict(self) -> dict[str, object]:
        return {
            "success": self.success,
            "text": self.text,
            "engine": self.engine,
            "mode": self.mode,
            "error": self.error,
        }


class SpeechToText:
    def __init__(
        self,
        mode_router: object,
        sample_rate: int = 16000,
        language: str = "en-US",
        whisper_model: str = "base.en",
        whisper_device: str = "cpu",
        whisper_compute_type: str = "int8",
        eager_whisper: bool = False,
        online_enabled: bool = True,
        logger: Optional[object] = None,
        recognizer: Optional[object] = None,
        whisper_model_instance: Optional[object] = None,
    ) -> None:
        self.mode_router = mode_router
        self.sample_rate = sample_rate
        self.language = language
        self.whisper_model_name = whisper_model
        self.whisper_device = whisper_device
        self.whisper_compute_type = whisper_compute_type
        self.online_enabled = online_enabled
        self.logger = logger or get_logger("ultron.stt")
        self.recognizer = recognizer
        self._whisper_model_instance = whisper_model_instance
        self._whisper_lock = threading.Lock()

        if eager_whisper:
            self.load_whisper()

    def load_whisper(self) -> bool:
        if self._whisper_model_instance is not None:
            return True
        if WhisperModel is None:
            self.logger.error("Faster Whisper is not installed")
            return False
        with self._whisper_lock:
            if self._whisper_model_instance is not None:
                return True
            try:
                self._whisper_model_instance = WhisperModel(
                    self.whisper_model_name,
                    device=self.whisper_device,
                    compute_type=self.whisper_compute_type,
                )
                self.logger.info(
                    "Offline Whisper model ready: %s",
                    self.whisper_model_name,
                )
                return True
            except Exception as exc:
                self.logger.error("Unable to load Whisper model: %s", exc)
                self._whisper_model_instance = None
                return False

    def _mode(self) -> str:
        try:
            selected = self.mode_router.select_mode()
            if isinstance(selected, dict):
                mode = str(selected.get("mode", "OFFLINE")).upper()
            else:
                mode = str(getattr(selected, "mode", "OFFLINE")).upper()
            return mode if mode in {"ONLINE", "OFFLINE"} else "OFFLINE"
        except Exception as exc:
            self.logger.warning("Unable to determine operating mode: %s", exc)
            return "OFFLINE"

    def transcribe_google(self, pcm_bytes: bytes) -> TranscriptionResult:
        if not self.online_enabled:
            raise RuntimeError("Online STT is disabled")
        if sr is None:
            raise RuntimeError("SpeechRecognition is not installed")
        if not pcm_bytes:
            raise ValueError("Empty recording")

        recognizer = self.recognizer
        if recognizer is None:
            recognizer = sr.Recognizer()
        audio = sr.AudioData(pcm_bytes, self.sample_rate, 2)
        text = recognizer.recognize_google(audio, language=self.language)
        clean = str(text).strip()
        if not clean:
            raise ValueError("Empty transcription")
        return TranscriptionResult(
            success=True,
            text=clean,
            engine="google",
            mode="ONLINE",
            error=None,
        )

    def transcribe_whisper(self, pcm_bytes: bytes) -> TranscriptionResult:
        if not pcm_bytes:
            return TranscriptionResult(
                success=False,
                text="",
                engine="whisper",
                mode="OFFLINE",
                error="Empty recording",
            )
        if not self.load_whisper():
            return TranscriptionResult(
                success=False,
                text="",
                engine="whisper",
                mode="OFFLINE",
                error="Whisper model unavailable",
            )

        try:
            samples = np.frombuffer(pcm_bytes, dtype="<i2")
            audio = samples.astype(np.float32) / 32768.0
            segments, _ = self._whisper_model_instance.transcribe(
                audio,
                language=self.language.split("-", 1)[0],
            )
            text = " ".join(
                str(segment.text).strip()
                for segment in segments
                if str(segment.text).strip()
            ).strip()
            if not text:
                return TranscriptionResult(
                    success=False,
                    text="",
                    engine="whisper",
                    mode="OFFLINE",
                    error="Speech could not be understood",
                )
            return TranscriptionResult(
                success=True,
                text=text,
                engine="whisper",
                mode="OFFLINE",
                error=None,
            )
        except Exception as exc:
            self.logger.error("Whisper transcription failed: %s", exc)
            return TranscriptionResult(
                success=False,
                text="",
                engine="whisper",
                mode="OFFLINE",
                error="Whisper transcription failed",
            )

    def transcribe(self, pcm_bytes: bytes) -> TranscriptionResult:
        if not pcm_bytes:
            mode = self._mode()
            return TranscriptionResult(
                success=False,
                text="",
                engine=None,
                mode=mode,
                error="Empty recording",
            )

        mode = self._mode()
        if mode == "OFFLINE" or not self.online_enabled:
            result = self.transcribe_whisper(pcm_bytes)
            return TranscriptionResult(
                success=result.success,
                text=result.text,
                engine=result.engine,
                mode="OFFLINE",
                error=result.error,
            )

        try:
            result = self.transcribe_google(pcm_bytes)
            return TranscriptionResult(
                success=True,
                text=result.text,
                engine="google",
                mode="ONLINE",
                error=None,
            )
        except Exception as exc:
            error_name = type(exc).__name__
            unknown_error = getattr(sr, "UnknownValueError", ()) if sr is not None else ()
            request_error = getattr(sr, "RequestError", ()) if sr is not None else ()
            if unknown_error and isinstance(exc, unknown_error):
                return TranscriptionResult(
                    success=False,
                    text="",
                    engine="google",
                    mode="ONLINE",
                    error="Speech could not be understood",
                )
            if request_error and isinstance(exc, request_error):
                self.logger.warning("Google Speech Recognition unavailable")
                fallback = self.transcribe_whisper(pcm_bytes)
                return TranscriptionResult(
                    success=fallback.success,
                    text=fallback.text,
                    engine=fallback.engine,
                    mode="ONLINE",
                    error=fallback.error,
                )
            if error_name in {"Timeout", "TimeoutError"}:
                fallback = self.transcribe_whisper(pcm_bytes)
                return TranscriptionResult(
                    success=fallback.success,
                    text=fallback.text,
                    engine=fallback.engine,
                    mode="ONLINE",
                    error=fallback.error,
                )
            if isinstance(exc, (ConnectionError, OSError)):
                fallback = self.transcribe_whisper(pcm_bytes)
                return TranscriptionResult(
                    success=fallback.success,
                    text=fallback.text,
                    engine=fallback.engine,
                    mode="ONLINE",
                    error=fallback.error,
                )
            self.logger.warning(
                "Google transcription failed: %s",
                exc,
            )
            return TranscriptionResult(
                success=False,
                text="",
                engine="google",
                mode="ONLINE",
                error="Speech recognition failed",
            )
