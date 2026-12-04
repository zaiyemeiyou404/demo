import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from xunji.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", timeout=30) as http:
        yield http


async def test_health_examples_and_tools(client: AsyncClient) -> None:
    health = await client.get("/api/health")
    assert health.status_code == 200
    examples = (await client.get("/api/examples")).json()
    assert {item["id"] for item in examples} >= {
        "example-branch",
        "example-tool-loop",
        "example-memory",
        "example-chat",
    }
    tools = (await client.get("/api/tools")).json()
    assert "calculator" in {item["name"] for item in tools}
    meta = (await client.get("/api/meta")).json()
    assert "openai_base_url" in meta["defaults"]
    assert "api_key" not in meta["defaults"]


async def test_run_branch_example_and_read_it_back(client: AsyncClient) -> None:
    examples = (await client.get("/api/examples")).json()
    graph = next(item for item in examples if item["id"] == "example-branch")
    created = await client.post(
        "/api/runs",
        json={
            "graph": graph,
            "user_input": graph["sample_input"],
            "model": {"provider": "mock"},
            "pace_ms": 0,
        },
    )
    assert created.status_code == 201
    run_id = created.json()["id"]
    body = None
    for _ in range(50):
        body = (await client.get(f"/api/runs/{run_id}")).json()
        if body["status"] in {"succeeded", "failed"}:
            break
        await asyncio.sleep(0.02)
    assert body is not None
    assert body["status"] == "succeeded"
    assert body["final_output"] == "结果是 99。"
    kinds = [event["kind"] for event in body["events"]]
    assert "thought" in kinds
    assert "tool_call" in kinds
    assert "observation" in kinds
    assert "branch" in kinds


async def test_unknown_tool_is_rejected_before_a_run_starts(client: AsyncClient) -> None:
    examples = (await client.get("/api/examples")).json()
    graph = next(item for item in examples if item["id"] == "example-branch")
    for node in graph["nodes"]:
        if node["id"] == "calc":
            node["data"]["tool_name"] = "not-a-tool"
    response = await client.post(
        "/api/runs",
        json={"graph": graph, "user_input": "1 + 1", "model": {"provider": "mock"}},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["errors"]


async def test_sse_stream_ends_with_done(client: AsyncClient) -> None:
    examples = (await client.get("/api/examples")).json()
    graph = next(item for item in examples if item["id"] == "example-chat")
    created = await client.post(
        "/api/runs",
        json={
            "graph": graph,
            "user_input": graph["sample_input"],
            "model": {"provider": "mock"},
            "pace_ms": 0,
        },
    )
    run_id = created.json()["id"]
    body = ""
    async with client.stream("GET", f"/api/runs/{run_id}/events") as response:
        assert response.status_code == 200
        async for chunk in response.aiter_text():
            body += chunk
            if "event: done" in body:
                break
    assert "event: trace" in body
    assert "run_completed" in body
    assert '"status": "succeeded"' in body or '"status":"succeeded"' in body
