from collections.abc import AsyncIterator

from xunji.contracts.errors import ToolError
from xunji.contracts.graph import NodeType, WorkflowNode
from xunji.contracts.trace import ToolCallView, TraceEvent, TraceKind
from xunji.engine.state import ExecutionState
from xunji.engine.support import draft
from xunji.engine.template import render_user_block
from xunji.engine.text import node_label, optional_float
from xunji.kernel.context import ContextBuilder
from xunji.kernel.decision import ModelDecision, RuleDecision
from xunji.kernel.dispatcher import Dispatcher
from xunji.kernel.executor import Executor
from xunji.kernel.models import KernelSignal, TaskInput
from xunji.kernel.prompt import PromptBuilder
from xunji.kernel.runtime import Runtime

_DEFAULT_PROMPT = (
    "你是教学用的智能体。先思考，再决定要不要调用工具。"
    "遇到算术必须调用 calculator，不要心算。拿到观察结果后，用一句话给出最终回答。"
)


class AgentExecutor:
    """Canvas node that runs the shared kernel. The loop lives in Runtime."""

    node_type = NodeType.AGENT

    async def execute(
        self, node: WorkflowNode, state: ExecutionState
    ) -> AsyncIterator[TraceEvent]:
        tool_names = node.data.get("tool_names") or []
        if not isinstance(tool_names, list) or not all(isinstance(name, str) and name for name in tool_names):
            raise ToolError("Agent 节点至少要允许一个工具。")
        allowed = [name for name in tool_names if isinstance(name, str)]
        for name in allowed:
            if not state.tools.has(name):
                raise ToolError(f"未知工具：{name}")
        instructions = node.data.get("system_prompt")
        if not isinstance(instructions, str) or not instructions.strip():
            instructions = _DEFAULT_PROMPT
        requirements = node.data.get("requirements")
        constraints = node.data.get("constraints")
        max_steps = _steps(node.data.get("max_steps", 4))
        temperature = optional_float(node.data.get("temperature"))
        if temperature is None:
            temperature = state.temperature
        mode = node.data.get("decision")
        decision_mode = mode if mode in {"model", "rule"} else "model"
        prompt = PromptBuilder(instructions)
        context = ContextBuilder(prompt, state.long_term)
        if decision_mode == "rule":
            decision = RuleDecision(state.tools, allowed)
        else:
            decision = ModelDecision(
                state.model,
                context,
                state.tools,
                allowed,
                temperature=temperature,
            )
        runtime = Runtime(
            decision=decision,
            executor=Executor(Dispatcher(state.tools, allowed)),
            memory=state.long_term,
        )
        goal = render_user_block(state)
        label = node_label(node)
        async for signal in runtime.run(
            TaskInput(
                goal=goal,
                requirements=requirements if isinstance(requirements, str) else "",
                constraints=constraints if isinstance(constraints, str) else "",
                max_steps=max_steps,
            )
        ):
            event = _to_trace(node, label, signal)
            if event is not None:
                yield event


def _to_trace(node, label: str, signal: KernelSignal) -> TraceEvent | None:
    if signal.kind == "exchange":
        return draft(
            node,
            TraceKind.MODULE,
            signal.summary,
            detail=signal.summary,
            output={"module": signal.module, "summary": signal.summary, "data": signal.data},
        )
    if signal.kind == "thought":
        return draft(
            node,
            TraceKind.THOUGHT,
            f"{label} · 第 {signal.step} 轮 · 思考",
            thought=signal.thought or "这一轮没有单独的思考文本。",
            iteration=signal.step,
        )
    if signal.kind == "action":
        return draft(
            node,
            TraceKind.TOOL_CALL,
            f"{label} · 第 {signal.step} 轮 · 行动",
            tool_call=ToolCallView(name=signal.action_name, arguments=signal.arguments),
            iteration=signal.step,
        )
    if signal.kind == "observation":
        return draft(
            node,
            TraceKind.OBSERVATION,
            f"{label} · 第 {signal.step} 轮 · 观察",
            observation=signal.observation,
            iteration=signal.step,
        )
    if signal.kind == "answer":
        return draft(
            node,
            TraceKind.NODE_COMPLETED,
            f"{label} · 最终回答",
            detail=signal.answer,
            output=signal.answer,
        )
    return None


def _steps(value: object) -> int:
    try:
        parsed = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 4
    return max(1, min(parsed, 6))
