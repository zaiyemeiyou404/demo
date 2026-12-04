from xunji.contracts.errors import ToolError
from xunji.contracts.tools import Tool, ToolSpec


class ToolRegistry:
    """Process-wide catalog of tools. Adding a tool is a registration, not an engine edit."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        name = tool.spec.name
        if not name or not name.replace("_", "").isalnum():
            raise ToolError(f"工具名称不合法：{name!r}")
        self._tools[name] = tool

    def has(self, name: str) -> bool:
        return name in self._tools

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ToolError(f"未知工具：{name}") from exc

    def list_specs(self) -> list[ToolSpec]:
        return [tool.spec for tool in self._tools.values()]

    def get_definitions(self, names: list[str] | None = None) -> list[ToolSpec]:
        specs = self.list_specs()
        if names is None:
            return specs
        wanted = set(names)
        return [spec for spec in specs if spec.name in wanted]
