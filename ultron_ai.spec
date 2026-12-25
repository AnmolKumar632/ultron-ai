
# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all
from pathlib import Path

block_cipher = None

# Project root
project_dir = Path.cwd()

# Application data files
datas = [
    (str(project_dir / "config" / "application_allowlist.json"), "config"),
    (str(project_dir / ".env.example"), "."),
    (str(project_dir / "README.md"), "."),
]

# Native binaries and hidden imports
binaries = []
hiddenimports = []

# Collect dependencies that may require additional resources.
# PySide6 is intentionally excluded: PyInstaller's Qt hooks
# should handle its normal Qt dependencies.
packages = [
    "edge_tts",
    "pyttsx3",
    "pygame",
    "openwakeword",
    "faster_whisper",
    "speech_recognition",
    "google.genai",
    "ollama",
    "ddgs",
]

for package in packages:
    try:
        package_datas, package_binaries, package_hidden = collect_all(package)

        datas.extend(package_datas)
        binaries.extend(package_binaries)
        hiddenimports.extend(package_hidden)

        print(f"[ULTRON BUILD] Collected: {package}")

    except Exception as error:
        raise RuntimeError(
            f"Failed to collect package '{package}': {error}"
        ) from error


# Application analysis
a = Analysis(
    ["main.py"],
    pathex=[str(project_dir)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)


# Python archive
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher,
)


# Executable
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ULTRON AI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)


# One-directory distribution
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="ULTRON AI",
)
