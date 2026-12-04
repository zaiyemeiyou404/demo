"""Deterministic model used by the teaching graphs.

The cues below are ordinary phrases in the example prompts. A real model
ignores them. The mock uses them so the first run is stable without a GPU.
Arithmetic still triggers a calculator call whenever that tool is offered,
regardless of the prompt.
"""

import json
import re
from typing import Any

from xunji.contracts.model import ChatMessage, ModelTurn, ToolCall
from xunji.contracts.tools import ToolSpec
from xunji.tools.calculator import evaluate

_CHARS = set("0123456789.+-*/() ")


class MockChatModel:
    async def complete(
        self,
        messages: list[ChatMessage],
        *,
        tools: list[ToolSpec] | None = None,
        temperature: float | None = None,
    ) -> ModelTurn:
        del temperature
        system = "\n".join(message.content for message in messages if message.role == "system")
        user = "\n".join(message.content for message in messages if message.role == "user")
        tool_messages = [message.content for message in messages if message.role == "tool"]
        names = {tool.name for tool in tools or []}

        if tool_messages:
            number = _result_number(tool_messages[-1])
            shown = number if number is not None else tool_messages[-1]
            return ModelTurn(
                thought="工具已经给出观察结果，我用它回答，不再继续调用。",
                content=f"计算结果是 {shown}。",
            )

        expression = extract_expression(user)
        if _wants_route(system):
            return _route(user, expression)
        if expression and "calculator" in names:
            return ModelTurn(
                thought="这是算术问题。我不应心算，而要调用计算器。",
                content="",
                tool_calls=[
                    ToolCall(
                        id="call_mock_calc",
                        name="calculator",
                        arguments={"expression": expression},
                    )
                ],
            )
        if "工具观察" in system:
            number = _result_number(user)
            if number is not None:
                return ModelTurn(
                    thought="上一步的工具观察里已经有数值，我用它回答原来的问题。",
                    content=f"结果是 {number}。",
                )
        if "短期记忆" in system:
            return _memory_turn(messages)
        return ModelTurn(
            thought="模拟模型没有调用真实权重。它留下这段思考，好让轨迹上能看见推理这一步。",
            content=direct_answer(user),
        )


def extract_expression(text: str) -> str | None:
    normalized = (
        text.replace("×", "*").replace("÷", "/").replace("（", "(").replace("）", ")")
    )
    best: str | None = None
    index = 0
    while index < len(normalized):
        if normalized[index] not in _CHARS:
            index += 1
            continue
        end = index
        while end < len(normalized) and normalized[end] in _CHARS:
            end += 1
        candidate = _longest_evaluable(normalized[index:end])
        if candidate and (best is None or len(candidate) > len(best)):
            best = candidate
        index = max(end, index + 1)
    return best


def direct_answer(text: str) -> str:
    if "智能体" in text:
        return (
            "智能体是一个会根据目标做决定的程序：它观察当前情况，必要时调用工具，"
            "再根据工具返回的结果决定下一步，而不是只生成一段静态文本。"
        )
    if "短期记忆" in text or "记忆" in text:
        return (
            "短期记忆保存这一次运行里刚刚得到的信息，供后面的节点使用。"
            "它和模型这一次调用能看见的上下文不是一回事：上下文是提示词，记忆是工作流显式写下的状态。"
        )
    question = _question_line(text)
    if not question:
        return "模拟模型收到了空问题。先在输入里写一句话，再运行一次。"
    return f"这是模拟模型的回答，用来把执行轨迹走通。你问的是：「{question}」"


def _route(user: str, expression: str | None) -> ModelTurn:
    if expression:
        payload = {
            "thought": "问题里有算术表达式，应该交给计算器。",
            "route": "calculate",
            "expression": expression,
            "answer": "",
        }
        return ModelTurn(thought=payload["thought"], content=json.dumps(payload, ensure_ascii=False))
    answer = direct_answer(user)
    payload = {
        "thought": "这个问题不需要工具，可以直接回答。",
        "route": "answer",
        "expression": "",
        "answer": answer,
    }
    return ModelTurn(thought=str(payload["thought"]), content=json.dumps(payload, ensure_ascii=False))


def _memory_turn(messages: list[ChatMessage]) -> ModelTurn:
    snapshot = ""
    for message in messages:
        if message.role == "system" and "当前短期记忆" in message.content:
            snapshot = message.content.split("当前短期记忆：", 1)[-1].strip()
            break
    if not snapshot:
        content = "这次运行的短期记忆还是空的，后面的节点没有东西可以读。"
    else:
        content = f"我读到了这次运行记下的内容。{snapshot}"
    return ModelTurn(thought="短期记忆里已经有前面节点写下的内容，我根据它来回答。", content=content)


def _wants_route(system: str) -> bool:
    return "route" in system and "expression" in system


def _result_number(text: str) -> str | None:
    matched = re.search(r'"result"\s*:\s*(-?\d+(?:\.\d+)?)', text)
    if matched:
        return _tidy(matched.group(1))
    matched = re.search(r"=\s*(-?\d+(?:\.\d+)?)", text)
    if matched:
        return _tidy(matched.group(1))
    return None


def _tidy(raw: str) -> str:
    value = float(raw)
    if value.is_integer():
        return str(int(value))
    return str(value)


def _question_line(user: str) -> str:
    for line in user.splitlines():
        if line.startswith("用户问题："):
            return line.removeprefix("用户问题：").strip()[:180]
    for line in user.splitlines():
        if line.strip():
            return line.strip()[:180]
    return user.strip()[:180]


def _longest_evaluable(chunk: str) -> str | None:
    compact = "".join(chunk.split())
    if len(compact) < 3 or len(compact) > 80:
        return None
    if not re.search(r"\d", compact) or not re.search(r"[+\-*/]", compact):
        return None
    if _safe(compact):
        return compact
    for length in range(len(compact) - 1, 2, -1):
        for start in range(0, len(compact) - length + 1):
            piece = compact[start : start + length]
            if _safe(piece):
                return piece
    return None


def _safe(expression: str) -> bool:
    if not re.fullmatch(r"[0-9.+\-*/()]+", expression):
        return False
    try:
        evaluate(expression)
    except Exception:
        return False
    return True
