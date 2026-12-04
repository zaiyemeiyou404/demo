from xunji.adapters.mock_model import MockChatModel
from xunji.canvas import example_graphs
from xunji.contracts.memory import MemoryEntry
from xunji.contracts.model import ModelTurn
from xunji.contracts.tools import ToolResult, ToolSpec
from xunji.contracts.trace import TraceKind
from xunji.engine import build_executor_registry
from xunji.tools import ToolRegistry, build_default_registry
from tests.support import collect, edge, make_graph, node
from xunji.contracts.graph import NodeType


def _example(example_id: str):
    return next(graph for graph in example_graphs() if graph.id == example_id)


def _kinds(events):
    return [event.kind for event in events]


async def test_branch_example_uses_calculator_for_arithmetic() -> None:
    events = await collect(_example("example-branch"), "12 * 8 + 3 等于多少？", model=MockChatModel())
    assert events[-1].run_status == "succeeded"
    assert events[-1].output == "结果是 99。"
    assert TraceKind.THOUGHT in _kinds(events)
    assert TraceKind.TOOL_CALL in _kinds(events)
    assert TraceKind.OBSERVATION in _kinds(events)
    assert TraceKind.BRANCH in _kinds(events)
    visited = {event.node_id for event in events}
    assert "calc" in visited
    assert "end_no" not in visited
    branch = next(event for event in events if event.kind == TraceKind.BRANCH)
    assert branch.handle == "true"


async def test_branch_example_skips_tool_for_a_plain_question() -> None:
    events = await collect(_example("example-branch"), "用一句话说明什么是智能体。", model=MockChatModel())
    assert events[-1].run_status == "succeeded"
    assert "智能体" in str(events[-1].output)
    visited = {event.node_id for event in events}
    assert "calc" not in visited
    assert "end_no" in visited
    branch = next(event for event in events if event.kind == TraceKind.BRANCH)
    assert branch.handle == "false"


async def test_tool_loop_stays_inside_the_llm_node() -> None:
    events = await collect(_example("example-tool-loop"), "(17 + 4) * 2 等于多少？", model=MockChatModel())
    assert "42" in str(events[-1].output)
    tool_events = [event for event in events if event.kind == TraceKind.TOOL_CALL]
    assert tool_events[0].node_id == "agent"
    assert tool_events[0].tool_call is not None
    assert tool_events[0].tool_call.name == "calculator"
    observation = next(event for event in events if event.kind == TraceKind.OBSERVATION)
    assert observation.node_id == "agent"
    assert "42" in (observation.observation or "")


async def test_memory_is_visible_to_the_later_model() -> None:
    events = await collect(
        _example("example-memory"),
        "短期记忆和模型上下文有什么区别？",
        model=MockChatModel(),
    )
    assert events[-1].run_status == "succeeded"
    memory_event = next(event for event in events if event.kind == TraceKind.MEMORY)
    assert "短期记忆" in (memory_event.detail or "")
    assert "question" in str(events[-1].output)


async def test_agent_example_shows_a_react_loop() -> None:
    events = await collect(_example("example-agent"), "12 * 8 + 3 等于多少？", model=MockChatModel())
    assert events[-1].run_status == "succeeded"
    assert "99" in str(events[-1].output)
    thoughts = [event for event in events if event.kind == TraceKind.THOUGHT]
    actions = [event for event in events if event.kind == TraceKind.TOOL_CALL]
    observations = [event for event in events if event.kind == TraceKind.OBSERVATION]
    assert thoughts and thoughts[0].iteration == 1
    assert "思考" in thoughts[0].title
    assert actions and actions[0].tool_call is not None
    assert actions[0].tool_call.name == "calculator"
    assert actions[0].iteration == 1
    assert "行动" in actions[0].title
    assert observations and "99" in (observations[0].observation or "")
    assert observations[0].iteration == 1
    assert any(event.kind == TraceKind.NODE_COMPLETED and "最终回答" in event.title for event in events)


