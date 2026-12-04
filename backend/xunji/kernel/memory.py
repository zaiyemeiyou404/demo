"""Long-term memory across tasks. State is only the current task."""

from dataclasses import dataclass


@dataclass
class MemoryHit:
    key: str
    value: str


class LongTermMemory:
    def __init__(self) -> None:
        self._items: list[MemoryHit] = []

    def store(self, key: str, value: str) -> MemoryHit:
        self._items = [item for item in self._items if item.key != key]
        hit = MemoryHit(key=key, value=value)
        self._items.append(hit)
        return hit

    def retrieve(self, query: str, limit: int = 3) -> list[MemoryHit]:
        needle = query.strip()
        if not needle:
            return []
        hits = [
            item
            for item in self._items
            if needle in item.key or needle in item.value or item.key in needle
        ]
        return hits[-limit:]

    def snapshot(self) -> list[MemoryHit]:
        return list(self._items)
