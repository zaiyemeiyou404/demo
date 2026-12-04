from typing import Protocol

from pydantic import BaseModel


class MemoryEntry(BaseModel):
    key: str
    value: str


class MemoryStore(Protocol):
    """Short-term memory for a single run.

    A later backend (Redis, a file) can replace the in-process store without
    changing node executors: they only call write, read, and render.
    """

    def write(self, key: str, value: str) -> MemoryEntry: ...

    def read(self, key: str | None = None) -> list[MemoryEntry]: ...

    def render(self) -> str: ...
