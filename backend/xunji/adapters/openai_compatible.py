import json
import re
from typing import Any

import httpx

from xunji.contracts.errors import ModelError
from xunji.contracts.model import ChatMessage, ModelTurn, ToolCall
from xunji.contracts.tools import ToolSpec

_THINK = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)


class OpenAICompatibleChatModel:
    """Chat Completions client for Ollama, vLLM, and other compatible servers.

    Pass an `httpx.AsyncClient` in tests. The engine never constructs this class.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 120,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._client = client

    async def complete(
        self,
        messages: list[ChatMessage],
        *,
        tools: list[ToolSpec] | None = None,
        temperature: float | None = None,
    ) -> ModelTurn:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [_serialize_message(message) for message in messages],
        }
        if tools:
            payload["tools"] = [_serialize_tool(tool) for tool in tools]
        if temperature is not None:
            payload["temperature"] = temperature
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        url = chat_completions_url(self._base_url)
        try:
            response = await self._post(url, payload, headers)
        except httpx.HTTPError as exc:
            raise ModelError(
                f"无法连接模型接口（{self._base_url}）：{exc.__class__.__name__}"
            ) from exc
        if response.status_code >= 400:
            snippet = response.text.replace("\n", " ")[:300]
            raise ModelError(f"模型接口返回 {response.status_code}：{snippet}")
        try:
            body = response.json()
        except json.JSONDecodeError as exc:
            raise ModelError("模型接口没有返回 JSON。") from exc
        if not isinstance(body, dict):
            raise ModelError("模型接口的响应不是对象。")
        return parse_chat_response(body)

    async def _post(self, url: str, payload: dict[str, Any], headers: dict[str, str]) -> httpx.Response:
        if self._client is not None:
            return await self._client.post(url, json=payload, headers=headers)
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            return await client.post(url, json=payload, headers=headers)


def chat_completions_url(base_url: str) -> str:
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def parse_chat_response(payload: dict[str, Any]) -> ModelTurn:
    choices = payload.get("choices") or []
    if not choices or not isinstance(choices, list):
        raise ModelError("模型没有返回 choices。")
    message = choices[0].get("message") or {}
    if not isinstance(message, dict):
        raise ModelError("模型返回的 message 无法读取。")
    content, tag_thought = split_thought(str(message.get("content") or ""))
    reasoning = message.get("reasoning_content") or message.get("reasoning")
    thought = reasoning.strip() if isinstance(reasoning, str) and reasoning.strip() else tag_thought
    tool_calls: list[ToolCall] = []
    for raw in message.get("tool_calls") or []:
        if not isinstance(raw, dict):
            continue
        function = raw.get("function") or {}
        if not isinstance(function, dict):
            continue
        name = function.get("name")
        if not isinstance(name, str) or not name:
            continue
        arguments = _parse_arguments(name, function.get("arguments"))
        tool_calls.append(
            ToolCall(
                id=str(raw.get("id") or f"call_{name}"),
                name=name,
                arguments=arguments,
            )
        )
    return ModelTurn(content=content, thought=thought, tool_calls=tool_calls)


def split_thought(content: str) -> tuple[str, str | None]:
    thoughts = [item.strip() for item in _THINK.findall(content) if item and item.strip()]
    cleaned = _THINK.sub("", content).strip()
    return cleaned, ("\n".join(thoughts) if thoughts else None)


def _parse_arguments(name: str, raw: Any) -> dict[str, Any]:
    if raw is None or raw == "":
        return {}
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ModelError(f"工具参数不是合法 JSON：{name}") from exc
        if not isinstance(parsed, dict):
            raise ModelError(f"工具参数必须是对象：{name}")
        return parsed
    raise ModelError(f"工具参数无法读取：{name}")


def _serialize_message(message: ChatMessage) -> dict[str, Any]:
    payload: dict[str, Any] = {"role": message.role, "content": message.content}
    if message.role == "assistant" and message.tool_calls:
        payload["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": json.dumps(call.arguments, ensure_ascii=False),
                },
            }
            for call in message.tool_calls
        ]
    if message.role == "tool":
        if message.tool_call_id:
            payload["tool_call_id"] = message.tool_call_id
        if message.name:
            payload["name"] = message.name
    return payload


def _serialize_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        },
    }
