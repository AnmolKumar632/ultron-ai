from __future__ import annotations


class MemoryPolicy:
    def __init__(self, enabled: bool = True, extraction_enabled: bool = True) -> None:
        self.enabled = enabled
        self.extraction_enabled = extraction_enabled

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def set_extraction_enabled(self, enabled: bool) -> None:
        self.extraction_enabled = enabled

    def allows_save(self) -> bool:
        return self.enabled and self.extraction_enabled

    def validate_candidate(self, candidate: object) -> bool:
        if not self.allows_save():
            return False
        text = str(getattr(candidate, "value", "")).lower()
        forbidden = ("password", "api key", "token", "secret", "credit card")
        return bool(text) and not any(word in text for word in forbidden)
