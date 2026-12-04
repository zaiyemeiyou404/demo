from xunji.contracts.graph import NodeType, Position, WorkflowEdge, WorkflowGraph, WorkflowNode
from xunji.contracts.trace import TraceEvent
from xunji.engine import build_executor_registry, execute_graph
from xunji.memory import InRunMemory
from xunji.tools import build_default_registry


def node(node_id: str, node_type: NodeType, **data: object) -> WorkflowNode:
    return WorkflowNode(
        id=node_id,
        type=node_type,
        position=Position(x=0, y=0),
        data=dict(data),
    )


def edge(source: str, target: str, handle: str | None = None) -> WorkflowEdge:
    return WorkflowEdge(
        id=f"{source}-{target}-{handle or 'next'}",
        source=source,
        target=target,
        source_handle=handle,
    )


def make_graph(nodes: list[WorkflowNode], edges: list[WorkflowEdge]) -> WorkflowGraph:
    return WorkflowGraph(id="t", name="t", nodes=nodes, edges=edges)


async def collect(graph: WorkflowGraph, user_input: str, **kwargs: object) -> list[TraceEvent]:
    events: list[TraceEvent] = []
    async for event in execute_graph(
        graph,
        user_input=user_input,
        model=kwargs.get("model"),  # type: ignore[arg-type]
        tools=kwargs.get("tools") or build_default_registry(),  # type: ignore[arg-type]
        memory=kwargs.get("memory") or InRunMemory(),  # type: ignore[arg-type]
        executors=kwargs.get("executors") or build_executor_registry(),  # type: ignore[arg-type]
    ):
        events.append(event)
    return events
