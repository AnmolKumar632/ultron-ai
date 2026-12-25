"""Local Ollama client using the official Ollama Python SDK."""

from __future__ import annotations

from typing import Any, Optional, Sequence

try:
    import ollama
except ImportError:
    ollama = None

from core.logger import get_logger
from core.model_clients.base_client import ProviderResponse, BaseClient, ToolCall


class OllamaClient(BaseClient):
    provider_name = "ollama"

    def __init__(
        self,
        model: str = "llama3:latest",
        base_url: str = "http://localhost:11434",
        timeout_seconds: float = 30.0,
        logger: Optional[object] = None,
    ) -> None:
        self.model = model
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.logger = logger or get_logger("ultron.ollama")
        self._client = None
        if ollama is not None:
            self._client = ollama.Client(
                host=base_url,
                timeout=timeout_seconds,
            )

    def is_available(self) -> bool:
        if ollama is None or self._client is None:
            return False
        try:
            response = self._client.list()
            models = getattr(response, "models", []) or []
            names = set()
            for item in models:
                name = getattr(item, "model", None) or getattr(item, "name", None)
                if name:
                    names.add(str(name))
            exact = self.model in names
            return exact
        except Exception as exc:
            self.logger.warning("Ollama availability check failed: %s", type(exc).__name__)
            return False

    def generate_response(
        self,
        messages: Sequence[dict[str, str]],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
    ) -> ProviderResponse:
        if ollama is None or self._client is None:
            return ProviderResponse(
                success=False,
                provider="ollama",
                error="Ollama is unavailable",
            )
        if not self.is_available():
            return ProviderResponse(
                success=False,
                provider="ollama",
                error=f"Ollama service or model '{self.model}' is unavailable",
            )
        payload = [{"role": "system", "content": system_prompt}]
        payload.extend(
            {
                "role": "user" if message["role"] == "tool" else message["role"],
                "content": (
                    f"Tool result: {message['content']}"
                    if message["role"] == "tool"
                    else str(message["content"])
                ),
            }
            for message in messages
        )
        try:
            ollama_tools = None
            if tools:
                ollama_tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": tool["name"],
                            "description": tool["description"],
                            "parameters": tool["parameters"],
                        },
                    }
                    for tool in tools
                ]
            try:
                response = self._client.chat(
                    model=self.model,
                    messages=payload,
                    tools=ollama_tools,
                    stream=False,
                )
            except Exception as exc:
                error_text = str(exc).lower()
                unsupported_tools = (
                    "tool" in error_text
                    and ("not support" in error_text or "unsupported" in error_text)
                )
                if not ollama_tools or not unsupported_tools:
                    raise
                self.logger.warning(
                    "Ollama model does not support tool calling; retrying without tools"
                )
                response = self._client.chat(
                    model=self.model,
                    messages=payload,
                    tools=None,
                    stream=False,
                )
            tool_calls = []
            raw_tool_calls = getattr(getattr(response, "message", None), "tool_calls", None) or []
            for call in raw_tool_calls:
                function = getattr(call, "function", None)
                name = getattr(function, "name", "") if function is not None else ""
                arguments = getattr(function, "arguments", {}) if function is not None else {}
                if name:
                    tool_calls.append(ToolCall(
                        name=str(name),
                        arguments=dict(arguments or {}),
                    ))
            text = str(
                getattr(getattr(response, "message", None), "content", "")
                or ""
            ).strip()
            if not text:
                return ProviderResponse(
                    success=False,
                    provider="ollama",
                    error="Ollama returned an empty response",
                )
            usage = None
            if hasattr(response, "prompt_eval_count"):
                usage = {
                    "prompt_tokens": getattr(response, "prompt_eval_count", None),
                    "completion_tokens": getattr(response, "eval_count", None),
                }
            return ProviderResponse(
                success=True,
                provider="ollama",
                response_text=text,
                tool_calls=tuple(tool_calls),
                usage_metadata=usage,
            )
        except Exception as exc:
            name = type(exc).__name__
            if "timeout" in name.lower() or "timeout" in str(exc).lower():
                error = "Ollama request timed out"
            else:
                error = "Ollama generation failed"
            self.logger.warning("%s: %s", error, name)
            return ProviderResponse(success=False, provider="ollama", error=error)

    def close(self) -> None:
        close = getattr(self._client, "close", None)
        if callable(close):
            close()
