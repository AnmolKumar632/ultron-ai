"""Controlled tool schemas and execution registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any]
    permission: str
    requires_confirmation: bool
    function: Callable[..., Any]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        function: Callable[..., Any],
        permission: str = "read_only",
        requires_confirmation: bool = False,
    ) -> None:
        if not name.isidentifier():
            raise ValueError("Tool name must be a valid identifier")
        if name in self._tools:
            raise ValueError(f"Duplicate tool registration: {name}")
        if permission not in {"read_only", "low_risk_action", "sensitive_action"}:
            raise ValueError(f"Invalid permission level: {permission}")
        self._tools[name] = ToolDefinition(
            name=name,
            description=description,
            parameters=parameters,
            permission=permission,
            requires_confirmation=requires_confirmation,
            function=function,
        )

    def get_schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
                "permission": tool.permission,
                "requires_confirmation": tool.requires_confirmation,
            }
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        ]

    def get(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        tool = self.get(name)
        if tool is None:
            raise ValueError(f"Unknown tool: {name}")
        return tool.function(**arguments)


def create_default_tool_registry(memory_manager=None) -> ToolRegistry:
    registry = ToolRegistry()
    from tools.calculator import calculate
    from tools.datetime_tools import get_current_datetime
    from tools.system_tools import (
        get_system_status,
        get_cpu_usage,
        get_ram_usage,
        get_disk_usage,
        get_battery_status,
    )
    from tools.application_tools import launch_application
    from tools.browser_tools import open_website, web_search_url
    from tools.web_search import search_web
    from tools.file_tools import (
        list_files,
        list_folders,
        find_files,
        get_file_metadata,
        file_exists,
        open_folder,
    )

    registry.register(
        name="calculator",
        description="Calculate a basic arithmetic expression",
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string"},
            },
            "required": ["expression"],
        },
        function=calculate,
        permission="read_only",
    )
    registry.register(
        name="get_current_datetime",
        description="Get the local date, time, day, year and timezone",
        parameters={"type": "object", "properties": {}},
        function=get_current_datetime,
        permission="read_only",
    )
    registry.register(
        name="get_system_status",
        description="Get CPU, RAM, disk, battery and operating system status",
        parameters={"type": "object", "properties": {}},
        function=get_system_status,
        permission="read_only",
    )
    for name, description, function in (
        ("get_cpu_usage", "Get CPU usage percentage", get_cpu_usage),
        ("get_ram_usage", "Get RAM usage and availability", get_ram_usage),
        ("get_disk_usage", "Get disk usage and free space", get_disk_usage),
        ("get_battery_status", "Get battery percentage and charging state", get_battery_status),
    ):
        registry.register(
            name=name,
            description=description,
            parameters={"type": "object", "properties": {}},
            function=function,
            permission="read_only",
        )
    registry.register(
        name="launch_application",
        description="Launch an application from the Windows allowlist",
        parameters={
            "type": "object",
            "properties": {"application": {"type": "string"}},
            "required": ["application"],
        },
        function=launch_application,
        permission="low_risk_action",
        requires_confirmation=True,
    )
    registry.register(
        name="open_website",
        description="Open an approved website or validated HTTP/HTTPS URL",
        parameters={
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
        function=open_website,
        permission="low_risk_action",
        requires_confirmation=True,
    )
    registry.register(
        name="web_search_url",
        description="Open DuckDuckGo search results in a browser",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        function=web_search_url,
        permission="low_risk_action",
        requires_confirmation=True,
    )
    registry.register(
        name="search_web",
        description="Search the web and return source titles, descriptions and URLs",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer"},
            },
            "required": ["query"],
        },
        function=search_web,
        permission="read_only",
    )
    registry.register(
        name="list_files",
        description="List files in an approved directory",
        parameters={
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["directory"],
        },
        function=list_files,
        permission="read_only",
    )
    registry.register(
        name="list_folders",
        description="List folders in an approved directory",
        parameters={
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["directory"],
        },
        function=list_folders,
        permission="read_only",
    )
    registry.register(
        name="find_files",
        description="Find filenames in an approved directory",
        parameters={
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "filename": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["directory", "filename"],
        },
        function=find_files,
        permission="read_only",
    )
    registry.register(
        name="get_file_metadata",
        description="Get metadata for a file in an approved directory",
        parameters={
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "relative_path": {"type": "string"},
            },
            "required": ["directory", "relative_path"],
        },
        function=get_file_metadata,
        permission="read_only",
    )
    registry.register(
        name="file_exists",
        description="Check whether a file exists in an approved directory",
        parameters={
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "relative_path": {"type": "string"},
            },
            "required": ["directory", "relative_path"],
        },
        function=file_exists,
        permission="read_only",
    )
    registry.register(
        name="open_folder",
        description="Open an approved folder in File Explorer",
        parameters={
            "type": "object",
            "properties": {"directory": {"type": "string"}},
            "required": ["directory"],
        },
        function=open_folder,
        permission="low_risk_action",
        requires_confirmation=True,
    )
    if memory_manager is not None:
        registry.register(
            name="remember_information",
            description="Save an explicit user-provided memory",
            parameters={
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "key": {"type": "string"},
                    "value": {"type": "string"},
                },
                "required": ["category", "key", "value"],
            },
            function=lambda category, key, value: (
                memory_manager.save_memory(category, key, value).__dict__
                if memory_manager.save_memory(category, key, value) is not None
                else {"success": False}
            ),
            permission="sensitive_action",
        )
        registry.register(
            name="search_memories",
            description="Search stored user memories",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["query"],
            },
            function=lambda query, limit=10: [
                {
                    "id": item.id,
                    "category": item.category,
                    "key": item.key,
                    "value": item.value,
                }
                for item in memory_manager.search_memories(query, limit=limit)
            ],
            permission="read_only",
        )
        registry.register(
            name="list_memories",
            description="List active stored memories",
            parameters={"type": "object", "properties": {}},
            function=lambda: [
                {
                    "id": item.id,
                    "category": item.category,
                    "key": item.key,
                    "value": item.value,
                }
                for item in memory_manager.list_memories()
            ],
            permission="read_only",
        )
        registry.register(
            name="forget_memory",
            description="Forget a stored memory by database ID",
            parameters={
                "type": "object",
                "properties": {"memory_id": {"type": "integer"}},
                "required": ["memory_id"],
            },
            function=lambda memory_id: {
                "deleted": memory_manager.delete_memory(memory_id)
            },
            permission="sensitive_action",
        )
        registry.register(
            name="get_user_preferences",
            description="Get saved user preferences",
            parameters={"type": "object", "properties": {}},
            function=lambda: memory_manager.get_preferences(),
            permission="read_only",
        )
        registry.register(
            name="update_memory",
            description="Update a stored memory by database ID",
            parameters={
                "type": "object",
                "properties": {
                    "memory_id": {"type": "integer"},
                    "value": {"type": "string"},
                },
                "required": ["memory_id", "value"],
            },
            function=lambda memory_id, value: (
                memory_manager.update_memory(memory_id, value=value).__dict__
                if memory_manager.update_memory(memory_id, value=value) is not None
                else {"updated": False}
            ),
            permission="sensitive_action",
        )
    return registry


def calculate_expression(expression: str) -> float:
    import ast
    import operator

    allowed = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    tree = ast.parse(expression, mode="eval")

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in allowed:
            return float(allowed[type(node.op)](
                evaluate(node.left),
                evaluate(node.right),
            ))
        raise ValueError("Only numbers and +, -, *, / are allowed")

    return evaluate(tree)
