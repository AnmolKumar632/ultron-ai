$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

& ".\venv311\Scripts\python.exe" scripts\clean_build.py
& ".\venv311\Scripts\python.exe" -m PyInstaller --noconfirm --clean ultron_ai.spec

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

Write-Host "ULTRON AI build completed in dist\ULTRON AI"
