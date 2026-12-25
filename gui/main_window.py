from __future__ import annotations

import threading
from typing import Optional
import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QThread, QRect
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QMessageBox,
    QWidget,
)

from gui.chat_panel import ChatPanel
from gui.dashboard import Dashboard
from gui.memory_panel import MemoryPanel
from gui.settings_panel import SettingsPanel
from gui.sidebar import Sidebar
from gui.status_bar import StatusBar
from gui.system_monitor_panel import SystemMonitorPanel
from gui.theme import DARK_QSS
from gui.tool_activity_panel import ToolActivityPanel
from gui.workers import AIWorker, SystemMonitorWorker
from core.audio_manager import AudioManager
from core.wake_word import WakeWordDetector


class MainWindow(QMainWindow):
    def __init__(self, services: object) -> None:
        super().__init__()
        self.services = services
        self.config = services.config
        self._ai_thread: Optional[QThread] = None
        self._ai_worker: Optional[AIWorker] = None
        self._monitor_thread: Optional[QThread] = None
        self._monitor_worker: Optional[SystemMonitorWorker] = None
        self._wake_audio: Optional[AudioManager] = None
        self._wake_detector: Optional[WakeWordDetector] = None
        self._tool_history = []

        self.setWindowTitle("ULTRON AI")
        self.resize(
            int(self.config.window_width),
            int(self.config.window_height),
        )
        self.setMinimumSize(1100, 680)

        central = QWidget()
        central.setObjectName("appRoot")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.items.currentRowChanged.connect(self._navigate)
        root.addWidget(self.sidebar)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 8)

        self.pages = QStackedWidget()
        self.dashboard = Dashboard()
        self.chat = ChatPanel()
        self.memory = MemoryPanel(services.memory_manager)
        self.system = SystemMonitorPanel()
        self.tools = ToolActivityPanel()
        self.settings = SettingsPanel(self.config)

        self.pages.addWidget(self.dashboard)
        self.pages.addWidget(self.chat)
        self.pages.addWidget(self.memory)
        self.pages.addWidget(self.system)
        self.pages.addWidget(self.tools)
        self.pages.addWidget(self.settings)
        content_layout.addWidget(self.pages)

        root.addWidget(content)
        self.setCentralWidget(central)
        self.status_bar_panel = StatusBar()
        self.setStatusBar(self.status_bar_panel)

        self.chat.send_requested.connect(self._send_message)
        self.chat.clear_requested.connect(self._clear_chat)
        self.chat.voice_requested.connect(self.toggle_wake_word)
        self.memory.add_requested.connect(self._add_memory)
        self.memory.clear_requested.connect(self._clear_memories)
        self.settings.provider_changed.connect(self._set_provider)
        self.settings.tts_provider.currentTextChanged.connect(
            self._set_tts_provider
        )
        self.settings.settings_applied.connect(self._apply_settings)

        settings_path = Path("data/gui_settings.json")
        if settings_path.is_file():
            try:
                with settings_path.open("r", encoding="utf-8") as handle:
                    saved = json.load(handle)
                if isinstance(saved, dict):
                    self._apply_settings(saved)
                    self.settings.provider.setCurrentText(saved.get("provider", "Automatic"))
                    self.settings.tts_provider.setCurrentText(
                        saved.get("tts_provider", "Automatic")
                    )
                    self.settings.memory_enabled.setChecked(
                        bool(saved.get("memory_enabled", True))
                    )
                    self.settings.auto_extract.setChecked(
                        bool(saved.get("memory_auto_extract", True))
                    )
                    self.settings.tts_enabled.setChecked(
                        bool(saved.get("tts_enabled", True))
                    )
                    self.settings.volume.setValue(
                        float(saved.get("speech_volume", 1.0))
                    )
                    self.settings.rate.setValue(
                        int(saved.get("offline_speech_rate", 165))
                    )
            except (OSError, json.JSONDecodeError, ValueError):
                pass

        self._monitor_timer = QTimer(self)
        self._monitor_timer.timeout.connect(self._refresh_system_status)
        self._monitor_timer.start(
            int(max(1.0, self.config.system_refresh_interval) * 1000)
        )
        self._refresh_system_status()
        self._refresh_provider_status()

        panel_names = {
            "dashboard": 0,
            "chat": 1,
            "memory": 2,
            "system": 3,
            "tools": 4,
            "settings": 5,
        }
        self.sidebar.items.setCurrentRow(
            panel_names.get(self.config.default_active_panel, 0)
        )
        self.setStyleSheet(DARK_QSS)

    def ensure_visible_on_screen(self, available_geometry: QRect) -> None:
        frame = self.frameGeometry()
        if not available_geometry.contains(frame):
            frame.moveCenter(available_geometry.center())
            self.move(frame.topLeft())

    def _navigate(self, index: int) -> None:
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)

    def _send_message(self, text: str) -> None:
        if self._ai_thread is not None and self._ai_thread.isRunning():
            QMessageBox.warning(
                self,
                "ULTRON",
                "A response is already being processed.",
            )
            return
        self.chat.add_message("user", text)
        self.dashboard.visualizer.set_state("THINKING")
        self.status_bar_panel.update_status(
            self._provider_name(),
            "Online" if self._network_available() else "Offline",
            "THINKING",
            self._microphone_status(),
        )

        self._ai_thread = QThread(self)
        self._ai_worker = AIWorker(self.services.brain, text)
        self._ai_worker.moveToThread(self._ai_thread)
        self._ai_thread.started.connect(self._ai_worker.run)
        self._ai_worker.finished.connect(self._ai_finished)
        self._ai_worker.failed.connect(self._ai_failed)
        self._ai_worker.finished.connect(self._ai_thread.quit)
        self._ai_worker.failed.connect(self._ai_thread.quit)
        self._ai_thread.finished.connect(self._ai_worker.deleteLater)
        self._ai_thread.start()

    def _ai_finished(self, result: object) -> None:
        if result.success:
            self.chat.add_message(
                "assistant",
                result.response,
                result.provider_used or "",
            )
            self.dashboard.voice_card.set_value(
                f"{result.provider_used or 'Unknown'} • "
                f"{'fallback' if result.fallback_used else 'direct'}"
            )
            self.dashboard.visualizer.set_state("SPEAKING")
            self.status_bar_panel.update_status(
                result.provider_used or "Unknown",
                "Online" if self._network_available() else "Offline",
                "SPEAKING",
                self._microphone_status(),
            )
            self._speak_async(result.response)
        else:
            self.chat.add_message(
                "assistant",
                result.error or "The AI provider returned an error.",
                result.provider_used or "",
            )
            self.dashboard.visualizer.set_state("ERROR")
        self._refresh_provider_status()

    def _ai_failed(self, error_name: str) -> None:
        self.chat.add_message(
            "assistant",
            f"Unable to generate a response: {error_name}",
        )
        self.dashboard.visualizer.set_state("ERROR")

    def _speak_async(self, text: str) -> None:
        if not self.config.tts_enabled:
            self.dashboard.visualizer.set_state("IDLE")
            return
        from gui.workers import TTSWorker

        thread = QThread(self)
        worker = TTSWorker(self.services.tts_manager, text)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(lambda _result: self.dashboard.visualizer.set_state("IDLE"))
        worker.failed.connect(lambda _error: self.dashboard.visualizer.set_state("ERROR"))
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.start()

    def _clear_chat(self) -> None:
        self.chat.clear()
        self.services.conversation.clear()

    def _refresh_system_status(self) -> None:
        if self._monitor_thread is not None and self._monitor_thread.isRunning():
            return
        self._monitor_thread = QThread(self)
        self._monitor_worker = SystemMonitorWorker(self.services.system_monitor)
        self._monitor_worker.moveToThread(self._monitor_thread)
        self._monitor_thread.started.connect(self._monitor_worker.run)
        self._monitor_worker.finished.connect(self.system.update_status)
        self._monitor_worker.failed.connect(
            lambda _error: self.system.cpu.set_value("Unavailable")
        )
        self._monitor_worker.finished.connect(self._monitor_thread.quit)
        self._monitor_worker.failed.connect(self._monitor_thread.quit)
        self._monitor_thread.finished.connect(self._monitor_worker.deleteLater)
        self._monitor_thread.start()

    def _refresh_provider_status(self) -> None:
        status = self.services.providers.get_status()
        provider = status.get("active") or "None"
        self.dashboard.provider_card.set_value(str(provider).capitalize())
        tts_status = self.services.tts_manager.get_status()
        self.dashboard.voice_card.set_value(
            str(tts_status.get("active", "Unknown")).capitalize()
        )
        memory_count = len(self.services.memory_manager.list_memories())
        self.dashboard.memory_card.set_value(
            f"{memory_count} stored"
            if self.services.memory_policy.enabled
            else "Disabled"
        )
        self.status_bar_panel.update_status(
            str(provider).capitalize(),
            "Online" if self._network_available() else "Offline",
            self.dashboard.visualizer.state,
            self._microphone_status(),
        )
        self.dashboard.startup_label.setText("ULTRON SYSTEMS READY")

    def _provider_name(self) -> str:
        status = self.services.providers.get_status()
        return str(status.get("active") or "Unknown").capitalize()

    def _network_available(self) -> bool:
        try:
            mode = self.services.router.select_mode()
            return bool(mode.get("internet_available"))
        except Exception:
            return False

    def _microphone_status(self) -> str:
        if self._wake_detector is not None:
            return "Listening" if getattr(self._wake_detector, "_listening", False) else "Stopped"
        return "Stopped"

    def toggle_wake_word(self) -> None:
        if self._wake_detector is not None and getattr(self._wake_detector, "_listening", False):
            self._wake_detector.stop_listening()
            if self._wake_audio:
                self._wake_audio.close()
            self._wake_detector = None
            self._wake_audio = None
            self.dashboard.visualizer.set_state("IDLE")
            self.status_bar_panel.update_status(
                self._provider_name(),
                "Online" if self._network_available() else "Offline",
                "IDLE",
                "Stopped",
            )
            return

        self._wake_audio = AudioManager(
            sample_rate=self.config.audio_sample_rate,
            channels=self.config.audio_channels,
            chunk_size=self.config.audio_chunk_size,
            device_index=self.config.microphone_device_index,
        )
        self._wake_detector = WakeWordDetector(
            audio_manager=self._wake_audio,
            threshold=self.config.wake_word_threshold,
            custom_model_path=self.config.wake_word_custom_model,
        )
        if not self._wake_detector.start_listening(
            callback=lambda: self.dashboard.visualizer.set_state("WAKE_DETECTED")
        ):
            QMessageBox.warning(
                self,
                "Microphone unavailable",
                "ULTRON could not initialize wake-word listening.",
            )
            self._wake_detector = None
            return
        self.dashboard.visualizer.set_state("LISTENING")

    def _set_provider(self, text: str) -> None:
        if text == "gemini":
            self.services.providers.set_manual_provider("gemini")
        elif text == "ollama":
            self.services.providers.set_manual_provider("ollama")
        else:
            self.services.providers.set_manual_provider(None)
        self._refresh_provider_status()

    def _set_tts_provider(self, text: str) -> None:
        if text.lower() == "edge":
            self.services.tts_manager.set_manual_provider("edge")
        elif text.lower() == "offline":
            self.services.tts_manager.set_manual_provider("offline")
        else:
            self.services.tts_manager.set_manual_provider("auto")

    def _apply_settings(self, values: dict) -> None:
        provider = str(values.get("provider", "")).lower()
        if provider == "gemini":
            self.services.providers.set_manual_provider("gemini")
        elif provider == "ollama":
            self.services.providers.set_manual_provider("ollama")
        else:
            self.services.providers.set_manual_provider(None)

        tts_provider = str(values.get("tts_provider", "")).lower()
        if tts_provider == "edge":
            self.services.tts_manager.set_manual_provider("edge")
        elif tts_provider == "offline":
            self.services.tts_manager.set_manual_provider("offline")
        else:
            self.services.tts_manager.set_manual_provider("auto")

        self.services.tts_manager.enabled = bool(values.get("tts_enabled", True))
        self.services.memory_policy.set_enabled(
            bool(values.get("memory_enabled", True))
        )
        self.services.memory_policy.set_extraction_enabled(
            bool(values.get("memory_auto_extract", True))
        )

        offline_tts = getattr(self.services.tts_manager, "offline", None)
        if offline_tts is not None:
            offline_tts.set_volume(float(values.get("speech_volume", 1.0)))
            offline_tts.set_rate(int(values.get("offline_speech_rate", 165)))

        settings_path = Path("data/gui_settings.json")
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        with settings_path.open("w", encoding="utf-8") as handle:
            json.dump(values, handle, indent=2)
        self._refresh_provider_status()

    def _add_memory(self, value: str) -> None:
        record = self.services.memory_manager.save_memory(
            "user_provided_facts",
            "gui_memory",
            value,
            source="gui explicit",
        )
        if record:
            self.memory.refresh()
            self._refresh_provider_status()

    def _clear_memories(self) -> None:
        answer = QMessageBox.question(
            self,
            "Clear long-term memory",
            "Permanently delete all stored memories?",
        )
        if answer == QMessageBox.Yes:
            self.services.memory_manager.clear_memories()
            self.memory.refresh()
            self._refresh_provider_status()

    def closeEvent(self, event) -> None:
        if self._wake_detector is not None:
            self._wake_detector.stop_listening()
        if self._wake_audio is not None:
            self._wake_audio.close()
        self._monitor_timer.stop()
        self.services.tts_manager.stop()
        if self._ai_thread is not None and self._ai_thread.isRunning():
            self._ai_thread.quit()
            self._ai_thread.wait(2000)
        if self._monitor_thread is not None and self._monitor_thread.isRunning():
            self._monitor_thread.quit()
            self._monitor_thread.wait(2000)
        event.accept()
