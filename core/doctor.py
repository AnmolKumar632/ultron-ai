from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Callable


def check(name: str, probe: Callable[[], bool], detail: str = "") -> tuple[str, str]:
    try:
        passed = bool(probe())
    except Exception as exc:
        return "FAIL", f"{name}: {type(exc).__name__}"
    if passed:
        return "PASS", f"{name}: {detail or 'available'}"
    return "WARN", f"{name}: {detail or 'unavailable'}"


def run_doctor(config: object) -> list[tuple[str, str]]:
    results = []

    results.append(check(
        "Python environment",
        lambda: sys.version_info >= (3, 11),
        f"Python {sys.version.split()[0]}",
    ))

    try:
        import dotenv, psutil, numpy, pyaudio
        import PySide6, edge_tts, pyttsx3, pygame
        dependency_detail = "all declared runtime dependencies import"
        dependencies_ok = True
    except ImportError as exc:
        dependency_detail = f"missing import: {getattr(exc, 'name', type(exc).__name__)}"
        dependencies_ok = False
    results.append(check(
        "Required dependencies",
        lambda: dependencies_ok,
        dependency_detail,
    ))

    db_parent = Path(config.memory_database_path).parent
    def database_probe() -> bool:
        db_parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(config.memory_database_path))
        connection.execute("SELECT 1")
        connection.close()
        return True
    results.append(check("Database", database_probe, str(config.memory_database_path)))

    log_parent = Path(config.log_file).parent
    def writable_probe() -> bool:
        log_parent.mkdir(parents=True, exist_ok=True)
        probe_file = log_parent / ".ultron_write_test"
        probe_file.write_text("ok", encoding="utf-8")
        probe_file.unlink(missing_ok=True)
        return True
    results.append(check("Writable directories", writable_probe, str(log_parent)))

    if config.gemini_api_key:
        results.append(("PASS", "Gemini configuration: API key configured"))
    else:
        results.append(("WARN", "Gemini configuration: API key not configured"))

    try:
        import ollama
        client = ollama.Client(host=config.ollama_base_url, timeout=3)
        response = client.list()
        models = getattr(response, "models", []) or []
        names = {
            str(getattr(model, "model", "") or getattr(model, "name", ""))
            for model in models
        }
        if config.ollama_model in names:
            results.append(("PASS", f"Ollama model: {config.ollama_model}"))
        elif names:
            results.append(("WARN", "Ollama service: running; configured model not installed"))
        else:
            results.append(("WARN", "Ollama service: running; no models found"))
    except Exception:
        results.append(("WARN", "Ollama service: unavailable"))

    try:
        import pyaudio
        pa = pyaudio.PyAudio()
        inputs = [
            pa.get_device_info_by_index(index)
            for index in range(pa.get_device_count())
            if pa.get_device_info_by_index(index).get("maxInputChannels", 0) > 0
        ]
        pa.terminate()
        results.append(("PASS" if inputs else "FAIL", f"Microphone: {len(inputs)} input device(s)"))
    except Exception as exc:
        results.append(("FAIL", f"Microphone: {type(exc).__name__}"))

    try:
        import pyttsx3
        engine = pyttsx3.init()
        voices = engine.getProperty("voices") or []
        engine.stop()
        results.append(("PASS" if voices else "WARN", f"Offline TTS: {len(voices)} voice(s)"))
    except Exception as exc:
        results.append(("WARN", f"Offline TTS: {type(exc).__name__}"))

    try:
        import pygame
        pygame.mixer.init()
        pygame.mixer.quit()
        results.append(("PASS", "Speaker playback: pygame mixer initialized"))
    except Exception as exc:
        results.append(("WARN", f"Speaker playback: {type(exc).__name__}"))

    try:
        from core.connectivity import ConnectivityChecker
        checker = ConnectivityChecker(
            timeout=config.connectivity_timeout,
            endpoints=config.connectivity_endpoints,
        )
        internet = checker.is_internet_available()
        results.append(("PASS" if internet else "WARN", "Internet: " + ("available" if internet else "unavailable")))
    except Exception as exc:
        results.append(("WARN", f"Internet: {type(exc).__name__}"))

    return results
