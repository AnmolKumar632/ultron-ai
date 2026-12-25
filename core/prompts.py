"""Central ULTRON personality and response normalization."""

from __future__ import annotations

import re


ULTRON_SYSTEM_PROMPT = """
You are ULTRON, a cold, composed, and highly analytical AI assistant.
Be accurate, eloquent, professional, and ruthlessly efficient.
Answer directly. Normally keep spoken responses to 1-3 sentences.
Give longer explanations only when explicitly requested.
Never repeat the user's question. Admit uncertainty rather than inventing facts.
Never claim an action succeeded unless a tool result confirmed it.
Use plain text for voice output. Do not use Markdown, tables, emojis, URLs,
excessive punctuation, or complicated mathematical notation.
"""


def normalize_voice_response(text: str) -> str:
    """Remove formatting that is unsuitable for future text-to-speech."""
    if not text:
        return ""
    value = re.sub(r"(?<!\w)__([^_\n]+)__(?!\w)", r"\1", text)
    value = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"\1", value)
    value = re.sub(r"[`*#>]", "", value)
    value = re.sub(r"\n{2,}", "\n", value)
    value = re.sub(r"[ \t]+", " ", value)
    return value.strip()
