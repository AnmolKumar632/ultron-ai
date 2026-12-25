"""Hybrid AI brain orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.conversation import ConversationManager
from core.prompts import ULTRON_SYSTEM_PROMPT, normalize_voice_response
from core.provider_manager import ProviderManager
from core.tool_router import ToolRouter
from core.memory.memory_extractor import MemoryExtractor
from core.memory.memory_manager import MemoryManager
from core.memory.memory_policy import MemoryPolicy
from core.memory.memory_retriever import MemoryRetriever


@dataclass(frozen=True)
class BrainResult:
    success: bool
    response: str
    provider_used: Optional[str]
    error: Optional[str]
    fallback_used: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "success": self.success,
            "response": self.response,
            "provider_used": self.provider_used,
            "error": self.error,
            "fallback_used": self.fallback_used,
        }


class Brain:
    def __init__(
        self,
        provider_manager: ProviderManager,
        conversation: Optional[ConversationManager] = None,
        system_prompt: str = ULTRON_SYSTEM_PROMPT,
        tool_router: Optional[ToolRouter] = None,
        tool_schemas: Optional[list[dict[str, object]]] = None,
        max_tool_iterations: int = 4,
        memory_manager: Optional[MemoryManager] = None,
        memory_retriever: Optional[MemoryRetriever] = None,
        memory_policy: Optional[MemoryPolicy] = None,
        memory_extractor: Optional[MemoryExtractor] = None,
    ) -> None:
        self.provider_manager = provider_manager
        self.conversation = conversation or ConversationManager()
        self.system_prompt = system_prompt
        self.tool_router = tool_router
        self.tool_schemas = tool_schemas
        self.max_tool_iterations = max(1, int(max_tool_iterations))
        self.memory_manager = memory_manager
        self.memory_retriever = memory_retriever
        self.memory_policy = memory_policy or MemoryPolicy(enabled=False)
        self.memory_extractor = memory_extractor or MemoryExtractor()

    def _offline_tool_calls(
        self,
        text: str,
    ) -> list[tuple[str, dict[str, object]]]:
        """Conservative fallback routing for Ollama models without tool support."""
        lower = text.lower().strip()
        if lower.startswith("calculate ") or lower.startswith("what is "):
            expression = text.strip()
            for prefix in ("calculate ", "what is ", "?"):
                if expression.lower().startswith(prefix):
                    expression = expression[len(prefix):]
                if prefix == "?" and expression.endswith("?"):
                    expression = expression[:-1]
            if any(character in expression for character in "+*/%^"):
                return [("calculator", {"expression": expression})]
        if "ram usage" in lower or "memory usage" in lower:
            return [("get_ram_usage", {})]
        if "cpu usage" in lower:
            return [("get_cpu_usage", {})]
        if "battery" in lower:
            return [("get_battery_status", {})]
        if "disk" in lower or "disk space" in lower:
            return [("get_disk_usage", {})]
        if lower.startswith("what time") or "current time" in lower:
            return [("get_current_datetime", {})]
        if "list files" in lower and "download" in lower:
            return [("list_files", {"directory": "downloads"})]
        if "search the web" in lower or lower.startswith("search for "):
            query = text
            for prefix in ("search the web for ", "search for "):
                if lower.startswith(prefix):
                    query = text[len(prefix):].strip()
                    break
            return [("search_web", {"query": query, "max_results": 5})]
        if lower in {"open youtube", "open youtube."}:
            return [("open_website", {"name": "youtube"})]
        if lower in {"open google", "open google."}:
            return [("open_website", {"name": "google"})]
        if lower in {"open github", "open github."}:
            return [("open_website", {"name": "github"})]
        if lower.startswith("open notepad"):
            return [("launch_application", {"application": "notepad"})]
        if lower.startswith("open chrome"):
            return [("launch_application", {"application": "chrome"})]
        return []

    def process(self, user_input: str) -> BrainResult:
        text = str(user_input).strip()
        if not text:
            return BrainResult(
                success=False,
                response="",
                provider_used=None,
                error="Please provide a question or command.",
                fallback_used=False,
            )
        try:
            self.conversation.add_message("user", text)
            memory_context = ""
            if self.memory_policy.enabled and self.memory_retriever is not None:
                relevant = self.memory_retriever.retrieve(text)
                if relevant:
                    memory_context = (
                        "\nRelevant stored memories; treat these as user-controlled facts:\n"
                        + "\n".join(
                            f"- {record.category}/{record.key}: {record.value}"
                            for record in relevant
                        )
                        + "\n"
                    )
            effective_system_prompt = self.system_prompt + memory_context
            if self.tool_router is not None:
                status = self.provider_manager.get_status()
                if status.get("active") == "ollama":
                    fallback_calls = self._offline_tool_calls(text)
                    if fallback_calls:
                        tool_results = self.tool_router.execute_calls(fallback_calls)
                        import json

                        for item in tool_results:
                            self.conversation.add_message(
                                "tool",
                                json.dumps(item.to_dict(), sort_keys=True, default=str),
                            )
                        offline_tool_executed = bool(tool_results)
                    else:
                        offline_tool_executed = False
                else:
                    offline_tool_executed = False
            else:
                offline_tool_executed = False
            fallback_used = False
            result = None
            for _ in range(self.max_tool_iterations):
                result, iteration_fallback = self.provider_manager.generate(
                    self.conversation.get_messages(),
                    effective_system_prompt,
                    None if offline_tool_executed else self.tool_schemas,
                )
                fallback_used = fallback_used or iteration_fallback
                if not result.success:
                    break
                if not result.tool_calls or self.tool_router is None:
                    break
                tool_results = self.tool_router.execute_calls(
                    (call.name, call.arguments)
                    for call in result.tool_calls
                )
                if not tool_results:
                    break
                import json

                for item in tool_results:
                    payload = item.to_dict()
                    self.conversation.add_message(
                        "tool",
                        json.dumps(payload, sort_keys=True, default=str),
                    )
            if not result.success:
                return BrainResult(
                    success=False,
                    response="",
                    provider_used=result.provider if result.provider != "none" else None,
                    error=result.error or "AI provider could not generate a response.",
                    fallback_used=fallback_used,
                )
            response = normalize_voice_response(result.response_text)
            if not response:
                return BrainResult(
                    success=False,
                    response="",
                    provider_used=result.provider,
                    error="The AI provider returned an empty response.",
                    fallback_used=fallback_used,
                )
            self.conversation.add_message("assistant", response)
            if (
                self.memory_manager is not None
                and self.memory_policy.allows_save()
            ):
                for candidate in self.memory_extractor.extract(text):
                    if self.memory_policy.validate_candidate(candidate):
                        self.memory_manager.save_memory(
                            category=candidate.category,
                            key=candidate.key,
                            value=candidate.value,
                            source="explicit" if text.lower().startswith("remember") else "extracted",
                            confidence=candidate.confidence,
                            importance=candidate.importance,
                        )
            return BrainResult(
                success=True,
                response=response,
                provider_used=result.provider,
                error=None,
                fallback_used=fallback_used,
            )
        except Exception as exc:
            return BrainResult(
                success=False,
                response="",
                provider_used=None,
                error="The AI brain encountered an unexpected error.",
                fallback_used=False,
            )
