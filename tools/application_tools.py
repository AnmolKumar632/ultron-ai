from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path
from typing import Optional


DEFAULT_ALLOWLIST = {
    "chrome": ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "chrome"],
    "notepad": ["C:\\Windows\\System32\\notepad.exe", "notepad"],
    "calculator": ["C:\\Windows\\System32\\calc.exe", "calc"],
    "explorer": ["C:\\Windows\\explorer.exe", "explorer"],
    "task manager": ["C:\\Windows\\System32\\Taskmgr.exe", "taskmgr"],
    "command prompt": ["C:\\Windows\\System32\\cmd.exe", "cmd"],
    "vscode": ["code"],
}


def _load_allowlist(path: Optional[Path]) -> dict[str, list[str]]:
    if path is not None and path.is_file():
        with path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, dict):
            raise ValueError("Application allowlist must contain a JSON object")
        return {
            str(name).strip().lower(): [str(item) for item in values]
            for name, values in loaded.items()
            if isinstance(values, list)
        }
    return DEFAULT_ALLOWLIST


def launch_application(
    application: str,
    allowlist_path: Optional[Path] = None,
) -> dict[str, object]:
    name = application.strip().lower()
    if not name:
        raise ValueError("Application name is required")
    allowlist = _load_allowlist(allowlist_path)
    candidates = allowlist.get(name)
    if not candidates:
        raise ValueError(f"Application '{application}' is not allowlisted")
    if platform.system().lower() != "windows":
        candidates = [candidate for candidate in candidates if not candidate.startswith("C:\\")]
    if not candidates:
        raise ValueError(f"Application '{application}' is unavailable on this operating system")
    last_error: Optional[Exception] = None
    for candidate in candidates:
        try:
            process = subprocess.Popen([candidate], shell=False)
            return {
                "success": True,
                "application": name,
                "pid": process.pid,
                "message": f"{application} launch request accepted",
            }
        except (FileNotFoundError, PermissionError, OSError) as exc:
            last_error = exc
    raise RuntimeError(
        f"Could not launch allowlisted application '{application}'"
    ) from last_error
