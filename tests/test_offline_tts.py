import core.tts.offline_tts_engine as offline_module
from core.tts.offline_tts_engine import OfflineTTSEngine


class FakeEngine:
    def __init__(self):
        self.spoken = []
        self.stopped = False

    def setProperty(self, name, value):
        setattr(self, name, value)

    def getProperty(self, name):
        return []

    def say(self, text):
        self.spoken.append(text)

    def runAndWait(self):
        pass

    def stop(self):
        self.stopped = True


def test_offline_tts_mocked(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(
        offline_module,
        "pyttsx3",
        type("FakePyttsx3", (), {"init": lambda: fake}),
    )
    engine = OfflineTTSEngine(rate=165)
    assert engine.is_available() is True
    result = engine.speak("Hello ULTRON")
    assert result.success is True
    assert fake.spoken == ["Hello ULTRON"]


def test_offline_tts_empty_text():
    engine = OfflineTTSEngine()
    result = engine.speak("")
    assert result.success is False
