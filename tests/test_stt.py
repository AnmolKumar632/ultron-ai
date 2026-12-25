from types import SimpleNamespace

import core.stt as stt_module
from core.stt import SpeechToText


class FakeRouter:
    def __init__(self, mode="ONLINE"):
        self.mode = mode

    def select_mode(self):
        return {"mode": self.mode}


class FakeRecognizer:
    def __init__(self, text=None, error=None):
        self.text = text
        self.error = error

    def recognize_google(self, audio, language=None):
        if self.error:
            raise self.error
        return self.text


class FakeWhisper:
    def transcribe(self, audio, language=None):
        return [SimpleNamespace(text="offline text")], None


class AudioData:
    def __init__(self, data, sample_rate, sample_width):
        self.data = data


def test_successful_google_transcription(monkeypatch):
    monkeypatch.setattr(
        stt_module,
        "sr",
        SimpleNamespace(
            AudioData=AudioData,
            Recognizer=lambda: None,
            UnknownValueError=type("UnknownValueError", (Exception,), {}),
            RequestError=type("RequestError", (Exception,), {}),
        ),
    )
    stt = SpeechToText(
        FakeRouter("ONLINE"),
        recognizer=FakeRecognizer(text="what is my status"),
    )
    result = stt.transcribe(b"\x00\x00" * 100)
    assert result.success is True
    assert result.text == "what is my status"
    assert result.engine == "google"


def test_empty_audio():
    stt = SpeechToText(FakeRouter("OFFLINE"))
    result = stt.transcribe(b"")
    assert result.success is False
    assert result.error == "Empty recording"


def test_offline_routing(monkeypatch):
    stt = SpeechToText(FakeRouter("OFFLINE"), whisper_model_instance=FakeWhisper())
    result = stt.transcribe(b"\x00\x00" * 100)
    assert result.success is True
    assert result.text == "offline text"
    assert result.engine == "whisper"
    assert result.mode == "OFFLINE"


def test_missing_whisper_model(monkeypatch):
    monkeypatch.setattr(stt_module, "WhisperModel", None)
    stt = SpeechToText(FakeRouter("OFFLINE"))
    result = stt.transcribe(b"\x00\x00" * 100)
    assert result.success is False
    assert result.error == "Whisper model unavailable"


def test_google_request_failure_falls_back(monkeypatch):
    request_error = type("RequestError", (Exception,), {})
    sr = SimpleNamespace(
        AudioData=AudioData,
        UnknownValueError=type("UnknownValueError", (Exception,), {}),
        RequestError=request_error,
        Recognizer=lambda: None,
    )
    monkeypatch.setattr(stt_module, "sr", sr)
    stt = SpeechToText(
        FakeRouter("ONLINE"),
        recognizer=FakeRecognizer(error=request_error()),
        whisper_model_instance=FakeWhisper(),
    )
    result = stt.transcribe(b"\x00\x00" * 100)
    assert result.success is True
    assert result.engine == "whisper"
    assert result.mode == "ONLINE"
