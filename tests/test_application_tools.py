import json
from pathlib import Path

import tools.application_tools as app_module


def test_application_allowlist(monkeypatch, tmp_path):
    allowlist = tmp_path / "allowlist.json"
    allowlist.write_text(
        json.dumps({"fakeapp": ["fake-executable"]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(app_module.subprocess, "Popen", lambda argv, shell=False: type(
        "Process",
        (),
        {"pid": 123},
    )())
    result = app_module.launch_application("fakeapp", allowlist)
    assert result["success"] is True
    assert result["pid"] == 123


def test_application_launch_rejects_unknown():
    try:
        app_module.launch_application("unknown-app", Path("missing.json"))
    except ValueError as exc:
        assert "not allowlisted" in str(exc)
    else:
        raise AssertionError("Unknown application should be rejected")
