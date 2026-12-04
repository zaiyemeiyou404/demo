import re
from typing import Any

from xunji.engine.state import ExecutionState
from xunji.engine.text import dig, format_output

_WHOLE = re.compile(r"^\s*\{\{\s*([^{}]+?)\s*\}\}\s*$")
_PART = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def resolve_templates(value: Any, state: ExecutionState) -> Any:
    """Replace `{{input}}`, `{{output.field}}`, `{{memory.key}}`, `{{node.id.output}}`."""

    if isinstance(value, str):
        whole = _WHOLE.fullmatch(value)
        if whole:
            return _lookup(state, whole.group(1).strip())
        return _PART.sub(
            lambda match: format_output(_lookup(state, match.group(1).strip())),
            value,
        )
    if isinstance(value, dict):
        return {key: resolve_templates(item, state) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_templates(item, state) for item in value]
    return value


def render_user_block(state: ExecutionState) -> str:
    upstream = format_output(state.upstream_output).strip()
    if not upstream or upstream == state.user_input:
        return state.user_input
    return f"用户问题：{state.user_input}\n上一步输出：{upstream}"


def _lookup(state: ExecutionState, path: str) -> Any:
    found = _find(state, path)
    return "" if found is None else found


def _find(state: ExecutionState, path: str) -> Any:
    if path in {"input", "question"}:
        return state.user_input
    if path in {"upstream", "output"}:
        return state.upstream_output
    if path.startswith("output.") or path.startswith("upstream."):
        return dig(state.upstream_output, path.split(".", 1)[1])
    if path.startswith("memory."):
        key = path.split(".", 1)[1]
        entries = state.memory.read(key)
        return entries[-1].value if entries else None
    if path.startswith("node."):
        parts = path.split(".")
        if len(parts) < 3 or parts[2] != "output":
            return None
        value = state.outputs.get(parts[1])
        if len(parts) == 3:
            return value
        return dig(value, ".".join(parts[3:]))
    return None
