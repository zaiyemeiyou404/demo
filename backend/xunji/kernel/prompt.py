"""Prompt owns how to answer. It does not store what already happened."""

from xunji.kernel.models import TaskState


class PromptBuilder:
    def __init__(self, instructions: str) -> None:
        self._instructions = instructions.strip()

    def build(self, state: TaskState) -> str:
        parts = [self._instructions] if self._instructions else []
        if state.requirements.strip():
            parts.append(f"要求：{state.requirements.strip()}")
        if state.constraints.strip():
            parts.append(f"约束：{state.constraints.strip()}")
        parts.append(f"这是第 {state.step} 步，上限 {state.max_steps} 步。")
        return "\n".join(parts)
