from core.tts.audio_player import AudioPlayer


def test_audio_player_missing_pygame_is_graceful(monkeypatch):
    player = AudioPlayer(timeout_seconds=1)
    assert player.stop() is None
    assert player.close() is None


def test_overlapping_playback_prevention(monkeypatch, tmp_path):
    audio = tmp_path / "test.mp3"
    audio.write_bytes(b"audio")
    player = AudioPlayer(timeout_seconds=1)
    player._playing = True
    assert player.play(audio) is False
