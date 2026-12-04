from typing import Any

from xunji.contracts.tools import ToolResult, ToolSpec
from xunji.environment import LocalEnvironment


class ClockTool:
    spec = ToolSpec(
        name="clock",
        description="读取当前 UTC 时间。用来演示一次没有参数的工具调用。",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
    )

    def __init__(self, environment: LocalEnvironment | None = None) -> None:
        self._environment = environment or LocalEnvironment()

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult:
        del arguments
        result = self._environment.now()
        return ToolResult(output=result.output, data=result.data)
