"""Decision chooses Action or Finish. It never executes a tool."""

from typing import Protocol

from xunji.contracts.model import ChatModel
from xunji.contracts.tools import ToolLookup, ToolSpec
from xunji.kernel.context import BuiltContext, ContextBuilder
from xunji.kernel.models import Action, DecisionResult, Finish, TaskState


class Decision(Protocol):
    async def decide(self, state: TaskState) -> tuple[DecisionResult, BuiltContext | None]: ...


class RuleDecision:
    """Same decide(state) contract as the model, using fixed rules instead of an LLM."""

    def __init__(self, tools: ToolLookup, allowed: list[str]) -> None:
        self._tools = tools
        self._allowed = allowed

    async def decide(self, state: TaskState) -> tuple[DecisionResult, BuiltContext | None]:
        from xunji.adapters.mock_model import extract_expression

        if state.observations:
            observation = state.observations[-1]
            number = _number_from_observation(observation)
            answer = f"计算结果是 {number}。" if number else f"观察结果是：{observation}"
            return Finish(thought="规则：已经有观察，可以结束。", answer=answer), None
        expression = extract_expression(state.goal)
        if expression and "calculator" in self._allowed and self._tools.has("calculator"):
            return (
                Action(
                    thought="规则：问题里有算术，交给计算器，不要心算。",
                    name="calculator",
                    arguments={"expression": expression},
                ),
                None,
            )
        return Finish(thought="规则：没有需要调用的工具。", answer=state.goal), None


class ModelDecision:
    """Reads Context and tool definitions, then returns Action or Finish."""

    def __init__(
        self,
        model: ChatModel,
        context: ContextBuilder,
        tools: ToolLookup,
        allowed: list[str],
        temperature: float | None = None,
    ) -> None:
        self._model = model
        self._context = context
        self._tools = tools
        self._allowed = allowed
        self._temperature = temperature

    async def decide(self, state: TaskState) -> tuple[DecisionResult, BuiltContext | None]:
        built = self._context.build(state)
        definitions = _definitions(self._tools, self._allowed)
        turn = await self._model.complete(
            built.messages,
            tools=definitions or None,
            temperature=self._temperature,
        )
        from xunji.engine.text import present_answer

        thought = turn.thought or ""
        allowed = set(self._allowed)
        call = next((item for item in turn.tool_calls if item.name in allowed), None)
        if call is not None:
            return Action(thought=thought, name=call.name, arguments=call.arguments), built
        answer = present_answer(turn.content) or turn.content.strip() or "模型没有给出文字回答。"
        return Finish(thought=thought, answer=answer), built


def _definitions(tools: ToolLookup, allowed: list[str]) -> list[ToolSpec]:
    wanted = set(allowed)
    return [spec for spec in tools.list_specs() if spec.name in wanted]


def _number_from_observation(text: str) -> str | None:
    marker = text.rfind("=")
    if marker < 0:
        return None
    tail = text[marker + 1 :].strip().rstrip("。")
    return tail or None
