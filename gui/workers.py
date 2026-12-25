from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal, Slot


class AIWorker(QObject):
    started = Signal()
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, brain: object, text: str) -> None:
        super().__init__()
        self.brain = brain
        self.text = text

    @Slot()
    def run(self) -> None:
        self.started.emit()
        try:
            result = self.brain.process(self.text)
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(type(exc).__name__)


class SystemMonitorWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, monitor: object) -> None:
        super().__init__()
        self.monitor = monitor

    @Slot()
    def run(self) -> None:
        try:
            self.finished.emit(self.monitor.get_system_status())
        except Exception as exc:
            self.failed.emit(type(exc).__name__)


class TTSWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, tts_manager: object, text: str) -> None:
        super().__init__()
        self.tts_manager = tts_manager
        self.text = text

    @Slot()
    def run(self) -> None:
        try:
            self.finished.emit(self.tts_manager.speak(self.text))
        except Exception as exc:
            self.failed.emit(type(exc).__name__)


class MemorySearchWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, manager: object, query: str) -> None:
        super().__init__()
        self.manager = manager
        self.query = query

    @Slot()
    def run(self) -> None:
        try:
            records = self.manager.search_memories(self.query)
            self.finished.emit(records)
        except Exception as exc:
            self.failed.emit(type(exc).__name__)
