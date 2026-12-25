"""Microphone streaming and PCM buffer management."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable, Optional

import numpy as np

try:
    import pyaudio
except ImportError:
    pyaudio = None

from core.logger import get_logger


class AudioManager:
    SAMPLE_RATE = 16000
    CHANNELS = 1
    CHUNK_SIZE = 1280

    def __init__(
        self,
        sample_rate: int = SAMPLE_RATE,
        channels: int = CHANNELS,
        chunk_size: int = CHUNK_SIZE,
        device_index: Optional[int] = None,
        logger: Optional[object] = None,
        pyaudio_instance: Optional[object] = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.device_index = device_index
        self.logger = logger or get_logger("ultron.audio")
        self._pyaudio_instance = pyaudio_instance
        self.stream = None
        self.buffer = bytearray()
        self._buffer_limit_bytes = sample_rate * 2 * 20
        self._lock = threading.Lock()
        self._retries = 0
        self.initialized = False

    @property
    def format(self) -> int:
        if pyaudio is None:
            return 8
        return pyaudio.paInt16

    def initialize(self) -> bool:
        if pyaudio is None:
            raise RuntimeError("PyAudio is not installed")
        if self.initialized:
            return True
        try:
            if self._pyaudio_instance is None:
                self._pyaudio_instance = pyaudio.PyAudio()
            self.stream = self._pyaudio_instance.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device_index,
                frames_per_buffer=self.chunk_size,
            )
            self.initialized = True
            self._retries = 0
            self.logger.info("Microphone initialized")
            return True
        except Exception as exc:
            self.logger.error("Unable to initialize microphone: %s", exc)
            self.initialized = False
            return False

    def read_chunk(self) -> Optional[bytes]:
        if not self.initialized or self.stream is None:
            if not self.recover():
                return None
        try:
            data = self.stream.read(
                self.chunk_size,
                exception_on_overflow=False,
            )
            self._retries = 0
            return data
        except Exception as exc:
            self.logger.warning("Microphone read failed: %s", exc)
            self.initialized = False
            return None

    def convert_to_numpy(self, pcm_bytes: bytes) -> np.ndarray:
        if not isinstance(pcm_bytes, (bytes, bytearray)):
            raise TypeError("PCM input must be bytes")
        if len(pcm_bytes) % 2:
            pcm_bytes = bytes(pcm_bytes[:-1])
        return np.frombuffer(pcm_bytes, dtype="<i2").copy()

    def append_buffer(self, pcm_bytes: bytes) -> None:
        with self._lock:
            self.buffer.extend(pcm_bytes)
            if len(self.buffer) > self._buffer_limit_bytes:
                excess = len(self.buffer) - self._buffer_limit_bytes
                del self.buffer[:excess]

    def get_buffer(self) -> bytes:
        with self._lock:
            return bytes(self.buffer)

    def reset_buffer(self) -> None:
        with self._lock:
            self.buffer.clear()

    def recover(self) -> bool:
        if self._retries >= 3:
            return False
        self._retries += 1
        time.sleep(min(0.1 * self._retries, 0.3))
        if self.stream is not None:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except Exception:
                pass
        self.stream = None
        self.initialized = False
        return self.initialize()

    def close(self) -> None:
        if self.stream is not None:
            try:
                if getattr(self.stream, "is_active", lambda: False)():
                    self.stream.stop_stream()
                self.stream.close()
            except Exception as exc:
                self.logger.warning("Unable to close microphone stream: %s", exc)
        self.stream = None
        self.initialized = False
        if self._pyaudio_instance is not None:
            try:
                self._pyaudio_instance.terminate()
            except Exception as exc:
                self.logger.warning("Unable to terminate PyAudio: %s", exc)
        self._pyaudio_instance = None
        self.reset_buffer()
