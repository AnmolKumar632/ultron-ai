from __future__ import annotations

import asyncio
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

try:
    import edge_tts
except ImportError:
    edge_tts = None

from core.tts.base_tts import BaseTTS, TTSResult
from core.tts.audio_player import AudioPlayer


class EdgeTTSEngine(BaseTTS):
    provider_name = "edge"

    def __init__(
        self,
        temp_directory: str | Path,
        voice: str = "en-US-ChristopherNeural",
        rate: str = "-5%",
        pitch: str = "-8Hz",
        player: Optional[AudioPlayer] = None,
        logger: Optional[object] = None,
    ) -> None:
        self.voice = voice
        self.rate = rate
        self.pitch = pitch
        self.temp_directory = Path(temp_directory)
        self.temp_directory.mkdir(parents=True, exist_ok=True)
        self.player = player or AudioPlayer()
        self.logger = logger
        self._loop_thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._loop_ready = threading.Event()
        self._start_loop()

    def _start_loop(self) -> None:
        if self._loop_thread is not None and self._loop_thread.is_alive():
            return

        def run_loop() -> None:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop_ready.set()
            self._loop.run_forever()

        self._loop_thread = threading.Thread(
            target=run_loop,
            name="ultron-edge-tts",
            daemon=True,
        )
        self._loop_thread.start()
        self._loop_ready.wait(timeout=2.0)

    def is_available(self) -> bool:
        return edge_tts is not None

    def _generate(self, text: str, path: Path) -> None:
        async def generate() -> None:
            communicator = edge_tts.Communicate(
                text=text,
                voice=self.voice,
                rate=self.rate,
                pitch=self.pitch,
            )
            await communicator.save(str(path))

        if self._loop is None or not self._loop_ready.is_set():
            raise RuntimeError("TTS event loop unavailable")
        future = asyncio.run_coroutine_threadsafe(generate(), self._loop)
        future.result(timeout=60)

    def speak(self, text: str) -> TTSResult:
        text = str(text or "").strip()
        if not text:
            return TTSResult(False, "edge", error="Empty text")
        if not self.is_available():
            return TTSResult(False, "edge", error="Edge TTS unavailable")
        path = self.temp_directory / f"edge-{uuid.uuid4().hex}.mp3"
        started = time.monotonic()
        try:
            self._generate(text, path)
            played = self.player.play(path)
            duration = time.monotonic() - started
            if not played:
                return TTSResult(False, "edge", error="Audio playback interrupted or unavailable", duration=duration)
            return TTSResult(True, "edge", duration=duration)
        except Exception as exc:
            if self.logger is not None:
                self.logger.warning("Edge TTS failed: %s", type(exc).__name__)
            return TTSResult(False, "edge", error="Edge TTS request failed")
        finally:
            try:
                if path.exists():
                    path.unlink()
            except Exception:
                pass

    def stop(self) -> None:
        self.player.stop()

    def close(self) -> None:
        self.stop()
        self.player.close()
        if self._loop is not None:
            try:
                self._loop.call_soon_threadsafe(self._loop.stop)
            except Exception:
                pass
