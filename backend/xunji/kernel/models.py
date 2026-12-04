"""Shared values that move between Runtime, State, Decision, and Executor."""

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class TaskInput:
    """What Input hands the runtime: the goal, and optional requirements or constraints."""

    goal: str
    requirements: str = ""
    constraints: str = ""
    max_steps: int = 4


@dataclass
class Action:
    thought: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class Finish:
    thought: str
    answer: str


DecisionResult = Action | Finish


@dataclass
class HistoryEntry:
    step: int
    thought: str = ""
    action_name: str | None = None
    arguments: dict[str, Any] | None = None
    observation: str | None = None
    answer: str | None = None


@dataclass
class TaskState:
    """Progress of this task only. Long-term Memory is a different store."""

    goal: str
    requirements: str = ""
    constraints: str = ""
    status: Literal["running", "finished", "failed", "limited"] = "running"
    step: int = 0
    max_steps: int = 4
    history: list[HistoryEntry] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    observations: list[str] = field(default_factory=list)
    error: str | None = None

    def snapshot(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "status": self.status,
            "step": self.step,
            "max_steps": self.max_steps,
            "decisions": list(self.decisions),
            "observations": list(self.observations),
            "history_length": len(self.history),
        }


@dataclass
class TaskOutput:
    answer: str
    status: str


@dataclass
class KernelSignal:
    """One thing the runtime wants the canvas trace, or the teaching view, to see."""

    kind: Literal["exchange", "thought", "action", "observation", "answer"]
    step: int = 0
    thought: str = ""
    action_name: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)
    observation: str = ""
    answer: str = ""
    module: str = ""
    summary: str = ""
    data: dict[str, Any] = field(default_factory=dict)
