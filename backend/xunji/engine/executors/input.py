from collections.abc import AsyncIterator

from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled


class InputExecutor:
    node_type = NodeType.INPUT

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        yield draft(
            node,
            TraceKind.NODE_COMPLETED,
            titled(node, "完成"),
            detail=state.user_input,
            output=state.user_input,
        )
