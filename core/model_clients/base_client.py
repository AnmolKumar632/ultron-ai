"""Shared provider response types and abstract client interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ProviderResponse:
    success: bool
    provider: str
    response_text: str = ""
    tool_calls: tuple[ToolCall, ...] = field(default_factory=tuple)
    error: Optional[str] = None
    usage_metadata: Optional[dict[str, Any]] = None


class BaseClient(ABC):
    provider_name = "base"

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def generate_response(
        self,
        messages: Sequence[dict[str, str]],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
    ) -> ProviderResponse:
        raise NotImplementedError

    def close(self) -> None:
        return None
