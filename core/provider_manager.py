"""Provider health caching, selection, and fallback."""

from __future__ import annotations

import time
from typing import Optional

from core.logger import get_logger
from core.model_clients.base_client import BaseClient, ProviderResponse


class ProviderManager:
    def __init__(
        self,
        gemini: BaseClient,
        ollama: BaseClient,
        preference: str = "auto",
        health_check_interval: float = 30.0,
        fallback_enabled: bool = True,
        logger: Optional[object] = None,
    ) -> None:
        self.gemini = gemini
        self.ollama = ollama
        self.preference = preference if preference in {"gemini", "ollama", "auto"} else "auto"
        self.health_check_interval = max(1.0, float(health_check_interval))
        self.fallback_enabled = fallback_enabled
        self.logger = logger or get_logger("ultron.providers")
        self._health_cache: dict[str, tuple[bool, float]] = {}
        self._manual_provider: Optional[str] = None

    def set_manual_provider(self, provider: Optional[str]) -> bool:
        if provider is None:
            self._manual_provider = None
            return True
        if provider not in {"gemini", "ollama"}:
            return False
        self._manual_provider = provider
        return True

    def _is_available(self, name: str, client: BaseClient) -> bool:
        now = time.monotonic()
        cached = self._health_cache.get(name)
        if cached is not None:
            available, checked_at = cached
            if now - checked_at < self.health_check_interval:
                return available
        available = bool(client.is_available())
        self._health_cache[name] = (available, now)
        return available

    def get_status(self) -> dict[str, object]:
        gemini_available = self._is_available("gemini", self.gemini)
        ollama_available = self._is_available("ollama", self.ollama)
        return {
            "active": self._active_provider_name(),
            "gemini_available": gemini_available,
            "ollama_available": ollama_available,
            "manual": self._manual_provider,
            "preference": self.preference,
        }

    def _active_provider_name(self) -> Optional[str]:
        if self._manual_provider:
            return self._manual_provider
        if self.preference == "gemini" and self._is_available("gemini", self.gemini):
            return "gemini"
        if self.preference == "ollama" and self._is_available("ollama", self.ollama):
            return "ollama"
        if self._is_available("gemini", self.gemini):
            return "gemini"
        if self._is_available("ollama", self.ollama):
            return "ollama"
        return None

    def generate(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        tools: Optional[list[dict[str, object]]] = None,
    ) -> tuple[ProviderResponse, bool]:
        selected = self._active_provider_name()
        if selected is None:
            return ProviderResponse(
                success=False,
                provider="none",
                error="Both Gemini and Ollama are unavailable",
            ), False

        primary = self.gemini if selected == "gemini" else self.ollama
        result = primary.generate_response(messages, system_prompt, tools)
        if result.success:
            return result, False

        if not self.fallback_enabled or selected == "ollama":
            return result, False

        fallback = self.ollama
        if not self._is_available("ollama", fallback):
            return result, False
        fallback_result = fallback.generate_response(messages, system_prompt, tools)
        if fallback_result.success:
            self.logger.warning(
                "Fell back to Ollama after Gemini failure"
            )
            return fallback_result, True
        return fallback_result, True
