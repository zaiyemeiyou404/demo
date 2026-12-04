"""A view of State.history. There is no second copy of the messages."""

from xunji.kernel.models import HistoryEntry, TaskState


class MessageHistory:
    def __init__(self, state: TaskState) -> None:
        self._state = state

    def append(self, entry: HistoryEntry) -> None:
        self._state.history.append(entry)

    def snapshot(self) -> list[HistoryEntry]:
        return list(self._state.history)
