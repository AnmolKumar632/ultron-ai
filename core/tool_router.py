from __future__ import annotations

from typing import Any, Iterable, Optional

from core.tool_executor import ToolExecutionResult, ToolExecutor
from core.tool_registry import ToolRegistry


class ToolRouter:
    def __init__(
        self,
        registry: ToolRegistry,
        executor: ToolExecutor,
        max_iterations: int = 4,
    ) -> None:
        self.registry = registry
        self.executor = executor
        self.max_iterations = max(1, int(max_iterations))
        self._seen: set[tuple[str, str]] = set()

    def execute_calls(
        self,
        calls: Iterable[tuple[str, dict[str, Any]]],
    ) -> list[ToolExecutionResult]:
        results = []
        for index, (name, arguments) in enumerate(calls):
            if index >= self.max_iterations:
                break
            import json

            signature = (name, json.dumps(arguments, sort_keys=True, default=str))
            if signature in self._seen:
                continue
            self._seen.add(signature)
            results.append(self.executor.execute(name, arguments))
        return results
