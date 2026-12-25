import numpy as np

from core.audio_manager import AudioManager


class FakeStream:
    def __init__(self, chunk=b"\x00\x00"):
        self.chunk = chunk
        self.closed = False

    def read(self, size, exception_on_overflow=False):
        return self.chunk

    def is_active(self):
        return not self.closed

    def stop_stream(self):
        pass

    def close(self):
        self.closed = True


class FakePyAudio:
    def __init__(self, stream=None):
        self.stream = stream or FakeStream()
        self.opened = False
        self.terminated = False

    def open(self, **kwargs):
        self.opened = True
        return self.stream

    def terminate(self):
        self.terminated = True


def test_microphone_initialization():
    pa = FakePyAudio()
    manager = AudioManager(pyaudio_instance=pa)
    assert manager.initialize() is True
    assert pa.opened is True
    assert manager.initialized is True


def test_pcm_conversion_and_format():
    manager = AudioManager()
    samples = manager.convert_to_numpy(b"\x00\x00\xff\x7f")
    assert isinstance(samples, np.ndarray)
    assert samples.dtype == np.dtype("<i2")
    assert samples.tolist() == [0, 32767]


def test_buffer_management_and_reset():
    manager = AudioManager()
    manager.append_buffer(b"\x01\x02")
    assert manager.get_buffer() == b"\x01\x02"
    manager.reset_buffer()
    assert manager.get_buffer() == b""


def test_missing_microphone_is_graceful():
    pa = FakePyAudio()
    manager = AudioManager(pyaudio_instance=pa)
    manager.stream = None
    assert manager.read_chunk() is not None
