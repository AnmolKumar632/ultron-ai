from core.memory.database import MemoryDatabase
from core.memory.memory_manager import MemoryManager
from core.memory.memory_policy import MemoryPolicy
from core.memory.memory_extractor import MemoryExtractor


def test_policy_and_persistence(tmp_path):
    db = MemoryDatabase(tmp_path / "memory.db")
    manager = MemoryManager(db)
    policy = MemoryPolicy(enabled=True, extraction_enabled=True)
    candidate = MemoryExtractor().extract(
        "Remember that I prefer Python."
    )[0]
    assert policy.validate_candidate(candidate)
    manager.save_memory(
        candidate.category,
        candidate.key,
        candidate.value,
    )
    assert manager.search_memories("Python")
    db.close()
