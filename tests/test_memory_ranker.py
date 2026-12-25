from core.memory.memory_ranker import MemoryRanker
from core.memory.models import MemoryRecord


def test_memory_ranker_relevance():
    records = [
        MemoryRecord(1, "projects", "project", "ULTRON AI", "explicit", 0.9, 0.9,
                     "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00",
                     None, 0, True),
        MemoryRecord(2, "other", "food", "Pizza", "explicit", 0.9, 0.9,
                     "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00",
                     None, 0, True),
    ]
    ranked = MemoryRanker().rank("ULTRON project", records, limit=1)
    assert ranked[0].key == "project"
