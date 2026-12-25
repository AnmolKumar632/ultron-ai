"""Continuous local wake-word detection using openWakeWord."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable, Optional

import numpy as np

try:
    from openwakeword.model import Model as OpenWakeWordModel
except ImportError:
    OpenWakeWordModel = None

from core.audio_manager import AudioManager
from core.logger import get_logger


class WakeWordDetector:
    WAKE_WORD_THRESHOLD = 0.5
    SAMPLE_RATE = 16000
    CHUNK_SIZE = 1280

    def __init__(
        self,
        audio_manager: AudioManager,
        threshold: float = WAKE_WORD_THRESHOLD,
        custom_model_path: Optional[Path] = None,
        logger: Optional[object] = None,
        model_factory: Optional[Callable[..., object]] = None,
    ) -> None:
        self.audio_manager = audio_manager
        self.threshold = min(1.0, max(0.0, threshold))
        self.custom_model_path = (
            Path(custom_model_path) if custom_model_path is not None else None
        )
        self.logger = logger or get_logger("ultron.wake_word")
        self.model_factory = model_factory
        self.model = None
        self.model_name = "hey_jarvis"
        self.custom_model_loaded = False
        self._listening = False
        self._paused = False
        self._detected = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[], None]] = None

    def load_model(self) -> bool:
        factory = self.model_factory or (
            OpenWakeWordModel if OpenWakeWordModel is not None else None
        )
        if factory is None:
            self.logger.warning(
                "openWakeWord is unavailable; wake-word detection is disabled"
            )
            return False

        if self.custom_model_path and self.custom_model_path.is_file():
            try:
                self.model = factory(
                    wakeword_model_paths=[str(self.custom_model_path)],
                    inference_framework="onnx",
                )
                self.model_name = self.custom_model_path.stem
                self.custom_model_loaded = True
                self.logger.info("Loaded custom wake-word model: %s", self.model_name)
                return True
            except Exception as exc:
                self.logger.warning(
                    "Custom wake-word model failed to load: %s. Using hey_jarvis.",
                    exc,
                )

        try:
            try:
                from openwakeword.utils import download_models

                download_models(
                    model_names=["hey_jarvis"],
                )
            except Exception as exc:
                self.logger.warning(
                    "Could not verify/download hey_jarvis model assets: %s",
                    exc,
                )
            self.model = factory(
                wakeword_models=["hey_jarvis"],
                inference_framework="onnx",
            )
            self.model_name = "hey_jarvis"
            self.logger.info("Using built-in wake-word model: hey_jarvis")
            return True
        except Exception as exc:
            self.logger.error("Unable to load wake-word model: %s", exc)
            self.model = None
            return False

    def detect_wake_word(self, audio_chunk: np.ndarray | bytes) -> bool:
        if self.model is None or self._detected:
            return False
        if isinstance(audio_chunk, bytes):
            samples = self.audio_manager.convert_to_numpy(audio_chunk)
        elif isinstance(audio_chunk, bytearray):
            samples = self.audio_manager.convert_to_numpy(bytes(audio_chunk))
        else:
            samples = np.asarray(audio_chunk, dtype=np.int16)

        try:
            scores = self.model.predict(samples)
        except (AttributeError, TypeError, ValueError) as exc:
            self.logger.warning("Wake-word prediction failed: %s", exc)
            return False

        confidence = 0.0
        if isinstance(scores, dict):
            if self.model_name in scores:
                confidence = float(scores[self.model_name])
            elif scores:
                confidence = max(float(value) for value in scores.values())
        elif isinstance(scores, (float, int)):
            confidence = float(scores)

        if confidence >= self.threshold:
            self._detected = True
            self.logger.info("Wake word detected (confidence %.3f)", confidence)
            if self._callback is not None:
                self._callback()
            return True
        return False

    def start_listening(
        self,
        callback: Optional[Callable[[], None]] = None,
    ) -> bool:
        if self._thread is not None and self._thread.is_alive():
            return True
        if self.model is None and not self.load_model():
            return False
        if not self.audio_manager.initialize():
            return False
        self._callback = callback
        self._detected = False
        self._paused = False
        self._listening = True
        self._thread = threading.Thread(
            target=self._listen_loop,
            name="ultron-wake-word",
            daemon=True,
        )
        self._thread.start()
        return True

    def _listen_loop(self) -> None:
        while self._listening:
            if self._paused:
                threading.Event().wait(0.02)
                continue
            chunk = self.audio_manager.read_chunk()
            if chunk:
                self.detect_wake_word(chunk)

    def pause_listening(self) -> None:
        self._paused = True

    def resume_listening(self) -> None:
        self.reset_audio_buffer()
        self._detected = False
        self._paused = False

    def reset_audio_buffer(self) -> None:
        self._detected = False
        self.audio_manager.reset_buffer()
        reset = getattr(self.model, "reset", None)
        if callable(reset):
            reset()

    def stop_listening(self) -> None:
        self._listening = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
        self._thread = None
