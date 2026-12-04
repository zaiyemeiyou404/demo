from collections import defaultdict, deque
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Any

from xunji.contracts.errors import GraphValidationError
from xunji.contracts.graph import NodeType, WorkflowEdge, WorkflowGraph
from xunji.contracts.memory import MemoryStore
from xunji.contracts.model import ChatModel
from xunji.contracts.tools import ToolLookup
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.registry import NodeExecutorRegistry
from xunji.kernel.memory import LongTermMemory
from xunji.engine.state import ExecutionState
from xunji.engine.text import node_label
from xunji.engine.validate import validate_graph


async def execute_graph(
    graph: WorkflowGraph,
    *,
    user_input: str,
    model: ChatModel,
    tools: ToolLookup,
    memory: MemoryStore,
    executors: NodeExecutorRegistry,
    long_term: LongTermMemory | None = None,
    temperature: float | None = None,
    max_steps: int = 24,
) -> AsyncIterator[TraceEvent]:
    """Walk one active path from each input node.

    Fan-out runs each successor in order. There is no join: a node with two
    parents runs once per arrival, and a visit cap stops cycles. A branch
    selects the outgoing edge whose source handle is `true` or `false`.
    """

    problems = validate_graph(graph, tools)
    if problems:
        raise GraphValidationError(problems)

    nodes = {node.id: node for node in graph.nodes}
    outgoing: dict[str, list[WorkflowEdge]] = defaultdict(list)
    incoming: dict[str, int] = defaultdict(int)
    for edge in graph.edges:
        outgoing[edge.source].append(edge)
        incoming[edge.target] += 1

    starts = [
        node for node in graph.nodes if node.type == NodeType.INPUT and incoming[node.id] == 0
    ]
    if not starts:
        starts = [node for node in graph.nodes if node.type == NodeType.INPUT]

    state = ExecutionState(
        user_input=user_input,
        model=model,
        tools=tools,
        memory=memory,
        long_term=long_term,
        temperature=temperature,
    )
    queue: deque[tuple[str, Any]] = deque((node.id, None) for node in starts)
    visits: dict[str, int] = defaultdict(int)
    seq = 0
    steps = 0
    reached_end = False
    final_output: str | None = None
    status = "succeeded"

    def stamp(event: TraceEvent) -> TraceEvent:
        nonlocal seq
        seq += 1
        event.seq = seq
        event.at = datetime.now(timezone.utc).isoformat()
        return event

    while queue:
        node_id, upstream = queue.popleft()
        steps += 1
        node = nodes[node_id]
        if steps > max_steps or visits[node_id] >= 3:
            status = "failed"
            yield stamp(
                TraceEvent(
                    kind=TraceKind.NODE_ERROR,
                    node_id=node.id,
                    node_type=node.type.value,
                    title=f"{node_label(node)} · 已停止",
                    detail="步数或重复次数超过上限，已停止。检查图里是否有环。",
                )
            )
            break

        visits[node_id] += 1
        state.upstream_output = upstream
        yield stamp(
            TraceEvent(
                kind=TraceKind.NODE_STARTED,
                node_id=node.id,
                node_type=node.type.value,
                title=f"{node_label(node)} · 开始",
            )
        )
        completed = False
        try:
            executor = executors.get(node.type)
            execute = getattr(executor, "execute")
            async for event in execute(node, state):
                event.node_id = node.id
                event.node_type = node.type.value
                yield stamp(event)
                if event.kind != TraceKind.NODE_COMPLETED:
                    continue
                completed = True
                state.outputs[node.id] = event.output
                if node.type == NodeType.END:
                    reached_end = True
                    final_output = "" if event.output is None else str(event.output)
                for edge in outgoing.get(node.id, []):
                    if _handle_matches(edge, event.handle):
                        queue.append((edge.target, event.output))
                break
            if not completed:
                raise RuntimeError("节点没有返回完成事件")
        except Exception as exc:
            status = "failed"
            yield stamp(
                TraceEvent(
                    kind=TraceKind.NODE_ERROR,
                    node_id=node.id,
                    node_type=node.type.value,
                    title=f"{node_label(node)} · 失败",
                    detail=str(exc),
                )
            )
            break

    detail = None
    if status == "succeeded" and not reached_end:
        status = "failed"
        detail = "没有走到结束节点。从输入沿连线检查，分支的「是 / 否」是否都连了出去。"

    yield stamp(
        TraceEvent(
            kind=TraceKind.RUN_COMPLETED,
            node_id="",
            node_type="run",
            title="执行结束" if status == "succeeded" else "执行失败",
            detail=detail,
            output=final_output,
            run_status=status,
        )
    )


def _handle_matches(edge: WorkflowEdge, handle: str | None) -> bool:
    source = edge.source_handle or None
    chosen = handle or None
    if source == "out":
        source = None
    if chosen == "out":
        chosen = None
    if chosen is None:
        return source is None
    return source == chosen
