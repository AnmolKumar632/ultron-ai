from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MemoryRecord:
    id: int
    category: str
    key: str
    value: str
    source: str
    confidence: float
    importance: float
    created_at: str
    updated_at: str
    last_accessed_at: Optional[str]
    access_count: int
    is_active: bool
