from collections.abc import AsyncIterator

from xunji.contracts.errors import ToolError
from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.model import ChatMessage, ModelTurn
from xunji.contracts.trace import ToolCallView, TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft, titled
from xunji.engine.template import render_user_block
from xunji.engine.text import optional_float, preview, strip_fences, try_json


class LlmExecutor:
    """Call the model. Optionally run a short tool loop inside this node.

    The loop is how a single LLM node shows thought → tool call → observation.
    An explicit tool node on the canvas is the other way to show the same idea.
    """

    node_type = NodeType.LLM

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        system = node.data.get("system_prompt")
        if not isinstance(system, str) or not system.strip():
            system = "你是一个用于教学演示的助手。先简要思考，再给出回答。"
        include_memory = bool(node.data.get("include_memory"))
        use_tools = bool(node.data.get("use_tools"))
        tool_names = node.data.get("tool_names") or []
        if not isinstance(tool_names, list):
            tool_names = []
        rounds_limit = _rounds(node.data.get("max_tool_rounds", 2))
        temperature = optional_float(node.data.get("temperature"))
        if temperature is None:
            temperature = state.temperature

        messages = [ChatMessage(role="system", content=system)]
        if include_memory:
            snapshot = state.memory.render().strip()
            if snapshot:
                messages.append(
                    ChatMessage(role="system", content=f"当前短期记忆：\n{snapshot}")
                )
        messages.append(ChatMessage(role="user", content=render_user_block(state)))

        specs = []
        if use_tools:
            if not tool_names:
                raise ToolError("这个模型节点开启了工具，但没有选择任何工具。")
            for name in tool_names:
                if not isinstance(name, str) or not state.tools.has(name):
                    raise ToolError(f"未知工具：{name}")
                specs.append(state.tools.get(name).spec)

        rounds = 0
        while True:
            turn = await state.model.complete(
                messages,
                tools=specs or None,
                temperature=temperature,
            )
            output, thought = _coerce(turn)
            if thought:
                yield draft(
                    node,
                    TraceKind.THOUGHT,
                    titled(node, "思考"),
                    thought=thought,
                )
            if use_tools and turn.tool_calls:
                if rounds >= rounds_limit:
                    text = turn.content.strip() or "已达到这个节点允许的工具轮数。"
                    yield draft(
                        node,
                        TraceKind.NODE_COMPLETED,
                        titled(node, "完成"),
                        detail=text,
                        output=text,
                    )
                    return
                messages.append(
                    ChatMessage(
                        role="assistant",
                        content=turn.content,
                        tool_calls=list(turn.tool_calls),
                    )
                )
                for call in turn.tool_calls:
                    yield draft(
                        node,
                        TraceKind.TOOL_CALL,
                        titled(node, "工具调用"),
                        tool_call=ToolCallView(
                            name=call.name,
                            arguments=call.arguments,
                            id=call.id,
                        ),
                    )
                    if not state.tools.has(call.name):
                        observation = f"没有名为 {call.name} 的工具。"
                    else:
                        result = await state.tools.get(call.name).invoke(call.arguments)
                        observation = result.output
                    yield draft(
                        node,
                        TraceKind.OBSERVATION,
                        titled(node, "观察"),
                        observation=observation,
                    )
                    messages.append(
                        ChatMessage(
                            role="tool",
                            content=observation,
                            name=call.name,
                            tool_call_id=call.id,
                        )
                    )
                rounds += 1
                continue

            yield draft(
                node,
                TraceKind.NODE_COMPLETED,
                titled(node, "完成"),
                detail=preview(output),
                output=output,
            )
            return


def _rounds(value: object) -> int:
    try:
        parsed = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 2
    return max(0, min(parsed, 6))


def _coerce(turn: ModelTurn) -> tuple[object, str | None]:
    content = strip_fences(turn.content)
    parsed = try_json(content)
    thought = turn.thought
    if isinstance(parsed, dict):
        embedded = parsed.get("thought")
        if thought is None and isinstance(embedded, str) and embedded.strip():
            thought = embedded.strip()
        return parsed, thought
    return content, thought
