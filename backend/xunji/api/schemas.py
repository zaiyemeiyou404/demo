from typing import Literal

from pydantic import BaseModel, Field

from xunji.contracts.graph import WorkflowGraph


class ModelRequest(BaseModel):
    provider: Literal["mock", "openai_compatible"] = "mock"
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)


class CreateRunRequest(BaseModel):
    graph: WorkflowGraph
    user_input: str = Field(default="", max_length=8000)
    model: ModelRequest = Field(default_factory=ModelRequest)
    pace_ms: int = Field(default=0, ge=0, le=2000)
