"""Voice pipeline state machine."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from core.logger import get_logger


class VoiceState(str, Enum):
    IDLE = "IDLE"
    LISTENING_FOR_WAKE_WORD = "LISTENING_FOR_WAKE_WORD"
    WAKE_WORD_DETECTED = "WAKE_WORD_DETECTED"
    RECORDING_COMMAND = "RECORDING_COMMAND"
    PROCESSING_AUDIO = "PROCESSING_AUDIO"
    TRANSCRIBING = "TRANSCRIBING"
    THINKING = "THINKING"
    EXECUTING_TOOL = "EXECUTING_TOOL"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    ERROR = "ERROR"
    STOPPED = "STOPPED"


class VoiceStateMachine:
    ALLOWED = {
        VoiceState.IDLE: {
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.STOPPED,
            VoiceState.ERROR,
        },
        VoiceState.LISTENING_FOR_WAKE_WORD: {
            VoiceState.WAKE_WORD_DETECTED,
            VoiceState.STOPPED,
            VoiceState.ERROR,
        },
        VoiceState.WAKE_WORD_DETECTED: {
            VoiceState.RECORDING_COMMAND,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.ERROR,
        },
        VoiceState.RECORDING_COMMAND: {
            VoiceState.PROCESSING_AUDIO,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.ERROR,
            VoiceState.STOPPED,
        },
        VoiceState.PROCESSING_AUDIO: {
            VoiceState.TRANSCRIBING,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.ERROR,
        },
        VoiceState.TRANSCRIBING: {
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.THINKING,
            VoiceState.SPEAKING,
            VoiceState.ERROR,
            VoiceState.STOPPED,
        },
        VoiceState.THINKING: {
            VoiceState.EXECUTING_TOOL,
            VoiceState.SPEAKING,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.ERROR,
        },
        VoiceState.EXECUTING_TOOL: {
            VoiceState.SPEAKING,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.ERROR,
        },
        VoiceState.SPEAKING: {
            VoiceState.INTERRUPTED,
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.STOPPED,
            VoiceState.ERROR,
        },
        VoiceState.INTERRUPTED: {
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.STOPPED,
        },
        VoiceState.ERROR: {
            VoiceState.LISTENING_FOR_WAKE_WORD,
            VoiceState.STOPPED,
            VoiceState.IDLE,
        },
        VoiceState.STOPPED: set(),
    }

    def __init__(
        self,
        initial: VoiceState = VoiceState.IDLE,
        logger: Optional[object] = None,
    ) -> None:
        self.state = initial
        self.logger = logger or get_logger("ultron.voice_state")

    def transition(self, new_state: VoiceState) -> bool:
        if new_state not in self.ALLOWED[self.state]:
            self.logger.warning(
                "Invalid voice state transition: %s -> %s",
                self.state.value,
                new_state.value,
            )
            return False
        old = self.state
        self.state = new_state
        self.logger.info(
            "Voice state transition: %s -> %s",
            old.value,
            new_state.value,
        )
        return True
