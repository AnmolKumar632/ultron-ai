from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Optional

from core.permission_manager import PermissionManager
from core.tool_registry import ToolRegistry


@dataclass(frozen=True)
class ToolExecutionResult:
    success: bool
    tool_name: str
    data: Optional[Any] = None
    error: Optional[str] = None

    def to_dict(self) -> dict[str, object]:
        return {
            "success": self.success,
            "tool_name": self.tool_name,
            "data": self.data,
            "error": self.error,
        }


class ToolExecutor:
    def __init__(
        self,
        registry: ToolRegistry,
        permissions: PermissionManager,
        timeout_seconds: float = 30.0,
        logger: Optional[object] = None,
    ) -> None:
        self.registry = registry
        self.permissions = permissions
        self.timeout_seconds = timeout_seconds
        self.logger = logger

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> ToolExecutionResult:
        started = time.monotonic()
        tool = self.registry.get(tool_name)
        if tool is None:
            result = ToolExecutionResult(False, tool_name, error="Unknown tool")
        elif not isinstance(arguments, dict):
            result = ToolExecutionResult(False, tool_name, error="Invalid tool arguments")
        else:
            validation_error = self._validate_schema(tool.parameters, arguments)
            if validation_error:
                result = ToolExecutionResult(False, tool_name, error=validation_error)
            else:
                authorized, reason = self.permissions.authorize(
                    tool.permission,
                    tool.requires_confirmation,
                    tool_name,
                )
                if not authorized:
                    result = ToolExecutionResult(False, tool_name, error=reason)
                else:
                    try:
                        data = tool.function(**arguments)
                        result = ToolExecutionResult(True, tool_name, data=data)
                    except Exception as exc:
                        result = ToolExecutionResult(
                            False,
                            tool_name,
                            error=f"{type(exc).__name__}: {str(exc)}",
                        )
        duration = time.monotonic() - started
        if self.logger is not None:
            self.logger.info(
                "Tool execution: name=%s success=%s duration=%.3f",
                tool_name,
                result.success,
                duration,
            )
        return result

    def _validate_schema(
        self,
        schema: dict[str, Any],
        arguments: dict[str, Any],
    ) -> Optional[str]:
        required = schema.get("required", [])
        properties = schema.get("properties", {})
        for key in required:
            if key not in arguments:
                return f"Missing required argument: {key}"
        allowed = set(properties)
        unknown = set(arguments) - allowed
        if unknown:
            return f"Unknown arguments: {', '.join(sorted(unknown))}"
        for key, value in arguments.items():
            expected = properties.get(key, {}).get("type")
            valid = self._matches_type(value, expected)
            if not valid:
                return f"Invalid type for argument: {key}"
        return None

    @staticmethod
    def _matches_type(value: Any, expected: Optional[str]) -> bool:
        if expected is None:
            return True
        if expected == "string":
            return isinstance(value, str)
        if expected == "integer":
            return isinstance(value, int) and not isinstance(value, bool)
        if expected == "number":
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        if expected == "boolean":
            return isinstance(value, bool)
        if expected == "array":
            return isinstance(value, list)
        if expected == "object":
            return isinstance(value, dict)
        return True
