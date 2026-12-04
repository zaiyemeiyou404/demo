from typing import Any, Protocol

from pydantic import BaseModel, Field


class ToolSpec(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """`output` is the observation a person should read.

    `data` is the structured value later nodes can template against.
    """

    output: str
    data: Any = None


class Tool(Protocol):
    spec: ToolSpec

    async def invoke(self, arguments: dict[str, Any]) -> ToolResult: ...


class ToolLookup(Protocol):
    def register(self, tool: Tool) -> None: ...

    def has(self, name: str) -> bool: ...

    def get(self, name: str) -> Tool: ...

    def list_specs(self) -> list[ToolSpec]: ...
