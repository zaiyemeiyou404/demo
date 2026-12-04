"""Interfaces shared by the engine, adapters, tools, and memory.

Import concrete implementations from their own packages, not from here.
"""

from xunji.contracts.errors import GraphValidationError, ModelError, ToolError
from xunji.contracts.graph import NodeType, Position, WorkflowEdge, WorkflowGraph, WorkflowNode
from xunji.contracts.memory import MemoryEntry, MemoryStore
from xunji.contracts.model import ChatMessage, ChatModel, ModelTurn, ToolCall
from xunji.contracts.tools import Tool, ToolLookup, ToolResult, ToolSpec
from xunji.contracts.trace import ToolCallView, TraceEvent, TraceKind

__all__ = [
    "ChatMessage",
    "ChatModel",
    "GraphValidationError",
    "MemoryEntry",
    "MemoryStore",
    "ModelError",
    "ModelTurn",
    "NodeType",
    "Position",
    "Tool",
    "ToolCall",
    "ToolCallView",
    "ToolError",
    "ToolLookup",
    "ToolResult",
    "ToolSpec",
    "TraceEvent",
    "TraceKind",
    "WorkflowEdge",
    "WorkflowGraph",
    "WorkflowNode",
]
