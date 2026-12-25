from core.memory.database import MemoryDatabase
from core.memory.memory_manager import MemoryManager


def test_save_duplicate_update_and_delete(tmp_path):
    db = MemoryDatabase(tmp_path / "memory.db")
    manager = MemoryManager(db)
    first = manager.save_memory("personal_preferences", "language", "Python")
    same = manager.save_memory("personal_preferences", "language", "Python")
    assert first.id == same.id
    updated = manager.update_memory(first.id, value="Go")
    assert updated.value == "Go"
    assert manager.delete_memory(first.id) is True
    assert manager.get_memory(first.id) is None
    db.close()


def test_category_filter_and_search(tmp_path):
    db = MemoryDatabase(tmp_path / "memory.db")
    manager = MemoryManager(db)
    manager.save_memory("projects", "current_project", "ULTRON AI")
    records = manager.search_memories("ULTRON")
    assert len(records) == 1
    assert manager.list_memories(category="projects")
    db.close()
