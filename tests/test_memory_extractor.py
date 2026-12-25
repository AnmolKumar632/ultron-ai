from core.memory.memory_extractor import MemoryExtractor


def test_explicit_memory_extraction():
    candidates = MemoryExtractor().extract(
        "Remember that I prefer concise answers."
    )
    assert candidates
    assert any("concise" in candidate.value for candidate in candidates)


def test_sensitive_memory_filtered():
    candidates = MemoryExtractor().extract(
        "Remember that my password is secret123"
    )
    assert candidates == []
