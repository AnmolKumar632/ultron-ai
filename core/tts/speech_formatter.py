from __future__ import annotations

import re


class SpeechFormatter:
    def format(self, text: str) -> str:
        value = str(text or "").strip()
        if not value:
            return ""
        value = re.sub(r"```.*?```", "", value, flags=re.S)
        value = re.sub(r"`([^`]*)`", r"\1", value)
        value = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", value)
        value = re.sub(r"https?://\S+", "link", value)
        value = re.sub(r"[*_>#~]", "", value)
        value = re.sub(r"(\d+(?:\.\d+)?)%", r"\1 percent", value)
        value = re.sub(r"\bCPU\b", "CPU", value)
        value = re.sub(r"\bRAM\b", "RAM", value)
        value = re.sub(r"\b([A-Z]{2,})\b", lambda match: match.group(1).lower(), value)
        value = re.sub(r"\n+", ". ", value)
        value = re.sub(r"\s+", " ", value)
        value = re.sub(r"\.{3,}", ".", value)
        return value.strip(" .") + ("." if value.strip(" .") else "")
