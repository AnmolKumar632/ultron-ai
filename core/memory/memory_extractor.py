from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class MemoryCandidate:
    category: str
    key: str
    value: str
    confidence: float
    importance: float


class MemoryExtractor:
    SENSITIVE = re.compile(
        r"\b(password|passwd|api[_ -]?key|token|secret|credit card|ssn|bank account)\b",
        re.I,
    )

    def extract(self, text: str) -> list[MemoryCandidate]:
        value = str(text).strip()
        if not value:
            return []
        if self.SENSITIVE.search(value):
            return []
        lower = value.lower()
        candidates = []
        if lower.startswith("remember that ") or lower.startswith("remember "):
            statement = re.sub(r"^remember(?: that)?\s+", "", value, flags=re.I)
            statement = statement.rstrip(".")
            match = re.search(r"\bprefer(?:s)?\b(.+)", statement, re.I)
            if match:
                preference = match.group(1).strip()
                candidates.append(MemoryCandidate(
                    "communication_preferences",
                    "communication_preference",
                    statement,
                    0.95,
                    0.9,
                ))
            else:
                candidates.append(MemoryCandidate(
                    "user_provided_facts",
                    "explicit_fact",
                    statement,
                    0.95,
                    0.8,
                ))
        if re.search(r"\bmy (career goal|goal) is\b", lower):
            match = re.search(r"\bmy (?:career goal|goal) is\s+(.+)", value, re.I)
            if match:
                candidates.append(MemoryCandidate(
                    "professional_goals",
                    "career_goal",
                    match.group(1).strip().rstrip("."),
                    0.95,
                    0.9,
                ))
        if re.search(r"\bi (?:prefer|use)\b", lower):
            match = re.search(r"\bi (?:prefer|use)\s+(.+)", value, re.I)
            if match:
                candidates.append(MemoryCandidate(
                    "personal_preferences",
                    "preference",
                    match.group(1).strip().rstrip("."),
                    0.85,
                    0.7,
                ))
        return candidates
