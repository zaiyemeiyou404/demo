from dataclasses import dataclass, field
from typing import Any

from xunji.contracts.memory import MemoryStore
from xunji.contracts.model import ChatModel
from xunji.contracts.tools import ToolLookup
from xunji.kernel.memory import LongTermMemory


@dataclass
class ExecutionState:
    """Mutable state for a single walk of a graph.

    Node executors read and write this object. They do not talk to HTTP,
    a database, or a concrete model class.
    """

    user_input: str
    model: ChatModel
    tools: ToolLookup
    memory: MemoryStore
    long_term: LongTermMemory | None = None
    temperature: float | None = None
    upstream_output: Any = None
    outputs: dict[str, Any] = field(default_factory=dict)
