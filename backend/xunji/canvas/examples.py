from xunji.contracts.graph import NodeType, Position, WorkflowEdge, WorkflowGraph, WorkflowNode


def example_graphs() -> list[WorkflowGraph]:
    return [
        _branch_example(),
        _agent_example(),
        _tool_loop_example(),
        _memory_example(),
        _chat_example(),
    ]


def _branch_example() -> WorkflowGraph:
    return WorkflowGraph(
        id="example-branch",
        name="分支与工具",
        description="先判断要不要计算，再走上工具那一支或直接回答。",
        hint="先运行预填的算术题，再把问题换成「什么是智能体」，看分支走另一边。",
        sample_input="12 * 8 + 3 等于多少？",
        nodes=[
            _node("in", NodeType.INPUT, 250, 0, label="问题"),
            _node(
                "router",
                NodeType.LLM,
                250,
                150,
                label="判断",
                system_prompt=(
                    "你负责决定下一步。只输出 JSON 对象，不要写别的文字。"
                    "字段：thought（你的判断）、route（calculate 或 answer）、"
                    "expression（需要计算时的算术表达式，否则空字符串）、"
                    "answer（不需要计算时给用户的直接回答）。"
                    "遇到算术就选 calculate，不要自己算。"
                ),
                include_memory=False,
                use_tools=False,
            ),
            _node(
                "branch",
                NodeType.BRANCH,
                250,
                310,
                label="需要计算？",
                op="json_eq",
                path="route",
                value="calculate",
            ),
            _node(
                "calc",
                NodeType.TOOL,
                20,
                500,
                label="计算器",
                tool_name="calculator",
                arguments={"expression": "{{output.expression}}"},
            ),
            _node(
                "explain",
                NodeType.LLM,
                20,
                680,
                label="总结",
                system_prompt="根据上一步的工具观察，用一句中文回答用户原来的问题。不要输出 JSON。",
                include_memory=False,
                use_tools=False,
            ),
            _node("end_yes", NodeType.END, 20, 860, label="结束"),
            _node("end_no", NodeType.END, 480, 500, label="直接结束"),
        ],
        edges=[
            _edge("in", "router"),
            _edge("router", "branch"),
            _edge("branch", "calc", "true"),
            _edge("calc", "explain"),
            _edge("explain", "end_yes"),
            _edge("branch", "end_no", "false"),
        ],
    )


def _agent_example() -> WorkflowGraph:
    return WorkflowGraph(
        id="example-agent",
        name="Agent 循环",
        description="在一个节点里重复思考、行动和观察，直到可以回答。",
        hint="运行预填的算术题。上次运行会按轮次列出思考、行动和观察。",
        sample_input="12 * 8 + 3 等于多少？",
        nodes=[
            _node("in", NodeType.INPUT, 180, 0, label="问题"),
            _node(
                "agent",
                NodeType.AGENT,
                180,
                180,
                label="Agent",
                system_prompt=(
                    "你是教学用的智能体。先思考，再决定要不要调用工具。"
                    "遇到算术必须调用 calculator，不要心算。拿到观察结果后，用一句话给出最终回答。"
                ),
                include_memory=False,
                tool_names=["calculator"],
                max_steps=4,
            ),
            _node("end", NodeType.END, 180, 420, label="结束"),
        ],
        edges=[_edge("in", "agent"), _edge("agent", "end")],
    )


def _tool_loop_example() -> WorkflowGraph:
    return WorkflowGraph(
        id="example-tool-loop",
        name="模型内的工具循环",
        description="画布上只有输入、模型和结束。工具调用发生在模型节点内部。",
        hint="轨迹里会连续出现思考、工具调用和观察，它们都属于同一个模型节点。",
        sample_input="(17 + 4) * 2 等于多少？",
        nodes=[
            _node("in", NodeType.INPUT, 180, 0, label="问题"),
            _node(
                "agent",
                NodeType.LLM,
                180,
                180,
                label="会用工具的模型",
                system_prompt=(
                    "你是一个会使用工具的教学助手。遇到算术时调用 calculator，不要自己算。"
                    "得到工具结果后，用一句中文回答用户。"
                ),
                include_memory=False,
                use_tools=True,
                tool_names=["calculator"],
                max_tool_rounds=2,
            ),
            _node("end", NodeType.END, 180, 400, label="结束"),
        ],
        edges=[_edge("in", "agent"), _edge("agent", "end")],
    )


def _memory_example() -> WorkflowGraph:
    return WorkflowGraph(
        id="example-memory",
        name="短期记忆",
        description="先把问题写进这次运行的记忆，后面的模型节点再读它。",
        hint="记忆节点的写入会出现在轨迹里，模型的思考会提到它读到了什么。",
        sample_input="短期记忆和模型上下文有什么区别？",
        nodes=[
            _node("in", NodeType.INPUT, 180, 0, label="问题"),
            _node(
                "remember",
                NodeType.MEMORY,
                180,
                160,
                label="记下问题",
                action="write",
                key="question",
                value_template="{{input}}",
            ),
            _node(
                "answer",
                NodeType.LLM,
                180,
                340,
                label="根据记忆回答",
                system_prompt=(
                    "回答时请使用短期记忆。用两句话说明记忆里的 question 在问什么，不要编造算式结果。"
                ),
                include_memory=True,
                use_tools=False,
            ),
            _node("end", NodeType.END, 180, 540, label="结束"),
        ],
        edges=[
            _edge("in", "remember"),
            _edge("remember", "answer"),
            _edge("answer", "end"),
        ],
    )


def _chat_example() -> WorkflowGraph:
    return WorkflowGraph(
        id="example-chat",
        name="直接问答",
        description="最小的一条路：输入、模型、结束。",
        hint="适合先确认画布和轨迹是通的，再往上加工具或分支。",
        sample_input="用一句话说明什么是智能体。",
        nodes=[
            _node("in", NodeType.INPUT, 180, 0, label="问题"),
            _node(
                "llm",
                NodeType.LLM,
                180,
                180,
                label="解释",
                system_prompt="你是教学助手。用简洁的中文解释用户的问题。这是直接回答。",
                include_memory=False,
                use_tools=False,
            ),
            _node("end", NodeType.END, 180, 400, label="结束"),
        ],
        edges=[_edge("in", "llm"), _edge("llm", "end")],
    )


def _node(node_id: str, node_type: NodeType, x: float, y: float, **data: object) -> WorkflowNode:
    return WorkflowNode(
        id=node_id,
        type=node_type,
        position=Position(x=x, y=y),
        data=dict(data),
    )


def _edge(source: str, target: str, handle: str | None = None) -> WorkflowEdge:
    suffix = handle or "next"
    return WorkflowEdge(
        id=f"{source}-{target}-{suffix}",
        source=source,
        target=target,
        source_handle=handle,
    )
