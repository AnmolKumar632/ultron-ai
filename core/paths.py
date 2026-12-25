from __future__ import annotations

from pathlib import Path

try:
    from platformdirs import user_data_dir
except ImportError:
    user_data_dir = None


def application_data_directory(app_name: str = "ULTRON AI") -> Path:
    if user_data_dir is not None:
        return Path(user_data_dir(app_name, "ULTRON"))
    return Path.home() / "AppData" / "Roaming" / app_name


def resolve_writable_data_path(
    configured_path: str | Path,
    app_name: str = "ULTRON AI",
) -> Path:
    path = Path(configured_path)
    if path.is_absolute():
        return path
    return application_data_directory(app_name) / path
