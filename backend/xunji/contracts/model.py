from typing import Any, Protocol

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ChatMessage(BaseModel):
    role: str
    content: str = ""
    name: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)


class ModelTurn(BaseModel):
    """One model response. `thought` is optional reasoning, separate from the answer."""

    content: str = ""
    thought: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)


class ChatModel(Protocol):
    """Model adapter. The engine only needs this method.

    Swap Ollama, a hosted OpenAI-compatible API, or a fake by passing another
    implementation into the run. Do not import a provider from the engine.
    """

    async def complete(
        self,
        messages: list[ChatMessage],
        *,
        tools: list[Any] | None = None,
        temperature: float | None = None,
    ) -> ModelTurn: ...
