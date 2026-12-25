from pathlib import Path

import pytest

import tools.file_tools as file_module


def test_directory_traversal_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(
        file_module,
        "approved_directories",
        lambda: {"documents": tmp_path.resolve()},
    )
    with pytest.raises(ValueError, match="escapes"):
        file_module.resolve_approved_path("documents", "../outside.txt")


def test_list_files_is_limited(monkeypatch, tmp_path):
    monkeypatch.setattr(
        file_module,
        "approved_directories",
        lambda: {"documents": tmp_path.resolve()},
    )
    for number in range(3):
        (tmp_path / f"{number}.txt").write_text("test", encoding="utf-8")
    result = file_module.list_files("documents", limit=2)
    assert len(result["files"]) == 2
