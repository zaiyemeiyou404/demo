"""Workflow execution engine.

Depends on contracts (graph, model, tools, memory, trace) and its own
executors. It does not import an HTTP client or a concrete tool.
"""

from xunji.engine.registry import NodeExecutorRegistry, build_executor_registry
from xunji.engine.runner import execute_graph

__all__ = ["NodeExecutorRegistry", "build_executor_registry", "execute_graph"]
