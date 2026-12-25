from core.memory.database import MemoryDatabase


def test_database_initialization(tmp_path):
    db = MemoryDatabase(tmp_path / "memory.db")
    row = db.execute(
        "SELECT value FROM schema_meta WHERE key='schema_version'"
    ).fetchone()
    assert row["value"] == "1"
    db.close()
