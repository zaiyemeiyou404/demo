"""Composition root.

Concrete tools, the in-run memory store, and model adapters are chosen around
the engine, not inside it.
"""

from dataclasses import dataclass

from xunji.engine import NodeExecutorRegistry, build_executor_registry
from xunji.environment import LocalEnvironment
from xunji.kernel.memory import LongTermMemory
from xunji.runs import RunService
from xunji.settings import Settings
from xunji.tools import ToolRegistry, build_default_registry


@dataclass
class Container:
    settings: Settings
    tools: ToolRegistry
    executors: NodeExecutorRegistry
    runs: RunService
    long_term: LongTermMemory


def wire(settings: Settings | None = None) -> Container:
    resolved = settings or Settings()
    long_term = LongTermMemory()
    tools = build_default_registry(LocalEnvironment(), long_term)
    executors = build_executor_registry()
    runs = RunService(executors=executors, tools=tools, settings=resolved, long_term=long_term)
    return Container(
        settings=resolved,
        tools=tools,
        executors=executors,
        runs=runs,
        long_term=long_term,
    )
