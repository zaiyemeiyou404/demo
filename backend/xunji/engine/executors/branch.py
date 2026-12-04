from collections.abc import AsyncIterator

from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled
from xunji.engine.text import dig, format_output


class BranchExecutor:
    node_type = NodeType.BRANCH

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        op = str(node.data.get("op") or "contains")
        path = node.data.get("path")
        path = path.strip() if isinstance(path, str) else ""
        expected = node.data.get("value")
        expected_text = "" if expected is None else str(expected)
        actual = dig(state.upstream_output, path) if path else state.upstream_output
        matched = _matches(op, actual, expected_text)
        handle = "true" if matched else "false"
        decision = "是" if matched else "否"
        shown = format_output(actual).strip() or "空"
        if len(shown) > 80:
            shown = shown[:79] + "…"
        yield draft(
            node,
            TraceKind.BRANCH,
            titled(node, decision),
            detail=f"条件 {op}，实际值 {shown}，期望 {expected_text or '空'}，走「{decision}」。",
            handle=handle,
            output={"matched": matched, "actual": actual},
        )
        yield draft(
            node,
            TraceKind.NODE_COMPLETED,
            titled(node, "完成"),
            output=state.upstream_output,
            handle=handle,
        )


def _matches(op: str, actual: object, expected: str) -> bool:
    if op == "truthy":
        return bool(actual) and actual not in ("", [], {})
    if op == "json_eq":
        if actual is None:
            return False
        return str(actual) == expected
    if op == "contains":
        return expected in format_output(actual)
    raise ValueError(f"未知分支条件：{op}")
