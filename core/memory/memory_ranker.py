from __future__ import annotations

import datetime as dt
from typing import Iterable


class MemoryRanker:
    def __init__(
        self,
        relevance_weight: float = 0.45,
        importance_weight: float = 0.25,
        recency_weight: float = 0.15,
        confidence_weight: float = 0.15,
    ) -> None:
        self.weights = (
            relevance_weight,
            importance_weight,
            recency_weight,
            confidence_weight,
        )

    def rank(self, query: str, records: Iterable[object], limit: int = 5) -> list[object]:
        query_terms = set(str(query).lower().split())
        scored = []
        now = dt.datetime.now(dt.timezone.utc)
        for record in records:
            haystack = f"{record.category} {record.key} {record.value}".lower()
            relevance = sum(1 for term in query_terms if term in haystack)
            relevance = min(relevance / max(1, len(query_terms)), 1.0)
            try:
                updated = dt.datetime.fromisoformat(record.updated_at.replace("Z", "+00:00"))
                age_days = max(0.0, (now - updated).total_seconds() / 86400)
            except Exception:
                age_days = 365.0
            recency = max(0.0, 1.0 - age_days / 365.0)
            score = (
                self.weights[0] * relevance
                + self.weights[1] * float(record.importance)
                + self.weights[2] * recency
                + self.weights[3] * float(record.confidence)
            )
            scored.append((score, record))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [record for _, record in scored[:max(1, limit)]]
