import json

import httpx

from xunji.adapters.mock_model import MockChatModel, extract_expression
from xunji.adapters.openai_compatible import (
    OpenAICompatibleChatModel,
    chat_completions_url,
    parse_chat_response,
)
from xunji.contracts.model import ChatMessage
from xunji.contracts.tools import ToolSpec


def test_extract_expression_keeps_parentheses() -> None:
    assert extract_expression("12 * 8 + 3 等于多少？") == "12*8+3"
    assert extract_expression("(17 + 4) * 2 等于多少？") == "(17+4)*2"
    assert extract_expression("什么是智能体") is None


def test_parse_think_tags_and_tool_calls() -> None:
    turn = parse_chat_response(
        {
            "choices": [
                {
                    "message": {
                        "content": "<think>先调用工具</think>好",
                        "tool_calls": [
                            {
                                "id": "c1",
                                "type": "function",
                                "function": {
                                    "name": "calculator",
                                    "arguments": json.dumps({"expression": "1+1"}),
                                },
                            }
                        ],
                    }
                }
            ]
        }
    )
    assert turn.thought == "先调用工具"
    assert turn.content == "好"
    assert turn.tool_calls[0].name == "calculator"
    assert turn.tool_calls[0].arguments == {"expression": "1+1"}


def test_parse_reasoning_content() -> None:
    turn = parse_chat_response(
        {"choices": [{"message": {"content": "答案", "reasoning_content": "想过了"}}]}
    )
    assert turn.thought == "想过了"
    assert turn.content == "答案"


def test_chat_url_accepts_v1_base_or_full_path() -> None:
    assert chat_completions_url("http://127.0.0.1:11434/v1") == "http://127.0.0.1:11434/v1/chat/completions"
    assert (
        chat_completions_url("http://127.0.0.1:11434/v1/chat/completions")
        == "http://127.0.0.1:11434/v1/chat/completions"
    )


async def test_openai_adapter_posts_chat_completions() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content.decode())
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "本地模型的回答", "reasoning": "ok"}}]},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    model = OpenAICompatibleChatModel(
        base_url="http://ollama.local/v1",
        api_key="ollama",
        model="qwen2.5:7b",
        client=client,
    )
    turn = await model.complete(
        [ChatMessage(role="user", content="你好")],
        tools=[ToolSpec(name="echo", description="echo", parameters={"type": "object"})],
        temperature=0.2,
    )
    assert turn.content == "本地模型的回答"
    assert turn.thought == "ok"
    assert seen["path"] == "/v1/chat/completions"
    body = seen["body"]
    assert isinstance(body, dict)
    assert body["model"] == "qwen2.5:7b"
    assert body["tools"][0]["function"]["name"] == "echo"
    assert seen["auth"] == "Bearer ollama"


async def test_mock_answers_without_tools() -> None:
    turn = await MockChatModel().complete(
        [ChatMessage(role="user", content="用一句话说明什么是智能体。")]
    )
    assert "智能体" in turn.content
    assert turn.thought
