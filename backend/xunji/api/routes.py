import asyncio
import contextlib
import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from xunji.api.schemas import CreateRunRequest
from xunji.canvas import example_graphs
from xunji.kernel.catalog import architecture_catalog
from xunji.contracts.errors import GraphValidationError, ModelError
from xunji.runs.service import RunService
from xunji.settings import Settings
from xunji.tools.registry import ToolRegistry

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "xunji"}


@router.get("/meta")
def meta(request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    return {
        "node_types": ["input", "llm", "agent", "tool", "branch", "memory", "end"],
        "providers": [
            {"id": "mock", "label": "模拟模型"},
            {"id": "openai_compatible", "label": "OpenAI 兼容接口"},
        ],
        "defaults": {
            "openai_base_url": settings.openai_base_url,
            "openai_model": settings.openai_model,
        },
    }


@router.get("/architecture")
def architecture() -> dict[str, object]:
    return architecture_catalog()


@router.get("/examples")
def examples() -> list[dict[str, object]]:
    return [graph.model_dump(mode="json") for graph in example_graphs()]


@router.get("/tools")
def tools(request: Request) -> list[dict[str, object]]:
    registry: ToolRegistry = request.app.state.tools
    return [spec.model_dump(mode="json") for spec in registry.list_specs()]


@router.post("/runs", status_code=201)
async def create_run(body: CreateRunRequest, request: Request) -> dict[str, str]:
    service: RunService = request.app.state.runs
    try:
        record = service.start(body)
    except GraphValidationError as exc:
        raise HTTPException(status_code=422, detail={"errors": exc.messages}) from exc
    except ModelError as exc:
        raise HTTPException(status_code=422, detail={"errors": [str(exc)]}) from exc
    return {"id": record.id, "status": record.status.value}


@router.get("/runs/{run_id}")
async def get_run(run_id: str, request: Request) -> dict[str, object]:
    service: RunService = request.app.state.runs
    snapshot = await service.snapshot(run_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="找不到这次运行")
    return snapshot


@router.get("/runs/{run_id}/events")
async def stream_run(run_id: str, request: Request) -> StreamingResponse:
    service: RunService = request.app.state.runs
    if service.get(run_id) is None:
        raise HTTPException(status_code=404, detail="找不到这次运行")

    async def generate():
        queue: asyncio.Queue[tuple[str, object]] = asyncio.Queue()

        async def pump() -> None:
            try:
                async for event in service.subscribe(run_id):
                    await queue.put(("event", event))
            except Exception as exc:
                await queue.put(("error", str(exc)))
            finally:
                await queue.put(("end", None))

        task = asyncio.create_task(pump())
        try:
            while True:
                try:
                    kind, payload = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                if kind == "end":
                    record = await service.snapshot(run_id)
                    done = {
                        "status": record["status"] if record else "failed",
                        "final_output": record["final_output"] if record else None,
                        "error": record["error"] if record else None,
                    }
                    yield f"event: done\ndata: {json.dumps(done, ensure_ascii=False)}\n\n"
                    break
                if kind == "error":
                    done = {"status": "failed", "final_output": None, "error": payload}
                    yield f"event: done\ndata: {json.dumps(done, ensure_ascii=False)}\n\n"
                    break
                yield f"event: trace\ndata: {payload.model_dump_json(exclude_none=True)}\n\n"  # type: ignore[union-attr]
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
