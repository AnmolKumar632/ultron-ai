from core.voice_activity import VoiceActivityDetector


class FakeVAD:
    def __init__(self, speech=True):
        self.speech = speech

    def is_speech(self, frame, sample_rate):
        return self.speech


def test_silence_detection():
    vad = VoiceActivityDetector(vad_instance=FakeVAD(False))
    assert vad.is_speech(b"\x00\x00" * 480) is False


def test_speech_detection():
    vad = VoiceActivityDetector(vad_instance=FakeVAD(True))
    assert vad.is_speech(b"\x00\x00" * 480) is True


def test_pre_roll_and_minimum_speech():
    vad = VoiceActivityDetector(
        min_speech_duration=0.3,
        max_recording_duration=15,
        vad_instance=FakeVAD(True),
    )
    vad.process_audio_chunk(b"\x01\x00" * 480, now=0.0)
    vad.process_audio_chunk(b"\x02\x00" * 480, now=0.1)
    assert vad._recording_started is True
    assert len(vad.get_recorded_audio()) > 0


def test_silence_stops_recording():
    vad = VoiceActivityDetector(
        silence_duration=0.3,
        min_speech_duration=0.1,
        vad_instance=FakeVAD(True),
    )
    vad.process_audio_chunk(b"\x01\x00" * 480, now=0.0)
    vad.vad.speech = False
    result = vad.process_audio_chunk(b"\x00\x00" * 480, now=0.4)
    assert result.recording_complete is True
    assert result.speech_ended is True


def test_maximum_recording_duration():
    vad = VoiceActivityDetector(
        max_recording_duration=1.0,
        vad_instance=FakeVAD(True),
    )
    vad.process_audio_chunk(b"\x01\x00" * 480, now=0.0)
    result = vad.process_audio_chunk(b"\x01\x00" * 480, now=1.0)
    assert result.recording_complete is True
    assert result.timed_out is True
