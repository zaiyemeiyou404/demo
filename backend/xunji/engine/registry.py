from xunji.contracts.graph import NodeType
from xunji.engine.executors.agent import AgentExecutor
from xunji.engine.executors.branch import BranchExecutor
from xunji.engine.executors.end import EndExecutor
from xunji.engine.executors.input import InputExecutor
from xunji.engine.executors.llm import LlmExecutor
from xunji.engine.executors.memory import MemoryExecutor
from xunji.engine.executors.tool import ToolExecutor


class NodeExecutorRegistry:
    """Maps a node type to the object that knows how to run it.

    Register a new executor here when you add a node type. The walker in
    `runner.py` does not mention concrete node classes.
    """

    def __init__(self) -> None:
        self._items: dict[NodeType, object] = {}

    def register(self, executor: object) -> None:
        node_type = getattr(executor, "node_type", None)
        if not isinstance(node_type, NodeType):
            raise TypeError("执行器必须带有 NodeType 类型的 node_type")
        self._items[node_type] = executor

    def get(self, node_type: NodeType) -> object:
        try:
            return self._items[node_type]
        except KeyError as exc:
            raise KeyError(f"没有 {node_type.value} 的执行器") from exc


def build_executor_registry() -> NodeExecutorRegistry:
    registry = NodeExecutorRegistry()
    for executor in (
        InputExecutor(),
        LlmExecutor(),
        AgentExecutor(),
        ToolExecutor(),
        BranchExecutor(),
        MemoryExecutor(),
        EndExecutor(),
    ):
        registry.register(executor)
    return registry
