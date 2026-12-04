import pytest

from xunji.contracts.errors import ToolError
from xunji.tools.calculator import CalculatorTool, evaluate


def test_evaluate_arithmetic() -> None:
    assert evaluate("12 * 8 + 3") == 99
    assert evaluate("(17 + 4) * 2") == 42
    assert evaluate("-3 + 5") == 2


def test_evaluate_rejects_calls_and_huge_powers() -> None:
    with pytest.raises(ToolError):
        evaluate("__import__('os')")
    with pytest.raises(ToolError):
        evaluate("2 ** 40")
    with pytest.raises(ToolError):
        evaluate("1 / 0")


async def test_calculator_tool_returns_observation_and_data() -> None:
    result = await CalculatorTool().invoke({"expression": "12 * 8 + 3"})
    assert result.output == "12 * 8 + 3 = 99"
    assert result.data == {"expression": "12 * 8 + 3", "result": 99}
