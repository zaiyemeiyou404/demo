"""Lookup a tool by name, check the arguments, call it, and wrap the result."""

from typing import Any

from xunji.contracts.errors import ToolError
from xunji.contracts.tools import ToolLookup, ToolResult


class Dispatcher:
    def __init__(self, tools: ToolLookup, allowed: list[str]) -> None:
        self._tools = tools
        self._allowed = set(allowed)

    async def dispatch(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        if name not in self._allowed:
            raise ToolError(f"Agent 没有被允许调用工具：{name}")
        if not self._tools.has(name):
            raise ToolError(f"未知工具：{name}")
        spec = self._tools.get(name).spec
        required = spec.parameters.get("required") or []
        missing = [key for key in required if key not in arguments or arguments[key] in ("", None)]
        if missing:
            raise ToolError(f"工具 {name} 缺少参数：{', '.join(missing)}")
        return await self._tools.get(name).invoke(arguments)
