import json
import re
from typing import Any

from xunji.contracts.graph import NodeType, WorkflowNode

_FENCE = re.compile(r"^```[a-zA-Z0-9]*\n?|```$", re.MULTILINE)

_LABELS = {
    NodeType.INPUT: "输入",
    NodeType.LLM: "模型",
    NodeType.AGENT: "Agent",
    NodeType.TOOL: "工具",
    NodeType.BRANCH: "分支",
    NodeType.MEMORY: "记忆",
    NodeType.END: "结束",
}


def node_label(node: WorkflowNode) -> str:
    raw = node.data.get("label")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return _LABELS[node.type]


def strip_fences(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    stripped = _FENCE.sub("", stripped).strip()
    return stripped


def try_json(value: str) -> Any | None:
    text = strip_fences(value).strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None


def format_output(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def preview(value: Any, limit: int = 280) -> str:
    text = format_output(value).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def coerce_data(value: Any) -> Any:
    if isinstance(value, str):
        parsed = try_json(value)
        if isinstance(parsed, (dict, list)):
            return parsed
    return value


def dig(value: Any, path: str) -> Any:
    current = coerce_data(value)
    if not path:
        return current
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def present_answer(value: Any) -> str:
    data = coerce_data(value)
    if isinstance(data, dict):
        for key in ("answer", "text", "final", "content"):
            found = data.get(key)
            if isinstance(found, str) and found.strip():
                return found.strip()
        result = data.get("result")
        if isinstance(result, (int, float)) and not isinstance(result, bool):
            return _number_text(result)
        return format_output(data)
    if data is None:
        return ""
    return str(data)


def optional_float(value: Any) -> float | None:
    if value is None or value == "" or isinstance(value, bool):
        return None
    if not isinstance(value, (int, float, str)):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _number_text(value: int | float) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
