"""Google Gemini client using the official google-genai SDK."""

from __future__ import annotations

from typing import Any, Optional, Sequence
import json

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

from core.logger import get_logger
from core.model_clients.base_client import ProviderResponse, BaseClient, ToolCall


class GeminiClient(BaseClient):
    provider_name = "gemini"

    def __init__(
        self,
        api_key: Optional[str],
        model: str = "gemini-2.5-flash",
        timeout_seconds: float = 30.0,
        logger: Optional[object] = None,
    ) -> None:
        self.api_key = api_key.strip() if api_key else None
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.logger = logger or get_logger("ultron.gemini")
        self._client = None

    def is_available(self) -> bool:
        if not self.api_key:
            return False
        if genai is None:
            self.logger.warning("Google Gen AI SDK is not installed")
            return False
        if self._client is None:
            try:
                http_options = (
                    types.HttpOptions(timeout=int(self.timeout_seconds * 1000))
                    if types is not None
                    else None
                )
                self._client = genai.Client(
                    api_key=self.api_key,
                    http_options=http_options,
                )
            except Exception:
                self.logger.warning("Gemini authentication setup failed")
                return False
        return True

    def generate_response(
        self,
        messages: Sequence[dict[str, str]],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
    ) -> ProviderResponse:
        if not self.is_available():
            return ProviderResponse(
                success=False,
                provider="gemini",
                error="Gemini is unavailable or not configured",
            )

        contents = []
        for message in messages:
            role = message["role"]
            if role == "tool":
                try:
                    payload = json.loads(str(message["content"]))
                except Exception:
                    payload = {"success": False, "error": "Invalid tool result"}
                tool_name = str(payload.get("tool_name", "tool"))
                contents.append({
                    "role": "user",
                    "parts": [{
                        "function_response": {
                            "name": tool_name,
                            "response": payload,
                        }
                    }],
                })
                continue
            role = "user" if role == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": str(message["content"])}],
            })

        try:
            config = {
                "system_instruction": system_prompt,
            }
            if tools:
                declarations = []
                for tool in tools:
                    declarations.append(
                        types.FunctionDeclaration(
                            name=tool["name"],
                            description=tool["description"],
                            parameters=tool["parameters"],
                        )
                    )
                config["tools"] = [types.Tool(function_declarations=declarations)]
            response = self._client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
            text = str(getattr(response, "text", "") or "").strip()
            tool_calls = []
            candidates = getattr(response, "candidates", None) or []
            for candidate in candidates:
                content = getattr(candidate, "content", None)
                parts = getattr(content, "parts", []) or []
                for part in parts:
                    function_call = getattr(part, "function_call", None)
                    if function_call is not None:
                        name = getattr(function_call, "name", "")
                        args = getattr(function_call, "args", {}) or {}
                        if name:
                            tool_calls.append(ToolCall(
                                name=str(name),
                                arguments=dict(args),
                            ))
            if tool_calls:
                return ProviderResponse(
                    success=True,
                    provider="gemini",
                    response_text=text,
                    tool_calls=tuple(tool_calls),
                    usage_metadata=(
                        getattr(response, "usage_metadata", None)
                        and getattr(response.usage_metadata, "model_dump", lambda: None)()
                    ),
                )
            if not text:
                if candidates:
                    parts = getattr(candidates[0].content, "parts", []) or []
                    text = "".join(
                        str(getattr(part, "text", "") or "")
                        for part in parts
                    ).strip()
            if not text:
                return ProviderResponse(
                    success=False,
                    provider="gemini",
                    error="Gemini returned an empty response",
                )
            usage = getattr(response, "usage_metadata", None)
            usage_dict = (
                usage.model_dump(exclude_none=True)
                if hasattr(usage, "model_dump")
                else None
            )
            return ProviderResponse(
                success=True,
                provider="gemini",
                response_text=text,
                usage_metadata=usage_dict,
            )
        except Exception as exc:
            name = type(exc).__name__
            if "timeout" in name.lower() or "timeout" in str(exc).lower():
                error = "Gemini request timed out"
            elif "401" in str(exc) or "403" in str(exc) or "credential" in str(exc).lower():
                error = "Gemini credentials were rejected"
            elif "429" in str(exc) or "quota" in str(exc).lower():
                error = "Gemini quota or rate limit exceeded"
            else:
                error = "Gemini request failed"
            self.logger.warning("%s: %s", error, name)
            return ProviderResponse(success=False, provider="gemini", error=error)

    def close(self) -> None:
        self._client = None
