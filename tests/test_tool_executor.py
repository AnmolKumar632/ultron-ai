from core.permission_manager import PermissionManager
from core.tool_executor import ToolExecutor
from core.tool_registry import ToolRegistry


def test_unknown_tool_rejection():
    registry = ToolRegistry()
    executor = ToolExecutor(
        registry,
        PermissionManager(confirmation_prompt=lambda message: True),
    )
    result = executor.execute("missing", {})
    assert result.success is False
    assert result.error == "Unknown tool"


def test_invalid_arguments_rejected():
    registry = ToolRegistry()
    registry.register(
        "echo",
        "Echo text",
        {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        lambda text: text,
    )
    executor = ToolExecutor(
        registry,
        PermissionManager(confirmation_prompt=lambda message: True),
    )
    result = executor.execute("echo", {"wrong": "value"})
    assert result.success is False
    assert "Missing required" in result.error


def test_successful_execution_result():
    registry = ToolRegistry()
    registry.register(
        "add",
        "Add numbers",
        {
            "type": "object",
            "properties": {
                "left": {"type": "number"},
                "right": {"type": "number"},
            },
            "required": ["left", "right"],
        },
        lambda left, right: left + right,
    )
    executor = ToolExecutor(
        registry,
        PermissionManager(confirmation_prompt=lambda message: True),
    )
    result = executor.execute("add", {"left": 2, "right": 3})
    assert result.success is True
    assert result.data == 5
