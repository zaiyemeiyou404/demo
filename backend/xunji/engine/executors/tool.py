from collections.abc import AsyncIterator

from xunji.contracts.errors import ToolError
from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import ToolCallView, TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled
from xunji.engine.template import resolve_templates


class ToolExecutor:
    node_type = NodeType.TOOL

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        name = node.data.get("tool_name")
        if not isinstance(name, str) or not state.tools.has(name):
            raise ToolError(f"未知工具：{name}")
        raw_arguments = node.data.get("arguments") or {}
        if not isinstance(raw_arguments, dict):
            raise ToolError("工具参数必须是对象，可以在值里写 {{output.field}}。")
        arguments = resolve_templates(raw_arguments, state)
        if not isinstance(arguments, dict):
            raise ToolError("工具参数必须是对象。")
        yield draft(
            node,
            TraceKind.TOOL_CALL,
            titled(node, "工具调用"),
            tool_call=ToolCallView(name=name, arguments=arguments),
        )
        result = await state.tools.get(name).invoke(arguments)
        yield draft(
            node,
            TraceKind.OBSERVATION,
            titled(node, "观察"),
            observation=result.output,
        )
        payload = result.data if result.data is not None else result.output
        yield draft(
            node,
            TraceKind.NODE_COMPLETED,
            titled(node, "完成"),
            detail=result.output,
            output=payload,
        )
