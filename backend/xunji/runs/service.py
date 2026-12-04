import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from enum import Enum

from xunji.adapters.factory import build_model
from xunji.api.schemas import CreateRunRequest
from xunji.contracts.errors import GraphValidationError, ModelError
from xunji.contracts.trace import TraceEvent, TraceKind
from xunji.engine import NodeExecutorRegistry, execute_graph
from xunji.engine.validate import validate_graph
from xunji.kernel.memory import LongTermMemory
from xunji.memory import InRunMemory
from xunji.settings import Settings
from xunji.tools.registry import ToolRegistry

logger = logging.getLogger("xunji.runs")


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass
class RunRecord:
    id: str
    status: RunStatus = RunStatus.PENDING
    events: list[TraceEvent] = field(default_factory=list)
    final_output: str | None = None
    error: str | None = None
    provider: str = "mock"
    model_name: str | None = None
    subscribers: list[asyncio.Queue[TraceEvent | None]] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def view(self) -> dict[str, object]:
        return {
            "id": self.id,
            "status": self.status.value,
            "final_output": self.final_output,
            "error": self.error,
            "provider": self.provider,
            "model": self.model_name,
            "events": [event.model_dump(mode="json", exclude_none=True) for event in self.events],
        }


class RunService:
    def __init__(
        self,
        *,
        executors: NodeExecutorRegistry,
        tools: ToolRegistry,
        settings: Settings,
        long_term: LongTermMemory | None = None,
    ) -> None:
        self._executors = executors
        self._tools = tools
        self._settings = settings
        self._long_term = long_term
        self._runs: dict[str, RunRecord] = {}

    def start(self, request: CreateRunRequest) -> RunRecord:
        problems = validate_graph(request.graph, self._tools)
        if problems:
            raise GraphValidationError(problems)
        try:
            model = build_model(
                provider=request.model.provider,
                settings=self._settings,
                base_url=request.model.base_url,
                api_key=request.model.api_key,
                model=request.model.model,
            )
        except ModelError:
            raise
        record = RunRecord(
            id=uuid.uuid4().hex[:12],
            provider=request.model.provider,
            model_name=request.model.model,
        )
        self._runs[record.id] = record
        while len(self._runs) > 30:
            oldest = next(iter(self._runs))
            if oldest == record.id:
                break
            self._runs.pop(oldest, None)
        task = asyncio.create_task(self._execute(record, request, model))
        task.add_done_callback(_consume_task_error)
        return record

    def get(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    async def snapshot(self, run_id: str) -> dict[str, object] | None:
        record = self._runs.get(run_id)
        if record is None:
            return None
        async with record.lock:
            return record.view()

    async def subscribe(self, run_id: str):
        record = self._runs.get(run_id)
        if record is None:
            raise KeyError(run_id)
        async with record.lock:
            snapshot = list(record.events)
            if record.status in {RunStatus.SUCCEEDED, RunStatus.FAILED}:
                queue = None
            else:
                queue = asyncio.Queue[TraceEvent | None]()
                record.subscribers.append(queue)
        for event in snapshot:
            yield event
        if queue is None:
            return
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            async with record.lock:
                if queue in record.subscribers:
                    record.subscribers.remove(queue)

    async def _execute(self, record: RunRecord, request: CreateRunRequest, model: object) -> None:
        async with record.lock:
            record.status = RunStatus.RUNNING
        try:
            async for event in execute_graph(
                request.graph,
                user_input=request.user_input,
                model=model,  # type: ignore[arg-type]
                tools=self._tools,
                memory=InRunMemory(),
                executors=self._executors,
                long_term=self._long_term,
                temperature=request.model.temperature,
                max_steps=self._settings.max_steps,
            ):
                await self._publish(record, event)
                if request.pace_ms:
                    await asyncio.sleep(request.pace_ms / 1000)
        except Exception as exc:
            logger.exception("run %s failed", record.id)
            record.error = str(exc)
            await self._publish(
                record,
                TraceEvent(
                    kind=TraceKind.NODE_ERROR,
                    node_id="",
                    node_type="run",
                    title="执行失败",
                    detail=str(exc),
                ),
            )
            await self._publish(
                record,
                TraceEvent(
                    kind=TraceKind.RUN_COMPLETED,
                    node_id="",
                    node_type="run",
                    title="执行失败",
                    detail=str(exc),
                    run_status="failed",
                ),
            )
        finally:
            await self._close(record)

    async def _publish(self, record: RunRecord, event: TraceEvent) -> None:
        async with record.lock:
            if event.seq <= 0:
                event.seq = len(record.events) + 1
            record.events.append(event)
            if event.kind == TraceKind.NODE_ERROR and event.detail:
                record.error = event.detail
            elif event.kind == TraceKind.NODE_COMPLETED and event.node_type == "end":
                record.final_output = "" if event.output is None else str(event.output)
            elif event.kind == TraceKind.RUN_COMPLETED:
                record.status = (
                    RunStatus.SUCCEEDED if event.run_status == "succeeded" else RunStatus.FAILED
                )
                if isinstance(event.output, str):
                    record.final_output = event.output
                if event.detail and record.error is None and event.run_status != "succeeded":
                    record.error = event.detail
            for subscriber in record.subscribers:
                subscriber.put_nowait(event)

    async def _close(self, record: RunRecord) -> None:
        async with record.lock:
            if record.status not in {RunStatus.SUCCEEDED, RunStatus.FAILED}:
                record.status = RunStatus.FAILED
            queues = list(record.subscribers)
            record.subscribers.clear()
            for subscriber in queues:
                subscriber.put_nowait(None)


def _consume_task_error(task: asyncio.Task[None]) -> None:
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        logger.error("run task ended with %s", error)
