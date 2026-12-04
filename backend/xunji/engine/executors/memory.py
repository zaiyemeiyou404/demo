from collections.abc import AsyncIterator

from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled
from xunji.engine.template import resolve_templates
from xunji.engine.text import format_output


class MemoryExecutor:
    node_type = NodeType.MEMORY

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        action = str(node.data.get("action") or "write")
        key = node.data.get("key")
        key = key.strip() if isinstance(key, str) and key.strip() else "note"
        if action == "write":
            template = node.data.get("value_template", "{{upstream}}")
            if not isinstance(template, str):
                template = "{{upstream}}"
            value = resolve_templates(template, state)
            text = value if isinstance(value, str) else format_output(value)
            state.memory.write(key, text)
            yield draft(
                node,
                TraceKind.MEMORY,
                titled(node, "写入"),
                detail=f"{key} = {text}",
                output=text,
            )
            yield draft(node, TraceKind.NODE_COMPLETED, titled(node, "完成"), output=text)
            return

        if action == "read":
            read_key = None if key in {"*", "all"} else key
            entries = state.memory.read(read_key)
            text = "\n".join(f"{entry.key}: {entry.value}" for entry in entries)
            yield draft(
                node,
                TraceKind.MEMORY,
                titled(node, "读取"),
                detail=text or "记忆是空的。",
                output=text,
            )
            yield draft(node, TraceKind.NODE_COMPLETED, titled(node, "完成"), output=text)
            return

        raise ValueError("记忆节点的动作必须是 write 或 read。")
