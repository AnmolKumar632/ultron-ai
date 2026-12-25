from __future__ import annotations

import webbrowser
from urllib.parse import urlparse


OFFICIAL_SITES = {
    "google": "https://www.google.com/",
    "youtube": "https://www.youtube.com/",
    "github": "https://github.com/",
}


def validate_url(url: str) -> str:
    value = str(url).strip()
    parsed = urlparse(value)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are allowed")
    if not parsed.netloc:
        raise ValueError("URL is malformed")
    return value


def open_url(url: str) -> dict[str, object]:
    safe_url = validate_url(url)
    if not webbrowser.open(safe_url):
        raise RuntimeError("The browser did not accept the URL")
    return {"success": True, "url": safe_url}


def open_website(name: str) -> dict[str, object]:
    key = str(name).strip().lower()
    if key in OFFICIAL_SITES:
        return open_url(OFFICIAL_SITES[key])
    return open_url(name)


def web_search_url(query: str) -> dict[str, object]:
    if not str(query).strip():
        raise ValueError("Search query is required")
    from urllib.parse import quote_plus

    url = f"https://duckduckgo.com/?q={quote_plus(str(query).strip())}"
    return open_url(url)
