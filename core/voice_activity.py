"""Voice activity detection and command recording segmentation."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Iterable, Optional

import numpy as np

try:
    import webrtcvad
except ImportError:
    webrtcvad = None

from core.logger import get_logger


@dataclass(frozen=True)
class VADResult:
    is_speech: bool
    speech_started: bool
    speech_ended: bool
    recording_complete: bool
    timed_out: bool


class VoiceActivityDetector:
    SILENCE_DURATION = 1.5
    MIN_SPEECH_DURATION = 0.3
    MAX_RECORDING_DURATION = 15.0

    def __init__(
        self,
        silence_duration: float = SILENCE_DURATION,
        min_speech_duration: float = MIN_SPEECH_DURATION,
        max_recording_duration: float = MAX_RECORDING_DURATION,
        sample_rate: int = 16000,
        aggressiveness: int = 2,
        vad_instance: Optional[object] = None,
        logger: Optional[object] = None,
    ) -> None:
        self.silence_duration = max(0.1, silence_duration)
        self.min_speech_duration = max(0.05, min_speech_duration)
        self.max_recording_duration = max(1.0, max_recording_duration)
        self.sample_rate = sample_rate
        self.logger = logger or get_logger("ultron.vad")
        self.vad_instance = vad_instance
        self._recording_started = False
        self._recording_started_at = 0.0
        self._silence_started_at: Optional[float] = None
        self._last_speech_at: Optional[float] = None
        self._captured = bytearray()
        self._pre_roll = deque(maxlen=max(1, int(1.0 * sample_rate * 2 / 1280)))

        if vad_instance is not None:
            self.vad = vad_instance
        elif webrtcvad is not None:
            self.vad = webrtcvad.Vad(aggressiveness)
        else:
            self.vad = None
            self.logger.warning(
                "WebRTC VAD is unavailable; using amplitude-based fallback"
            )

    def reset(self) -> None:
        self._recording_started = False
        self._recording_started_at = 0.0
        self._silence_started_at = None
        self._last_speech_at = None
        self._captured.clear()
        self._pre_roll.clear()

    def set_silence_duration(self, seconds: float) -> None:
        self.silence_duration = max(0.1, seconds)

    def add_pre_roll(self, pcm_bytes: bytes) -> None:
        self._pre_roll.append(pcm_bytes)

    def process_chunk(self, pcm_bytes: bytes, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        is_speech = self.is_speech(pcm_bytes)
        if not self._recording_started:
            self.add_pre_roll(pcm_bytes)
            if is_speech:
                self._recording_started = True
                self._recording_started_at = now
                self._last_speech_at = now
                self._silence_started_at = None
                self._captured.extend(b"".join(self._pre_roll))
                self._pre_roll.clear()
        else:
            self._captured.extend(pcm_bytes)
            if is_speech:
                self._last_speech_at = now
                self._silence_started_at = None
            elif self._silence_started_at is None:
                self._silence_started_at = (
                    now
                    if self._last_speech_at is None
                    else self._last_speech_at
                )
        return is_speech

    def process_audio_chunk(
        self,
        pcm_bytes: bytes,
        now: Optional[float] = None,
    ) -> VADResult:
        now = time.monotonic() if now is None else now
        before_start = self._recording_started
        is_speech = self.process_chunk(pcm_bytes, now)
        started = not before_start and self._recording_started

        speech_duration = (
            now - self._recording_started_at
            if self._recording_started
            else 0.0
        )
        timed_out = (
            self._recording_started
            and speech_duration >= self.max_recording_duration
        )
        silence_met = (
            self._silence_started_at is not None
            and now - self._silence_started_at >= self.silence_duration
        )
        ended = (
            self._recording_started
            and silence_met
            and speech_duration >= self.min_speech_duration
        )
        complete = ended or timed_out
        if complete:
            self.logger.info(
                "Command recording complete (%.2fs)",
                speech_duration,
            )
        return VADResult(
            is_speech=is_speech,
            speech_started=started,
            speech_ended=ended,
            recording_complete=complete,
            timed_out=timed_out,
        )

    def get_recorded_audio(self) -> bytes:
        return bytes(self._captured)

    def is_speech(self, pcm_bytes: bytes) -> bool:
        if len(pcm_bytes) % 2:
            pcm_bytes = pcm_bytes[:-1]
        if not pcm_bytes:
            return False

        if self.vad is not None:
            frame_size = 480
            if self.sample_rate == 8000:
                frame_size = 480
            speech_frames = 0
            total_frames = 0
            for offset in range(0, len(pcm_bytes) - frame_size + 1, frame_size):
                frame = pcm_bytes[offset:offset + frame_size]
                total_frames += 1
                try:
                    if self.vad.is_speech(frame, self.sample_rate):
                        speech_frames += 1
                except (TypeError, ValueError):
                    continue
            return total_frames > 0 and speech_frames / total_frames >= 0.5

        samples = np.frombuffer(pcm_bytes, dtype="<i2")
        if samples.size == 0:
            return False
        rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
        return rms >= 500.0
