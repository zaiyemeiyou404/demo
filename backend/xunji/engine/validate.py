from xunji.contracts.graph import NodeType, WorkflowGraph
from xunji.contracts.tools import ToolLookup

_BRANCH_OPS = {"json_eq", "contains", "truthy"}
_MEMORY_ACTIONS = {"write", "read"}


def validate_graph(graph: WorkflowGraph, tools: ToolLookup) -> list[str]:
    """Return human-readable problems. An empty list means the graph can run."""

    messages: list[str] = []
    if len(graph.nodes) > 80:
        messages.append("节点过多（上限 80）。")
    if len(graph.edges) > 160:
        messages.append("连线过多（上限 160）。")

    ids = [node.id for node in graph.nodes]
    if len(ids) != len(set(ids)):
        messages.append("有重复的节点 id。")
    known = set(ids)
    if not any(node.type == NodeType.INPUT for node in graph.nodes):
        messages.append("至少需要一个输入节点。")
    if not any(node.type == NodeType.END for node in graph.nodes):
        messages.append("至少需要一个结束节点。")

    for edge in graph.edges:
        if edge.source not in known or edge.target not in known:
            messages.append(f"连线 {edge.id} 指向了不存在的节点。")
        if edge.source == edge.target:
            messages.append(f"连线 {edge.id} 不能连回自己。")

    for node in graph.nodes:
        if node.type == NodeType.TOOL:
            name = node.data.get("tool_name")
            if not isinstance(name, str) or not tools.has(name):
                messages.append(f"工具节点「{node.id}」引用了未知工具 {name!r}。")
        if node.type == NodeType.BRANCH:
            op = node.data.get("op", "contains")
            if op not in _BRANCH_OPS:
                messages.append(f"分支节点「{node.id}」的条件 {op!r} 无法识别。")
        if node.type == NodeType.MEMORY:
            action = node.data.get("action", "write")
            if action not in _MEMORY_ACTIONS:
                messages.append(f"记忆节点「{node.id}」的动作必须是 write 或 read。")
        if node.type in {NodeType.LLM, NodeType.AGENT} and (
            node.type == NodeType.AGENT or node.data.get("use_tools")
        ):
            names = node.data.get("tool_names") or []
            kind = "Agent" if node.type == NodeType.AGENT else "模型"
            if not isinstance(names, list) or not names:
                messages.append(f"{kind}节点「{node.id}」需要至少选择一个工具。")
            elif isinstance(names, list):
                for name in names:
                    if not isinstance(name, str) or not tools.has(name):
                        messages.append(f"{kind}节点「{node.id}」引用了未知工具 {name!r}。")
    return messages
