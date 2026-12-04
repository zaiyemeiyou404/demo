from xunji.contracts.memory import MemoryEntry


class InRunMemory:
    """Short-term memory that lives only for one run, in this process."""

    def __init__(self) -> None:
        self._items: list[MemoryEntry] = []

    def write(self, key: str, value: str) -> MemoryEntry:
        self._items = [entry for entry in self._items if entry.key != key]
        entry = MemoryEntry(key=key, value=value)
        self._items.append(entry)
        return entry

    def read(self, key: str | None = None) -> list[MemoryEntry]:
        if key is None:
            return list(self._items)
        return [entry for entry in self._items if entry.key == key]

    def render(self) -> str:
        return "\n".join(f"- {entry.key}: {entry.value}" for entry in self._items)
