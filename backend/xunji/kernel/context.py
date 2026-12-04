"""Assembles one turn's model input. It does not write State."""

from dataclasses import dataclass, field

from xunji.contracts.model import ChatMessage, ToolCall
from xunji.kernel.history import MessageHistory
from xunji.kernel.memory import LongTermMemory, MemoryHit
from xunji.kernel.models import TaskState
from xunji.kernel.prompt import PromptBuilder


@dataclass
class BuiltContext:
    messages: list[ChatMessage]
    instructions: str
    memory_hits: list[MemoryHit] = field(default_factory=list)


class IdentityPolicy:
    """Extension point: compress or truncate the model input. This one leaves it alone."""

    def apply(self, messages: list[ChatMessage]) -> list[ChatMessage]:
        return messages


class ContextBuilder:
    def __init__(
        self,
        prompt: PromptBuilder,
        memory: LongTermMemory | None = None,
        policy: IdentityPolicy | None = None,
    ) -> None:
        self._prompt = prompt
        self._memory = memory
        self._policy = policy or IdentityPolicy()

    def build(self, state: TaskState) -> BuiltContext:
        instructions = self._prompt.build(state)
        hits = self._memory.retrieve(state.goal) if self._memory else []
        messages = [ChatMessage(role="system", content=instructions)]
        if hits:
            rendered = "\n".join(f"- {hit.key}: {hit.value}" for hit in hits)
            messages.append(ChatMessage(role="system", content=f"长期记忆：\n{rendered}"))
        messages.append(ChatMessage(role="user", content=state.goal))
        for entry in MessageHistory(state).snapshot():
            if entry.action_name:
                messages.append(
                    ChatMessage(
                        role="assistant",
                        content=entry.thought,
                        tool_calls=[
                            ToolCall(
                                id=f"step-{entry.step}",
                                name=entry.action_name,
                                arguments=entry.arguments or {},
                            )
                        ],
                    )
                )
                messages.append(
                    ChatMessage(
                        role="tool",
                        content=entry.observation or "",
                        name=entry.action_name,
                        tool_call_id=f"step-{entry.step}",
                    )
                )
        return BuiltContext(
            messages=self._policy.apply(messages),
            instructions=instructions,
            memory_hits=hits,
        )
