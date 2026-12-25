from pathlib import Path

import core.tts.edge_tts_engine as edge_module
from core.tts.edge_tts_engine import EdgeTTSEngine
from core.tts.audio_player import AudioPlayer


class FakePlayer:
    def __init__(self, success=True):
        self.success = success
        self.played = []

    def play(self, path):
        self.played.append(path)
        return self.success

    def stop(self):
        pass

    def close(self):
        pass


def test_edge_empty_text(tmp_path):
    engine = EdgeTTSEngine(tmp_path, player=FakePlayer())
    result = engine.speak("")
    assert result.success is False
    assert "Empty" in result.error


def test_edge_generation_and_playback(tmp_path, monkeypatch):
    engine = EdgeTTSEngine(tmp_path, player=FakePlayer(True))
    monkeypatch.setattr(engine, "_generate", lambda text, path: path.write_bytes(b"audio"))
    result = engine.speak("Hello")
    assert result.success is True
    assert result.provider == "edge"
