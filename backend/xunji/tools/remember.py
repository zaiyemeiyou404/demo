from typing import Any

from xunji.contracts.tools import ToolResult, ToolSpec
from xunji.kernel.memory import LongTermMemory


class RememberTool:
    spec = ToolSpec(
        name="remember",
        description="把一条信息写入长期记忆，供以后的任务检索。",
        parameters={
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "value": {"type": "string"},
            },
            "required": ["key", "value"],
            "additionalProperties": False,
        },
    )

    def __init__(self, memory: LongTermMemory) -> None:
        self._memory = memory

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult:
        key = str(arguments.get("key", "")).strip()
        value = str(arguments.get("value", ""))
        self._memory.store(key, value)
        return ToolResult(output=f"已写入长期记忆 {key}", data={"key": key, "value": value})


class RecallTool:
    spec = ToolSpec(
        name="recall",
        description="按关键词检索长期记忆。",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    )

    def __init__(self, memory: LongTermMemory) -> None:
        self._memory = memory

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult:
        query = str(arguments.get("query", ""))
        hits = self._memory.retrieve(query)
        if not hits:
            return ToolResult(output="长期记忆里没有匹配内容。", data={"hits": []})
        text = "\n".join(f"{hit.key}: {hit.value}" for hit in hits)
        return ToolResult(output=text, data={"hits": [{"key": hit.key, "value": hit.value} for hit in hits]})
