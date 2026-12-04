from typing import Any

from xunji.contracts.graph import WorkflowNode
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.text import node_label


def draft(node: WorkflowNode, kind: TraceKind, title: str, **kwargs: Any) -> TraceEvent:
    return TraceEvent(
        kind=kind,
        node_id=node.id,
        node_type=node.type.value,
        title=title,
        **kwargs,
    )


def titled(node: WorkflowNode, suffix: str) -> str:
    return f"{node_label(node)} · {suffix}"
