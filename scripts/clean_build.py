from __future__ import annotations

import shutil
from pathlib import Path


for name in ("build", "dist", "__pycache__", ".pytest_cache"):
    path = Path(name)
    if path.is_dir():
        shutil.rmtree(path)

for cache in Path(".").rglob("__pycache__"):
    if cache.is_dir():
        shutil.rmtree(cache)

print("ULTRON build directories cleaned.")
