import ast
import math
import operator
from typing import Any

from xunji.contracts.errors import ToolError
from xunji.contracts.tools import ToolResult, ToolSpec
from xunji.environment import LocalEnvironment

_MAX_LENGTH = 200
_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}


class CalculatorTool:
    spec = ToolSpec(
        name="calculator",
        description="计算一个算术表达式。智能体应把计算交给这个工具，而不是心算。",
        parameters={
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "只包含数字、小数点、括号和 + - * / // % ** 的表达式",
                }
            },
            "required": ["expression"],
            "additionalProperties": False,
        },
    )

    def __init__(self, environment: LocalEnvironment | None = None) -> None:
        self._environment = environment or LocalEnvironment()

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult:
        raw = arguments.get("expression", "")
        expression = raw.strip() if isinstance(raw, str) else str(raw).strip()
        result = self._environment.calculate(expression)
        return ToolResult(output=result.output, data=result.data)


def evaluate(expression: str) -> float:
    if not expression or len(expression) > _MAX_LENGTH:
        raise ToolError("算式为空或太长。")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ToolError("算式无法解析，只允许数字和 + - * / // % ** 与括号。") from exc
    try:
        value = _eval(tree.body)
    except ToolError:
        raise
    except ZeroDivisionError as exc:
        raise ToolError("除数不能为 0。") from exc
    except Exception as exc:
        raise ToolError("算式无法计算，只允许数字和 + - * / // % ** 与括号。") from exc
    if math.isnan(value) or math.isinf(value):
        raise ToolError("结果不是有限数字。")
    return round(value, 10)


def format_number(value: float) -> str:
    if float(value).is_integer() and abs(value) < 10**15:
        return str(int(value))
    return str(value)


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _eval(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
        left = _eval(node.left)
        right = _eval(node.right)
        if abs(right) > 12:
            raise ToolError("指数太大，教学用计算器拒绝了这次运算。")
        return left**right
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        return float(_BINOPS[type(node.op)](_eval(node.left), _eval(node.right)))
    raise ToolError("算式里有不允许的符号。")
