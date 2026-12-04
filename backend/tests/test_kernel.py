from xunji.adapters.mock_model import MockChatModel
from xunji.canvas import example_graphs
from xunji.contracts.trace import TraceKind
from xunji.engine import build_executor_registry, execute_graph
from xunji.environment import LocalEnvironment
from xunji.kernel.context import ContextBuilder
from xunji.kernel.decision import ModelDecision, RuleDecision
from xunji.kernel.dispatcher import Dispatcher
from xunji.kernel.executor import Executor
from xunji.kernel.memory import LongTermMemory
from xunji.kernel.models import TaskInput
from xunji.kernel.prompt import PromptBuilder
from xunji.kernel.runtime import Runtime
from xunji.memory import InRunMemory
from xunji.tools import build_default_registry
def _agent_example():
    return next(graph for graph in example_graphs() if graph.id == "example-agent")


async def test_rule_runtime_calculates_without_a_model() -> None:
    tools = build_default_registry(LocalEnvironment(), LongTermMemory())
    runtime = Runtime(
        decision=RuleDecision(tools, ["calculator"]),
        executor=Executor(Dispatcher(tools, ["calculator"])),
        memory=LongTermMemory(),
    )
    modules: list[str] = []
    answer = ""
    async for signal in runtime.run(TaskInput(goal="12 * 8 + 3 等于多少？", max_steps=4)):
        if signal.kind == "exchange":
            modules.append(signal.module)
        if signal.kind == "answer":
            answer = signal.answer
    assert "99" in answer
    for module in ("input", "runtime", "state", "decision", "executor", "registry", "environment", "output"):
        assert module in modules


async def test_model_runtime_records_context_modules() -> None:
    tools = build_default_registry()
    memory = LongTermMemory()
    runtime = Runtime(
        decision=ModelDecision(
            MockChatModel(),
            ContextBuilder(PromptBuilder("遇到算术必须调用工具，不要心算。拿到观察后再回答。"), memory),
            tools,
            ["calculator"],
        ),
        executor=Executor(Dispatcher(tools, ["calculator"])),
        memory=memory,
    )
    modules: list[str] = []
    answer = ""
    async for signal in runtime.run(TaskInput(goal="12 * 8 + 3 等于多少？", max_steps=4)):
        if signal.kind == "exchange":
            modules.append(signal.module)
        if signal.kind == "answer":
            answer = signal.answer
    assert "99" in answer
    assert "context" in modules
    assert "prompt" in modules
    assert "history" in modules
    assert "memory" in modules
    assert memory.retrieve("last_answer")


async def test_canvas_agent_example_still_streams_react_and_modules() -> None:
    events = []
    async for event in execute_graph(
        _agent_example(),
        user_input="12 * 8 + 3 等于多少？",
        model=MockChatModel(),
        tools=build_default_registry(),
        memory=InRunMemory(),
        executors=build_executor_registry(),
        long_term=LongTermMemory(),
    ):
        events.append(event)
    assert "99" in str(events[-1].output)
    assert any(event.kind == TraceKind.THOUGHT and event.iteration == 1 for event in events)
    assert any(event.kind == TraceKind.MODULE and (event.output or {}).get("module") == "decision" for event in events)
