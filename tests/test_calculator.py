import pytest

from tools.calculator import calculate


def test_calculator_supported_operations():
    assert calculate("250 * 48")["result"] == 12000
    assert calculate("sqrt(144)")["result"] == 12
    assert calculate("2 ** 8")["result"] == 256
    assert calculate("10 % 4")["result"] == 2


def test_calculator_rejects_malicious_expression():
    with pytest.raises(ValueError):
        calculate("__import__('os')")


def test_calculator_division_by_zero():
    with pytest.raises(ValueError, match="Division by zero"):
        calculate("1 / 0")
