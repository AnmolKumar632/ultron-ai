from pathlib import Path

from core.wake_word import WakeWordDetector


class FakeAudio:
    def convert_to_numpy(self, data):
        return data

    def reset_buffer(self):
        pass


class FakeModel:
    def __init__(self, score=0.8):
        self.score = score
        self.reset_count = 0

    def predict(self, samples):
        return {"hey_jarvis": self.score}

    def reset(self):
        self.reset_count += 1


def test_built_in_model_selection():
    model = FakeModel()
    detector = WakeWordDetector(
        FakeAudio(), custom_model_path=Path("missing.onnx"),
        model_factory=lambda **kwargs: model,
    )
    assert detector.load_model() is True
    assert detector.model_name == "hey_jarvis"
    assert detector.custom_model_loaded is False


def test_custom_model_selection(tmp_path):
    custom = tmp_path / "ultron.onnx"
    custom.write_bytes(b"onnx")
    model = FakeModel()
    detector = WakeWordDetector(
        FakeAudio(), custom_model_path=custom,
        model_factory=lambda **kwargs: model,
    )
    assert detector.load_model() is True
    assert detector.model_name == "ultron"
    assert detector.custom_model_loaded is True


def test_missing_custom_model_falls_back(tmp_path):
    model = FakeModel()
    detector = WakeWordDetector(
        FakeAudio(), custom_model_path=tmp_path / "missing.onnx",
        model_factory=lambda **kwargs: model,
    )
    assert detector.load_model() is True
    assert detector.model_name == "hey_jarvis"


def test_confidence_threshold():
    detector = WakeWordDetector(FakeAudio(), threshold=0.7)
    detector.model = FakeModel(score=0.69)
    assert detector.detect_wake_word(b"\x00\x00") is False
    detector.model = FakeModel(score=0.8)
    assert detector.detect_wake_word(b"\x00\x00") is True


def test_duplicate_activation_prevention():
    detector = WakeWordDetector(FakeAudio(), threshold=0.5)
    detector.model = FakeModel(score=0.9)
    assert detector.detect_wake_word(b"\x00\x00") is True
    assert detector.detect_wake_word(b"\x00\x00") is False


def test_buffer_reset():
    model = FakeModel()
    detector = WakeWordDetector(FakeAudio(), model_factory=lambda **kwargs: model)
    detector.model = model
    detector._detected = True
    detector.reset_audio_buffer()
    assert detector._detected is False
    assert model.reset_count == 1
