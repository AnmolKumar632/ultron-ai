import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor

from gui.main_window import MainWindow


class FakeManager:
    def list_memories(self):
        return []


class FakeProviders:
    def get_status(self):
        return {"active": "gemini", "gemini_available": True, "ollama_available": False}

    def set_manual_provider(self, provider):
        return True


class FakeRouter:
    def select_mode(self):
        return {"mode": "ONLINE", "internet_available": True}


class FakeMonitor:
    def get_system_status(self):
        return {
            "cpu_percent": 10.0,
            "ram": {"percent": 20.0, "available_gib": 4.0},
            "disk": {"percent": 30.0, "free_gib": 100.0},
            "battery": {"available": False},
            "operating_system": {"system": "Windows", "release": "11"},
        }


class FakeMemoryPolicy:
    enabled = True


class FakeTTS:
    def get_status(self):
        return {"active": "offline", "edge_available": False, "offline_available": True}

    def set_manual_provider(self, provider):
        return True

    def stop(self):
        pass


def test_main_window_construction(qtbot):
    config = SimpleNamespace(
        window_width=1366,
        window_height=768,
        default_active_panel="dashboard",
        system_refresh_interval=5,
        audio_sample_rate=16000,
        audio_channels=1,
        audio_chunk_size=1280,
        microphone_device_index=None,
        wake_word_threshold=0.5,
        wake_word_custom_model=SimpleNamespace(),
        memory_enabled=True,
        memory_auto_extract=True,
        tts_enabled=False,
    )
    services = SimpleNamespace(
        config=config,
        memory_manager=FakeManager(),
        providers=FakeProviders(),
        router=FakeRouter(),
        system_monitor=FakeMonitor(),
        memory_policy=FakeMemoryPolicy(),
        tts_manager=FakeTTS(),
        conversation=SimpleNamespace(clear=lambda: None),
        brain=SimpleNamespace(),
    )
    window = MainWindow(services)
    qtbot.addWidget(window)
    window.show()
    assert window.windowTitle() == "ULTRON AI"
    assert window.pages.count() == 6
    qtbot.wait(50)
    card_image = window.dashboard.provider_card.grab().toImage()
    assert card_image.pixelColor(
        card_image.width() - 10,
        card_image.height() // 2,
    ) == QColor("#151515")
    assert window.dashboard.provider_card.maximumHeight() == 150
    window.move(-31711, -31973)
    window.ensure_visible_on_screen(QRect(0, 0, 1920, 1080))
    assert QRect(0, 0, 1920, 1080).contains(window.frameGeometry())
