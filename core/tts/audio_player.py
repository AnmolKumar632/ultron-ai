from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Optional


class AudioPlayer:
    def __init__(self, timeout_seconds: float = 120.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._lock = threading.Lock()
        self._playing = False
        self._pygame = None
        self._stop_event = threading.Event()
        try:
            import pygame

            pygame.mixer.init()
            self._pygame = pygame
        except Exception:
            self._pygame = None

    @property
    def is_playing(self) -> bool:
        return self._playing

    def play(self, audio_path: str | Path, timeout_seconds: Optional[float] = None) -> bool:
        if self._pygame is None:
            return False
        path = Path(audio_path)
        if not path.is_file():
            return False
        with self._lock:
            if self._playing:
                return False
            self._playing = True
            self._stop_event.clear()
        try:
            mixer = self._pygame.mixer
            mixer.music.load(str(path))
            mixer.music.play()
            deadline = time.monotonic() + (
                timeout_seconds or self.timeout_seconds
            )
            while mixer.music.get_busy():
                if self._stop_event.is_set():
                    mixer.music.stop()
                    break
                if time.monotonic() >= deadline:
                    mixer.music.stop()
                    break
                time.sleep(0.05)
            return not self._stop_event.is_set()
        except Exception:
            return False
        finally:
            with self._lock:
                self._playing = False

    def stop(self) -> None:
        self._stop_event.set()
        if self._pygame is not None:
            try:
                self._pygame.mixer.music.stop()
            except Exception:
                pass

    def close(self) -> None:
        self.stop()
        if self._pygame is not None:
            try:
                self._pygame.mixer.quit()
            except Exception:
                pass
