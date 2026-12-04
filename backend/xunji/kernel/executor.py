"""Performs one Action. Tool actions go through the Dispatcher."""

from dataclasses import dataclass
from typing import Any

from xunji.kernel.dispatcher import Dispatcher
from xunji.kernel.models import Action


@dataclass
class ExecutionResult:
    output: str
    data: dict[str, Any] | None = None


class Executor:
    def __init__(self, dispatcher: Dispatcher) -> None:
        self._dispatcher = dispatcher

    async def execute(self, action: Action) -> ExecutionResult:
        result = await self._dispatcher.dispatch(action.name, action.arguments)
        return ExecutionResult(output=result.output, data=result.data if isinstance(result.data, dict) else None)
