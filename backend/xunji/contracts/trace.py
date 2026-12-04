from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TraceKind(str, Enum):
    NODE_STARTED = "node_started"
    THOUGHT = "thought"
    TOOL_CALL = "tool_call"
    OBSERVATION = "observation"
    BRANCH = "branch"
    MEMORY = "memory"
    NODE_COMPLETED = "node_completed"
    NODE_ERROR = "node_error"
    MODULE = "module"
    RUN_COMPLETED = "run_completed"


class ToolCallView(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    id: str | None = None


class TraceEvent(BaseModel):
    """One step of a run. The canvas highlights `node_id`; the trace panel renders `kind`."""

    seq: int = 0
    kind: TraceKind
    node_id: str
    node_type: str
    title: str
    detail: str | None = None
    thought: str | None = None
    tool_call: ToolCallView | None = None
    observation: str | None = None
    output: Any = None
    handle: str | None = None
    run_status: str | None = None
    iteration: int | None = None
    at: str = ""
