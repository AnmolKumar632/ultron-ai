from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Iterable, Optional


def approved_directories() -> dict[str, Path]:
    home = Path.home()
    return {
        "desktop": (home / "Desktop").resolve(),
        "documents": (home / "Documents").resolve(),
        "downloads": (home / "Downloads").resolve(),
        "pictures": (home / "Pictures").resolve(),
    }


def resolve_approved_path(directory: str, relative: str = "") -> Path:
    roots = approved_directories()
    root = roots.get(str(directory).strip().lower())
    if root is None:
        raise ValueError("Directory is not approved")
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError("Path escapes the approved directory") from exc
    return candidate


def list_files(directory: str, limit: int = 100) -> dict[str, object]:
    root = resolve_approved_path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"{directory} directory is unavailable")
    rows = []
    for index, path in enumerate(sorted(root.iterdir(), key=lambda item: item.name.lower())):
        if index >= max(1, min(limit, 500)):
            break
        if path.is_file():
            try:
                stat = path.stat()
                rows.append({
                    "name": path.name,
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                })
            except OSError:
                continue
    return {"directory": directory, "files": rows}


def list_folders(directory: str, limit: int = 100) -> dict[str, object]:
    root = resolve_approved_path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"{directory} directory is unavailable")
    rows = []
    for index, path in enumerate(sorted(root.iterdir(), key=lambda item: item.name.lower())):
        if index >= max(1, min(limit, 500)):
            break
        if path.is_dir():
            rows.append({"name": path.name})
    return {"directory": directory, "folders": rows}


def find_files(directory: str, filename: str, limit: int = 100) -> dict[str, object]:
    root = resolve_approved_path(directory)
    needle = str(filename).strip().lower()
    if not needle:
        raise ValueError("Filename is required")
    matches = []
    try:
        for path in root.iterdir():
            if path.is_file() and needle in path.name.lower():
                matches.append({"name": path.name, "path": str(path)})
                if len(matches) >= max(1, min(limit, 500)):
                    break
    except OSError as exc:
        raise RuntimeError("Could not inspect the approved directory") from exc
    return {"directory": directory, "matches": matches}


def get_file_metadata(directory: str, relative_path: str) -> dict[str, object]:
    path = resolve_approved_path(directory, relative_path)
    if not path.is_file():
        raise FileNotFoundError("File not found")
    stat = path.stat()
    return {
        "name": path.name,
        "size": stat.st_size,
        "modified": stat.st_mtime,
    }


def file_exists(directory: str, relative_path: str) -> dict[str, object]:
    path = resolve_approved_path(directory, relative_path)
    return {"exists": path.exists(), "name": path.name}


def open_folder(directory: str) -> dict[str, object]:
    root = resolve_approved_path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"{directory} directory is unavailable")
    if os.name == "nt":
        subprocess.Popen(["explorer.exe", str(root)], shell=False)
    else:
        subprocess.Popen(["xdg-open", str(root)], shell=False)
    return {"success": True, "directory": str(root)}
