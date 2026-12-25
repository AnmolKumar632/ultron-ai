import pytest

from core.tool_registry import create_default_tool_registry


def test_calculator_tool_registry():
    registry = create_default_tool_registry()
    result = registry.execute("calculator", {"expression": "2 + 3 * 4"})
    assert result["result"] == 14.0


def test_calculator_rejects_unrestricted_code():
    registry = create_default_tool_registry()
    with pytest.raises(ValueError):
        registry.execute("calculator", {"expression": "__import__('os')"})
