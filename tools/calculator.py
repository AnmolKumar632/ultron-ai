from __future__ import annotations

import ast
import math
import operator


def calculate(expression: str) -> dict[str, float | str]:
    allowed_binary = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    allowed_functions = {
        "sqrt": math.sqrt,
        "abs": abs,
    }

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and type(node.op) in allowed_binary:
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(left) > 1_000_000:
                raise ValueError("Power base is too large")
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Power exponent is too large")
            return float(allowed_binary[type(node.op)](left, right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id not in allowed_functions or len(node.args) != 1:
                raise ValueError("Unsupported mathematical function")
            return float(allowed_functions[node.func.id](evaluate(node.args[0])))
        raise ValueError("Unsupported mathematical expression")

    try:
        tree = ast.parse(expression, mode="eval")
        result = evaluate(tree)
        if not math.isfinite(result):
            raise ValueError("Calculation produced a non-finite result")
        return {"expression": expression, "result": result}
    except ZeroDivisionError as exc:
        raise ValueError("Division by zero") from exc
