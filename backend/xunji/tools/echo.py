from typing import Any

from xunji.contracts.tools import ToolResult, ToolSpec
from xunji.environment import LocalEnvironment


class EchoTool:
    spec = ToolSpec(
        name="echo",
        description="原样返回传入的文本，用来观察一次工具调用和它的观察结果。",
        parameters={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要原样返回的文本"}
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    )

    def __init__(self, environment: LocalEnvironment | None = None) -> None:
        self._environment = environment or LocalEnvironment()

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult:
        raw = arguments.get("text", "")
        text = raw if isinstance(raw, str) else str(raw)
        result = self._environment.echo(text)
        return ToolResult(output=result.output, data=result.data)
