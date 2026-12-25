from __future__ import annotations

from core.memory.memory_manager import MemoryManager
from core.memory.memory_ranker import MemoryRanker


class MemoryRetriever:
    def __init__(
        self,
        manager: MemoryManager,
        ranker: MemoryRanker,
        max_results: int = 5,
    ) -> None:
        self.manager = manager
        self.ranker = ranker
        self.max_results = max(1, int(max_results))

    def retrieve(self, query: str) -> list[object]:
        records = self.manager.search_memories(query, limit=100)
        if not records:
            return []
        return self.ranker.rank(query, records, limit=self.max_results)