async def test_chat_example_is_input_llm_end() -> None:
    events = await collect(_example("example-chat"), "用一句话说明什么是智能体。", model=MockChatModel())
    assert [event.node_id for event in events if event.kind == TraceKind.NODE_STARTED] == [
        "in",
        "llm",
        "end",
    ]
    assert "智能体" in str(events[-1].output)


class _FixedModel:
    async def complete(self, messages, *, tools=None, temperature=None) -> ModelTurn:
        del messages, tools, temperature
        return ModelTurn(content="fixed-reply", thought="fixed-thought")


async def test_model_adapter_can_be_swapped_without_touching_executors() -> None:
    graph = make_graph(
        [
            node("in", NodeType.INPUT, label="问题"),
            node("llm", NodeType.LLM, label="模型", system_prompt="回答"),
            node("end", NodeType.END, label="结束"),
        ],
        [edge("in", "llm"), edge("llm", "end")],
    )
    events = await collect(graph, "你好", model=_FixedModel())
    thoughts = [event.thought for event in events if event.kind == TraceKind.THOUGHT]
    assert thoughts == ["fixed-thought"]
    assert events[-1].output == "fixed-reply"


class _ReverseTool:
    spec = ToolSpec(
        name="reverse",
        description="Reverse text",
        parameters={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    )

    async def invoke(self, arguments):
        return ToolResult(output=str(arguments.get("text", ""))[::-1], data={"text": str(arguments.get("text", ""))[::-1]})


async def test_new_tool_registers_without_an_engine_change() -> None:
    registry = ToolRegistry()
    registry.register(_ReverseTool())
    graph = make_graph(
        [
            node("in", NodeType.INPUT, label="问题"),
            node(
                "tool",
                NodeType.TOOL,
                label="反转",
                tool_name="reverse",
                arguments={"text": "{{input}}"},
            ),
            node("end", NodeType.END, label="结束"),
        ],
        [edge("in", "tool"), edge("tool", "end")],
    )
    events = await collect(graph, "abcd", model=MockChatModel(), tools=registry)
    assert events[-1].output == "dcba"
    call = next(event for event in events if event.kind == TraceKind.TOOL_CALL)
    assert call.tool_call is not None
    assert call.tool_call.name == "reverse"


class _RecordingMemory:
    def __init__(self) -> None:
        self.writes: list[tuple[str, str]] = []

    def write(self, key: str, value: str) -> MemoryEntry:
        self.writes.append((key, value))
        return MemoryEntry(key=key, value=value)

    def read(self, key: str | None = None) -> list[MemoryEntry]:
        return [
            MemoryEntry(key=item_key, value=item_value)
            for item_key, item_value in self.writes
            if key is None or key == item_key
        ]

    def render(self) -> str:
        return "\n".join(f"- {key}: {value}" for key, value in self.writes)


async def test_memory_store_can_be_replaced() -> None:
    memory = _RecordingMemory()
    graph = make_graph(
        [
            node("in", NodeType.INPUT, label="问题"),
            node("mem", NodeType.MEMORY, label="记下", action="write", key="note", value_template="{{input}}"),
            node("end", NodeType.END, label="结束"),
        ],
        [edge("in", "mem"), edge("mem", "end")],
    )
    events = await collect(graph, "hello", model=MockChatModel(), memory=memory)
    assert memory.writes == [("note", "hello")]
    assert events[-1].run_status == "succeeded"


async def test_out_handle_is_treated_as_the_default_edge() -> None:
    graph = make_graph(
        [
            node("in", NodeType.INPUT, label="问题"),
            node("end", NodeType.END, label="结束"),
        ],
        [edge("in", "end", "out")],
    )
    events = await collect(graph, "ping", model=MockChatModel())
    assert events[-1].run_status == "succeeded"
    assert events[-1].output == "ping"


def test_default_registry_lists_builtin_tools() -> None:
    registry = build_default_registry()
    assert registry.has("calculator")
    assert registry.has("clock")
    assert build_executor_registry().get(NodeType.TOOL) is not None
