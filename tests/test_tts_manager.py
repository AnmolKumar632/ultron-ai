from core.tts.base_tts import TTSResult
from core.tts.tts_manager import TTSManager


class FakeTTS:
    def __init__(self, success=True):
        self.success = success

    def is_available(self):
        return True

    def speak(self, text):
        if self.success:
            return TTSResult(True, "fake")
        return TTSResult(False, "fake", error="failed")

    def stop(self):
        pass

    def close(self):
        pass


def test_automatic_fallback():
    manager = TTSManager(
        edge=FakeTTS(False),
        offline=FakeTTS(True),
        preferred_provider="auto",
        auto_fallback=True,
    )
    result = manager.speak("Hello")
    assert result.success is True


def test_manual_offline_provider():
    manager = TTSManager(
        edge=FakeTTS(True),
        offline=FakeTTS(True),
        preferred_provider="offline",
    )
    result = manager.speak("Hello")
    assert result.success is True


def test_empty_and_both_failure():
    manager = TTSManager(
        edge=FakeTTS(False),
        offline=FakeTTS(False),
        preferred_provider="auto",
    )
    assert manager.speak("").error == "Empty text"
    assert manager.speak("Hello").success is False
