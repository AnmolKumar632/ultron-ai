from core.permission_manager import PermissionManager
from core.tool_executor import ToolExecutor
from core.tool_registry import ToolRegistry
from core.tool_router import ToolRouter


def test_router_limits_and_duplicate_calls():
    registry = ToolRegistry()
    calls = []
    registry.register(
        "echo",
        "Echo",
        {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        lambda text: calls.append(text) or text,
    )
    executor = ToolExecutor(
        registry,
        PermissionManager(confirmation_prompt=lambda message: True),
    )
    router = ToolRouter(registry, executor, max_iterations=2)
    results = router.execute_calls([
        ("echo", {"text": "same"}),
        ("echo", {"text": "same"}),
        ("echo", {"text": "different"}),
    ])
    assert len(results) == 1
    assert calls == ["same"]
