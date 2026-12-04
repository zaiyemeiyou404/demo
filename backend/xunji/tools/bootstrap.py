from xunji.environment import LocalEnvironment
from xunji.kernel.memory import LongTermMemory
from xunji.tools.calculator import CalculatorTool
from xunji.tools.clock import ClockTool
from xunji.tools.echo import EchoTool
from xunji.tools.registry import ToolRegistry
from xunji.tools.remember import RecallTool, RememberTool


def build_default_registry(
    environment: LocalEnvironment | None = None,
    memory: LongTermMemory | None = None,
) -> ToolRegistry:
    world = environment or LocalEnvironment()
    store = memory or LongTermMemory()
    registry = ToolRegistry()
    registry.register(CalculatorTool(world))
    registry.register(ClockTool(world))
    registry.register(EchoTool(world))
    registry.register(RememberTool(store))
    registry.register(RecallTool(store))
    return registry
