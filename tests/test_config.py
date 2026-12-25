from pathlib import Path

import pytest

import config


ENV_KEYS = [
    "APP_NAME", "APP_VERSION", "GEMINI_API_KEY", "OLLAMA_MODEL",
    "WAKE_WORD_THRESHOLD", "WHISPER_MODEL", "AUDIO_SAMPLE_RATE",
    "AUDIO_CHUNK_SIZE", "AUDIO_CHANNELS", "WHISPER_DEVICE",
    "WHISPER_COMPUTE_TYPE", "STT_LANGUAGE", "WHISPER_EAGER",
    "ONLINE_STT_ENABLED", "WAKE_WORD_CUSTOM_MODEL", "SILENCE_DURATION",
    "MIN_SPEECH_DURATION", "MAX_RECORDING_DURATION",
    "MICROPHONE_DEVICE_INDEX", "CONNECTIVITY_TIMEOUT",
    "CONNECTIVITY_ENDPOINTS", "LOG_LEVEL", "LOG_FILE", "MEMORY_ENABLED",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_default_configuration():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.app_name == "ULTRON AI"
    assert value.app_version == "1.0.0"
    assert value.ollama_model == "llama3:latest"
    assert value.wake_word_threshold == 0.5
    assert value.audio_sample_rate == 16000


def test_environment_variable_loading(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Test Ultron")
    monkeypatch.setenv("AUDIO_SAMPLE_RATE", "48000")
    monkeypatch.setenv("MEMORY_ENABLED", "false")
    value = config.load_config(env_file=Path("missing.env"))
    assert value.app_name == "Test Ultron"
    assert value.audio_sample_rate == 48000
    assert value.memory_enabled is False


def test_invalid_threshold(monkeypatch):
    monkeypatch.setenv("WAKE_WORD_THRESHOLD", "1.5")
    with pytest.raises(config.ConfigError, match="between 0.0 and 1.0"):
        config.load_config(env_file=Path("missing.env"))


def test_missing_optional_api_key():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.gemini_api_key is None


def test_phase_three_defaults():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.gemini_model == "gemini-3.5-flash-lite"
    assert value.ollama_model == "llama3:latest"
    assert value.provider_preference == "auto"
    assert value.max_conversation_history == 20


def test_phase_five_memory_defaults():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.memory_enabled is True
    assert value.memory_auto_extract is True
    assert value.memory_retrieval_enabled is True
    assert value.max_retrieved_memories == 5


def test_phase_six_tts_defaults():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.tts_enabled is True
    assert value.tts_preferred_provider == "auto"
    assert value.edge_tts_voice == "en-US-ChristopherNeural"
    assert value.offline_speech_rate == 165


def test_phase_seven_gui_defaults():
    value = config.load_config(env_file=Path("missing.env"))
    assert value.gui_enabled is True
    assert value.window_width >= 1366
    assert value.window_height >= 768
    assert value.theme == "dark"
