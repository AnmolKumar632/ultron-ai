import core.doctor as doctor_module


def test_doctor_runs_without_crashing(tmp_path, monkeypatch):
    from types import SimpleNamespace

    config = SimpleNamespace(
        memory_database_path=tmp_path / "memory.db",
        log_file=tmp_path / "ultron.log",
        gemini_api_key=None,
        ollama_base_url="http://localhost:11434",
        ollama_model="llama3:latest",
        connectivity_timeout=1,
        connectivity_endpoints=("https://www.google.com",),
    )
    monkeypatch.setattr(
        doctor_module,
        "sqlite3",
        doctor_module.sqlite3,
    )
    results = doctor_module.run_doctor(config)
    assert isinstance(results, list)
    assert any(status in {"PASS", "WARN", "FAIL"} for status, _ in results)
