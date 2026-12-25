"""Central configuration for ULTRON AI."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


class ConfigError(ValueError):
    """Raised when configuration is missing or invalid."""


@dataclass(frozen=True)
class AppConfig:
    app_name: str
    app_version: str
    gemini_api_key: Optional[str]
    gemini_model: str
    ollama_model: str
    ollama_base_url: str
    provider_preference: str
    provider_health_check_interval: float
    model_request_timeout: float
    max_conversation_history: int
    fallback_enabled: bool
    response_length_preference: str
    application_allowlist_path: Path
    approved_file_directories: tuple[str, ...]
    max_web_search_results: int
    tool_execution_timeout: float
    max_tool_call_iterations: int
    application_launch_confirmation: bool
    browser_url_validation: bool
    file_listing_limit: int
    memory_auto_extract: bool
    memory_retrieval_enabled: bool
    max_retrieved_memories: int
    max_recent_conversation_messages: int
    memory_ranking_weights: tuple[float, float, float, float]
    memory_database_path: Path
    default_memory_importance: float
    memory_retention_days: int
    tts_enabled: bool
    tts_preferred_provider: str
    tts_auto_fallback: bool
    edge_tts_voice: str
    edge_tts_rate: str
    edge_tts_pitch: str
    offline_speech_rate: int
    offline_voice_id: str
    speech_volume: float
    tts_temp_directory: Path
    playback_timeout: float
    interruption_enabled: bool
    startup_sound_enabled: bool
    wake_sound_enabled: bool
    speech_output_language: str
    wake_word_threshold: float
    wake_word_custom_model: Path
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    stt_language: str
    whisper_eager: bool
    online_stt_enabled: bool
    audio_sample_rate: int
    audio_channels: int
    audio_chunk_size: int
    silence_duration: float
    min_speech_duration: float
    max_recording_duration: float
    microphone_device_index: Optional[int]
    connectivity_timeout: float
    connectivity_endpoints: tuple[str, ...]
    log_level: str
    log_file: Path
    memory_enabled: bool
    gui_enabled: bool
    window_width: int
    window_height: int
    theme: str
    accent_color: str
    sidebar_collapsed: bool
    system_refresh_interval: float
    animations_enabled: bool
    default_active_panel: str


def _get_float(name: str, default: float, minimum: float, maximum: float) -> float:
    raw = os.getenv(name, str(default))
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc
    if not minimum <= value <= maximum:
        raise ConfigError(f"{name} must be between {minimum} and {maximum}, got {value}")
    return value


def _get_positive_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc
    if value <= 0:
        raise ConfigError(f"{name} must be greater than zero, got {value}")
    return value


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, str(default)).strip().lower()
    if raw not in {"true", "false", "1", "0", "yes", "no", "on", "off"}:
        raise ConfigError(f"{name} must be a boolean, got {raw!r}")
    return raw in {"true", "1", "yes", "on"}


def _get_optional_int(name: str) -> Optional[int]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc
    if value < 0:
        raise ConfigError(f"{name} must be zero or greater, got {value}")
    return value


def load_config(env_file: Optional[Path] = None) -> AppConfig:
    """Load and validate application configuration."""
    project_root = Path(__file__).resolve().parent
    if getattr(sys, "frozen", False):
        project_root = Path(sys.executable).resolve().parent
        try:
            from platformdirs import user_data_dir

            user_data = Path(user_data_dir("ULTRON AI", "ULTRON"))
        except Exception:
            user_data = Path.home() / "AppData" / "Roaming" / "ULTRON AI"
        user_data.mkdir(parents=True, exist_ok=True)
    else:
        user_data = project_root
    selected_env_file = env_file if env_file is not None else project_root / ".env"
    if selected_env_file.exists():
        load_dotenv(selected_env_file, override=False)

    app_name = os.getenv("APP_NAME", "ULTRON AI").strip()
    app_version = os.getenv("APP_VERSION", "1.0.0").strip()
    if not app_name:
        raise ConfigError("APP_NAME cannot be empty")
    if not app_version:
        raise ConfigError("APP_VERSION cannot be empty")

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if log_level not in valid_levels:
        raise ConfigError(
            f"LOG_LEVEL must be one of {', '.join(sorted(valid_levels))}, got {log_level}"
        )

    default_log_file = (
        str(user_data / "logs" / "ultron.log")
        if getattr(sys, "frozen", False)
        else "logs/ultron.log"
    )
    log_file_value = os.getenv("LOG_FILE", default_log_file).strip()
    if not log_file_value:
        raise ConfigError("LOG_FILE cannot be empty")
    log_file = Path(log_file_value)
    if not log_file.is_absolute():
        log_file = project_root / log_file

    endpoints_raw = os.getenv(
        "CONNECTIVITY_ENDPOINTS",
        "https://www.google.com,https://www.cloudflare.com",
    )
    endpoints = tuple(endpoint.strip() for endpoint in endpoints_raw.split(",") if endpoint.strip())
    if not endpoints:
        raise ConfigError("CONNECTIVITY_ENDPOINTS must contain at least one HTTPS URL")
    for endpoint in endpoints:
        if not endpoint.startswith("https://"):
            raise ConfigError(
                f"Connectivity endpoint must use HTTPS, got {endpoint!r}"
            )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip() or None
    project_root = Path(__file__).resolve().parent
    custom_model = Path(
        os.getenv("WAKE_WORD_CUSTOM_MODEL", "models/ultron.onnx").strip()
        or "models/ultron.onnx"
    )
    if not custom_model.is_absolute():
        custom_model = project_root / custom_model

    whisper_device = os.getenv("WHISPER_DEVICE", "cpu").strip().lower()
    if whisper_device not in {"cpu", "cuda", "auto"}:
        raise ConfigError("WHISPER_DEVICE must be one of: cpu, cuda, auto")
    whisper_compute_type = os.getenv(
        "WHISPER_COMPUTE_TYPE", "int8"
    ).strip().lower()
    if not whisper_compute_type:
        raise ConfigError("WHISPER_COMPUTE_TYPE cannot be empty")

    provider_preference = os.getenv(
        "PROVIDER_PREFERENCE", "auto"
    ).strip().lower()
    if provider_preference not in {"gemini", "ollama", "auto"}:
        raise ConfigError("PROVIDER_PREFERENCE must be one of: gemini, ollama, auto")

    ollama_base_url = os.getenv(
        "OLLAMA_BASE_URL", "http://localhost:11434"
    ).strip().rstrip("/")
    if not ollama_base_url.startswith(("http://", "https://")):
        raise ConfigError("OLLAMA_BASE_URL must use HTTP or HTTPS")

    response_length_preference = os.getenv(
        "RESPONSE_LENGTH_PREFERENCE", "concise"
    ).strip().lower()
    if response_length_preference not in {"concise", "balanced", "detailed"}:
        raise ConfigError(
            "RESPONSE_LENGTH_PREFERENCE must be one of: concise, balanced, detailed"
        )

    allowlist_path = Path(
        os.getenv("APPLICATION_ALLOWLIST_PATH", "config/application_allowlist.json").strip()
        or "config/application_allowlist.json"
    )
    if not allowlist_path.is_absolute():
        allowlist_path = project_root / allowlist_path

    approved_dirs = tuple(
        item.strip().lower()
        for item in os.getenv(
            "APPROVED_FILE_DIRECTORIES",
            "desktop,documents,downloads,pictures",
        ).split(",")
        if item.strip()
    )

    default_memory_path = (
        str(user_data / "data" / "memory.db")
        if getattr(sys, "frozen", False)
        else "data/memory.db"
    )
    memory_db_path = Path(
        os.getenv("MEMORY_DATABASE_PATH", default_memory_path).strip()
        or default_memory_path
    )
    if not memory_db_path.is_absolute():
        memory_db_path = project_root / memory_db_path

    weight_values = tuple(
        max(0.0, float(item.strip()))
        for item in os.getenv(
            "MEMORY_RANKING_WEIGHTS",
            "0.45,0.25,0.15,0.15",
        ).split(",")
        if item.strip()
    )
    if len(weight_values) != 4:
        raise ConfigError("MEMORY_RANKING_WEIGHTS must contain four comma-separated numbers")

    default_tts_directory = (
        str(user_data / "data" / "tts")
        if getattr(sys, "frozen", False)
        else "data/tts"
    )
    tts_temp_directory = Path(
        os.getenv("TTS_TEMP_DIRECTORY", default_tts_directory).strip()
        or default_tts_directory
    )
    if not tts_temp_directory.is_absolute():
        tts_temp_directory = project_root / tts_temp_directory

    default_panel = os.getenv("DEFAULT_ACTIVE_PANEL", "dashboard").strip().lower()
    if default_panel not in {"dashboard", "chat", "memory", "system", "tools", "settings"}:
        default_panel = "dashboard"

    tts_provider = os.getenv(
        "TTS_PREFERRED_PROVIDER", "auto"
    ).strip().lower()
    if tts_provider not in {"auto", "edge", "offline"}:
        raise ConfigError("TTS_PREFERRED_PROVIDER must be one of: auto, edge, offline")

    return AppConfig(
        app_name=app_name,
        app_version=app_version,
        gemini_api_key=gemini_key,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        or "gemini-3.5-flash-lite",
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3:latest").strip(),
        ollama_base_url=ollama_base_url,
        provider_preference=provider_preference,
        provider_health_check_interval=_get_float(
            "PROVIDER_HEALTH_CHECK_INTERVAL", 30.0, 1.0, 3600.0
        ),
        model_request_timeout=_get_float(
            "MODEL_REQUEST_TIMEOUT", 30.0, 1.0, 300.0
        ),
        max_conversation_history=_get_positive_int(
            "MAX_CONVERSATION_HISTORY", 20
        ),
        fallback_enabled=_get_bool("FALLBACK_ENABLED", True),
        response_length_preference=response_length_preference,
        application_allowlist_path=allowlist_path,
        approved_file_directories=approved_dirs,
        max_web_search_results=_get_positive_int("MAX_WEB_SEARCH_RESULTS", 5),
        tool_execution_timeout=_get_float(
            "TOOL_EXECUTION_TIMEOUT", 30.0, 1.0, 300.0
        ),
        max_tool_call_iterations=_get_positive_int(
            "MAX_TOOL_CALL_ITERATIONS", 4
        ),
        application_launch_confirmation=_get_bool(
            "APPLICATION_LAUNCH_CONFIRMATION", True
        ),
        browser_url_validation=_get_bool("BROWSER_URL_VALIDATION", True),
        file_listing_limit=_get_positive_int("FILE_LISTING_LIMIT", 100),
        memory_auto_extract=_get_bool("MEMORY_AUTO_EXTRACT", True),
        memory_retrieval_enabled=_get_bool("MEMORY_RETRIEVAL_ENABLED", True),
        max_retrieved_memories=_get_positive_int("MAX_RETRIEVED_MEMORIES", 5),
        max_recent_conversation_messages=_get_positive_int(
            "MAX_RECENT_CONVERSATION_MESSAGES", 20
        ),
        memory_ranking_weights=weight_values,
        memory_database_path=memory_db_path,
        default_memory_importance=_get_float(
            "DEFAULT_MEMORY_IMPORTANCE", 0.7, 0.0, 1.0
        ),
        memory_retention_days=_get_positive_int("MEMORY_RETENTION_DAYS", 365),
        gui_enabled=_get_bool("GUI_ENABLED", True),
        window_width=_get_positive_int("WINDOW_WIDTH", 1366),
        window_height=_get_positive_int("WINDOW_HEIGHT", 768),
        theme=os.getenv("THEME", "dark").strip().lower(),
        accent_color=os.getenv("ACCENT_COLOR", "#E50914").strip(),
        sidebar_collapsed=_get_bool("SIDEBAR_COLLAPSED", False),
        system_refresh_interval=_get_float(
            "SYSTEM_REFRESH_INTERVAL", 5.0, 1.0, 300.0
        ),
        animations_enabled=_get_bool("ANIMATIONS_ENABLED", True),
        default_active_panel=default_panel,
        tts_enabled=_get_bool("TTS_ENABLED", True),
        tts_preferred_provider=tts_provider,
        tts_auto_fallback=_get_bool("TTS_AUTO_FALLBACK", True),
        edge_tts_voice=os.getenv(
            "EDGE_TTS_VOICE", "en-US-ChristopherNeural"
        ).strip() or "en-US-ChristopherNeural",
        edge_tts_rate=os.getenv("EDGE_TTS_RATE", "-5%").strip() or "-5%",
        edge_tts_pitch=os.getenv("EDGE_TTS_PITCH", "-8Hz").strip() or "-8Hz",
        offline_speech_rate=_get_positive_int("OFFLINE_SPEECH_RATE", 165),
        offline_voice_id=os.getenv("OFFLINE_VOICE_ID", "").strip(),
        speech_volume=_get_float("SPEECH_VOLUME", 1.0, 0.0, 1.0),
        tts_temp_directory=tts_temp_directory,
        playback_timeout=_get_float("PLAYBACK_TIMEOUT", 120.0, 1.0, 600.0),
        interruption_enabled=_get_bool("INTERRUPTION_ENABLED", True),
        startup_sound_enabled=_get_bool("STARTUP_SOUND_ENABLED", False),
        wake_sound_enabled=_get_bool("WAKE_SOUND_ENABLED", False),
        speech_output_language=os.getenv(
            "SPEECH_OUTPUT_LANGUAGE", "en-US"
        ).strip() or "en-US",
        wake_word_threshold=_get_float(
            "WAKE_WORD_THRESHOLD", 0.5, 0.0, 1.0
        ),
        wake_word_custom_model=custom_model,
        whisper_model=os.getenv("WHISPER_MODEL", "base.en").strip(),
        whisper_device=whisper_device,
        whisper_compute_type=whisper_compute_type,
        stt_language=os.getenv("STT_LANGUAGE", "en-US").strip() or "en-US",
        whisper_eager=_get_bool("WHISPER_EAGER", False),
        online_stt_enabled=_get_bool("ONLINE_STT_ENABLED", True),
        audio_sample_rate=_get_positive_int("AUDIO_SAMPLE_RATE", 16000),
        audio_channels=_get_positive_int("AUDIO_CHANNELS", 1),
        audio_chunk_size=_get_positive_int("AUDIO_CHUNK_SIZE", 1280),
        silence_duration=_get_float("SILENCE_DURATION", 1.5, 0.1, 30.0),
        min_speech_duration=_get_float(
            "MIN_SPEECH_DURATION", 0.3, 0.05, 30.0
        ),
        max_recording_duration=_get_float(
            "MAX_RECORDING_DURATION", 15.0, 1.0, 300.0
        ),
        microphone_device_index=_get_optional_int("MICROPHONE_DEVICE_INDEX"),
        connectivity_timeout=_get_float(
            "CONNECTIVITY_TIMEOUT", 3.0, 0.1, 60.0
        ),
        connectivity_endpoints=endpoints,
        log_level=log_level,
        log_file=log_file,
        memory_enabled=_get_bool("MEMORY_ENABLED", True),
    )
