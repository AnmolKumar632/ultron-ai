from __future__ import annotations

from typing import Any


def search_web(query: str, max_results: int = 5) -> dict[str, Any]:
    query = str(query).strip()
    if not query:
        raise ValueError("Search query is required")
    limit = max(1, min(int(max_results), 10))
    try:
        from ddgs import DDGS

        with DDGS(timeout=10) as search:
            rows = list(search.text(query, max_results=limit))
    except Exception as exc:
        raise RuntimeError("Web search is unavailable") from exc
    results = [
        {
            "title": str(row.get("title", "")),
            "description": str(row.get("body", "")),
            "url": str(row.get("href", "")),
        }
        for row in rows
    ]
    return {"query": query, "results": results}
