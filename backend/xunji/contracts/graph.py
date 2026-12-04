from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, AliasChoices


class NodeType(str, Enum):
    INPUT = "input"
    LLM = "llm"
    AGENT = "agent"
    TOOL = "tool"
    BRANCH = "branch"
    MEMORY = "memory"
    END = "end"


class Position(BaseModel):
    x: float = 0
    y: float = 0


class WorkflowNode(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    type: NodeType
    position: Position = Field(default_factory=Position)
    data: dict[str, Any] = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    source: str
    target: str
    source_handle: str | None = Field(
        default=None,
        validation_alias=AliasChoices("source_handle", "sourceHandle"),
    )
    target_handle: str | None = Field(
        default=None,
        validation_alias=AliasChoices("target_handle", "targetHandle"),
    )


class WorkflowGraph(BaseModel):
    """A teaching graph. The canvas edits this document; the engine executes it."""

    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    description: str = ""
    hint: str = ""
    sample_input: str = ""
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]
