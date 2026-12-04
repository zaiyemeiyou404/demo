from collections.abc import AsyncIterator

from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled
from xunji.engine.text import present_answer


class EndExecutor:
    node_type = NodeType.END

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        answer = present_answer(state.upstream_output)
        yield draft(
            node,
            TraceKind.NODE_COMPLETED,
            titled(node, "完成"),
            detail=answer,
            output=answer,
        )
