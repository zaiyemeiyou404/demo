"""The outside world a tool is allowed to touch.

Tools do not reach past this boundary. The local implementation is enough for
the teaching tools: arithmetic, the clock, and echo.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class EnvironmentResult:
    output: str
    data: dict[str, Any] | None = None


class LocalEnvironment:
    def calculate(self, expression: str) -> EnvironmentResult:
        from xunji.tools.calculator import evaluate, format_number

        value = evaluate(expression)
        shown = format_number(value)
        stored: int | float = int(value) if float(value).is_integer() else value
        return EnvironmentResult(
            output=f"{expression} = {shown}",
            data={"expression": expression, "result": stored},
        )

    def now(self) -> EnvironmentResult:
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return EnvironmentResult(output=f"当前 UTC 时间是 {stamp}", data={"utc": stamp})

    def echo(self, text: str) -> EnvironmentResult:
        return EnvironmentResult(output=text, data={"text": text})
