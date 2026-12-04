import { useEffect, useMemo, useState } from "react"
import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react"
import { Button } from "@/components/ui/button.tsx"
import { cn } from "@/lib/utils.ts"
import type { TraceEvent } from "@/modules/workflow/types.ts"

type ModuleDoc = {
  id: string
  name: string
  optional: boolean
  summary: string
  receives?: string
  returns?: string
}

type Exchange = {
  module: string
  summary: string
}

type ArchData = {
  title: string
  line: string
  optional?: boolean
  participated?: boolean
}

type ArchNode = Node<ArchData, "module">

const fallbackDocs: ModuleDoc[] = [
  { id: "input", name: "Input 输入", optional: false, summary: "把这一次任务交给 Runtime。", receives: "任务目标、要求、约束。", returns: "一份 TaskInput。" },
  { id: "runtime", name: "Runtime 运行时", optional: false, summary: "调度每一轮循环，并负责写 State。", receives: "任务输入和 State。", returns: "下一轮，或最终 Output。" },
  { id: "output", name: "Output 输出", optional: false, summary: "把结果交出去。", receives: "最终回答和任务状态。", returns: "画布上的结束节点。" },
  { id: "state", name: "State 状态", optional: false, summary: "只记住这一次任务的进度。", receives: "目标、决策、观察。", returns: "状态快照和历史。" },
  { id: "decision", name: "Decision 决策", optional: false, summary: "决定这一轮是行动还是结束。", receives: "State、Context、工具定义。", returns: "Action 或 Finish。" },
  { id: "executor", name: "Executor 执行器", optional: false, summary: "执行选定的行动。", receives: "一个 Action。", returns: "执行结果。工具行动经 Dispatcher。" },
  { id: "prompt", name: "Prompt 提示", optional: false, summary: "规定这一轮应该怎么答。", receives: "要求、约束、步数。", returns: "行为说明。" },
  { id: "history", name: "History 历史", optional: false, summary: "查看已经发生的事。", receives: "State.history。", returns: "给 Context 的快照。" },
  { id: "context", name: "Context 上下文", optional: false, summary: "拼出这一轮的模型输入。", receives: "说明、历史、长期记忆。", returns: "消息列表，不改 State。" },
  { id: "memory", name: "Memory 长期记忆", optional: false, summary: "跨任务记住和检索。", receives: "检索词或要保存的结论。", returns: "命中的记忆。" },
  { id: "registry", name: "工具 / 注册表", optional: false, summary: "登记工具，并提供定义与查找。", receives: "启动时注册的工具。", returns: "工具定义和按名查找。" },
  { id: "environment", name: "Environment 环境", optional: false, summary: "工具真正接触的外部世界。", receives: "算式、时间或文本。", returns: "外部环境的结果。" },
  { id: "planner", name: "Planner 规划", optional: true, summary: "扩展：把大目标拆成步骤。", receives: "任务目标。", returns: "步骤列表。当前未接入。" },
  { id: "checkpoint", name: "Checkpoint 检查点", optional: true, summary: "扩展：保存并恢复 State。", receives: "一份 State。", returns: "检查点。当前未接入。" },
  { id: "context_policy", name: "Context Policy", optional: true, summary: "扩展：裁剪模型输入。", receives: "拼好的消息。", returns: "裁剪后的消息。当前原样通过。" },
]

const layout: Array<{ id: string; x: number; y: number; line: string }> = [
  { id: "input", x: 210, y: 0, line: "送入目标和约束" },
  { id: "runtime", x: 460, y: 0, line: "调度每一轮循环" },
  { id: "output", x: 710, y: 0, line: "交出回答和状态" },
  { id: "prompt", x: 0, y: 150, line: "规定应该怎么答" },
  { id: "state", x: 250, y: 160, line: "记下这次任务进度" },
  { id: "decision", x: 500, y: 160, line: "决定行动或结束" },
  { id: "executor", x: 750, y: 160, line: "执行选定的行动" },
  { id: "history", x: 0, y: 290, line: "已经发生的事" },
  { id: "context", x: 250, y: 320, line: "拼出本轮模型输入" },
  { id: "registry", x: 520, y: 330, line: "工具定义与查找" },
  { id: "environment", x: 770, y: 330, line: "工具接触的外部世界" },
  { id: "memory", x: 0, y: 430, line: "跨任务长期记忆" },
  { id: "planner", x: 460, y: -120, line: "扩展：拆分目标" },
  { id: "checkpoint", x: 250, y: 470, line: "扩展：保存状态" },
  { id: "context_policy", x: 500, y: 470, line: "扩展：裁剪上下文" },
]

const baseEdges: Edge[] = [
  edge("input", "runtime", "目标", "out", "in"),
  edge("runtime", "output", "最终回答", "out", "in"),
  edge("runtime", "state", "读写", "s-south", "t-north"),
  edge("state", "decision", "状态快照", "out", "in"),
  edge("decision", "executor", "Action / Finish", "out", "in"),
  edge("executor", "state", "观察写回", "back", "t-south"),
  edge("prompt", "context", "怎么答", "out", "in"),
  edge("history", "context", "已发生", "out", "in2"),
  edge("memory", "context", "检索", "out", "t-south"),
  edge("context", "decision", "模型输入", "s-north", "t-south"),
  edge("registry", "decision", "工具定义", "s-north", "t-south2"),
  edge("registry", "environment", "工具实现", "out", "in"),
  edge("executor", "environment", "调用", "s-south", "t-north"),
  edge("planner", "runtime", "规划", "s-south", "t-north", true),
  edge("checkpoint", "state", "检查点", "s-north", "t-south2", true),
  edge("context_policy", "context", "裁剪", "s-north", "t-south2", true),
]

function edge(
  source: string,
  target: string,
  label: string,
  sourceHandle: string,
  targetHandle: string,
  optional = false,
): Edge {
  return {
    id: `${source}-${target}-${label}`,
    source,
    target,
    sourceHandle,
    targetHandle,
    label,
    type: "smoothstep",
    style: optional ? { stroke: "#d0d5dd", strokeDasharray: "4 4" } : { stroke: "#d0d5dd" },
    labelStyle: { fontSize: 11, fontWeight: 500, fill: "#475467" },
    labelBgStyle: { fill: "#f2f4f7", fillOpacity: 0.94 },
    labelBgPadding: [4, 2] as [number, number],
    labelBgBorderRadius: 4,
  }
}

function ModuleNode({ data, selected }: NodeProps<ArchNode>) {
  return (
    <div
      className={cn(
        "w-[168px] rounded-2xl border bg-white px-3 py-2 shadow-[0_1px_2px_rgb(16_24_40_/_0.05)]",
        data.optional ? "border-dashed border-[#d0d5dd]" : "border-[#e4e7ec]",
        selected && "border-accent shadow-[0_0_0_1px_#155eef]",
        data.participated && !selected && "border-[#84adff] bg-accent-soft",
      )}
    >
      <Handle className="arch-handle" type="target" id="in" position={Position.Left} style={{ top: "38%" }} />
      <Handle className="arch-handle" type="target" id="in2" position={Position.Left} style={{ top: "70%" }} />
      <Handle className="arch-handle" type="target" id="t-north" position={Position.Top} />
      <Handle className="arch-handle" type="target" id="t-south" position={Position.Bottom} style={{ left: "32%" }} />
      <Handle className="arch-handle" type="target" id="t-south2" position={Position.Bottom} style={{ left: "68%" }} />
      <Handle className="arch-handle" type="source" id="out" position={Position.Right} />
      <Handle className="arch-handle" type="source" id="s-south" position={Position.Bottom} />
      <Handle className="arch-handle" type="source" id="s-north" position={Position.Top} style={{ left: "70%" }} />
      <Handle className="arch-handle" type="source" id="back" position={Position.Left} style={{ top: "50%" }} />
      <div className="flex items-center justify-between gap-1">
        <div className="truncate text-[13px] font-semibold text-ink">{data.title}</div>
        {data.optional ? <span className="shrink-0 text-[10px] text-subtle">扩展</span> : null}
      </div>
      <div className="mt-0.5 text-[11px] leading-4 text-muted">{data.line}</div>
      {data.participated ? <div className="mt-1 text-[10px] font-medium text-accent">本轮参与</div> : null}
    </div>
  )
}

const nodeTypes = { module: ModuleNode }

const highlightAs: Record<string, string> = {
  dispatcher: "executor",
  registry: "registry",
  tools: "registry",
}

export function ArchitectureView({
  events,
  running,
  onDemo,
}: {
  events: TraceEvent[]
  running: boolean
  onDemo: () => void
}) {
  const [docs, setDocs] = useState<ModuleDoc[]>(fallbackDocs)
  const [selected, setSelected] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    fetch("/api/architecture")
      .then(async (response) => {
        if (!response.ok) return null
        return response.json() as Promise<{ modules?: ModuleDoc[] }>
      })
      .then((data) => {
        if (!cancelled && data?.modules?.length) setDocs(data.modules)
      })
      .catch(() => undefined)
    return () => {
      cancelled = true
    }
  }, [])

  const exchanges = useMemo(() => events.flatMap(readExchange), [events])
  const active = useMemo(() => {
    const ids = new Set<string>()
    for (const item of exchanges) ids.add(highlightAs[item.module] ?? item.module)
    return ids
  }, [exchanges])

  const nodes = useMemo<ArchNode[]>(
    () =>
      layout.map((item) => {
        const doc = docs.find((module) => module.id === item.id)
        return {
          id: item.id,
          type: "module",
          position: { x: item.x, y: item.y },
          data: {
            title: doc?.name ?? item.id,
            line: item.line,
            optional: doc?.optional,
            participated: active.has(item.id),
          },
          selected: selected === item.id,
        }
      }),
    [active, docs, selected],
  )

  const edges = useMemo(
    () =>
      baseEdges.map((item) => {
        const lit = active.has(item.source) && active.has(item.target)
        return {
          ...item,
          style: {
            ...item.style,
            stroke: lit ? "#155eef" : (item.style?.stroke ?? "#d0d5dd"),
            strokeWidth: lit ? 1.8 : 1.2,
          },
        }
      }),
    [active],
  )

  const selectedDoc = docs.find((item) => item.id === selected) ?? null
  const selectedExchanges = exchanges.filter((item) => (highlightAs[item.module] ?? item.module) === selected)

  return (
    <div className="order-1 flex h-full min-h-[70vh] bg-paper lg:order-2 lg:col-span-2 lg:min-h-0">
      <div className="relative min-h-[560px] min-w-0 flex-1">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.14, maxZoom: 1 }}
          minZoom={0.45}
          maxZoom={1.4}
          nodesDraggable
          nodesConnectable={false}
          elementsSelectable
          deleteKeyCode={null}
          proOptions={{ hideAttribution: false }}
          onNodeClick={(_, node) => setSelected(node.id)}
          onPaneClick={() => setSelected(null)}
        >
          <Background variant={BackgroundVariant.Dots} gap={20} size={1.15} color="#d0d5dd" />
          <Controls showInteractive={false} position="bottom-right" />
        </ReactFlow>
        <div className="absolute top-3 left-3 z-10">
          <Button type="button" size="sm" onClick={onDemo} disabled={running}>
            {running ? "运行中" : "用 Agent 循环演示"}
          </Button>
        </div>
      </div>
      <aside className="flex w-full shrink-0 flex-col border-t border-line bg-white lg:w-[300px] lg:border-t-0 lg:border-l">
        {selectedDoc ? (
          <div className="min-h-0 flex-1 overflow-auto px-4 py-4">
            <div className="text-[11px] font-medium tracking-wide text-subtle">
              {selectedDoc.optional ? "扩展点" : "模块"}
            </div>
            <h2 className="mt-1 text-base font-semibold text-ink">{selectedDoc.name}</h2>
            <p className="mt-2 text-sm leading-6 text-ink">{selectedDoc.summary}</p>
            <h3 className="mt-4 text-[11px] font-semibold tracking-wide text-subtle">收到</h3>
            <p className="mt-1 text-sm leading-6 text-muted">{selectedDoc.receives}</p>
            <h3 className="mt-4 text-[11px] font-semibold tracking-wide text-subtle">交出</h3>
            <p className="mt-1 text-sm leading-6 text-muted">{selectedDoc.returns}</p>
            <h3 className="mt-4 text-[11px] font-semibold tracking-wide text-subtle">这次交换</h3>
            {selectedExchanges.length === 0 ? (
              <p className="mt-1 text-sm leading-6 text-muted">这一轮还没有经过它。</p>
            ) : (
              <ul className="mt-2 space-y-2">
                {selectedExchanges.map((item, index) => (
                  <li key={`${item.summary}-${index}`} className="rounded-lg bg-paper-2 px-2.5 py-2 text-sm leading-5 text-ink">
                    {item.summary}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <div className="px-4 py-4">
            <h2 className="text-sm font-semibold text-ink">点选一个模块</h2>
            <p className="mt-2 text-sm leading-6 text-muted">
              画布上的连线是数据怎么走。点开节点，看它收到什么、交出什么。
              {activeCount(active) > 0 ? ` 这一轮有 ${activeCount(active)} 个模块参与。` : " 演示之后，参与过的模块会高亮。"}
            </p>
          </div>
        )}
      </aside>
    </div>
  )
}

function activeCount(active: Set<string>): number {
  return active.size
}

function readExchange(event: TraceEvent): Exchange[] {
  if (event.kind !== "module" || !event.output || typeof event.output !== "object") return []
  const output = event.output as { module?: unknown; summary?: unknown }
  if (typeof output.module !== "string") return []
  return [{ module: output.module, summary: typeof output.summary === "string" ? output.summary : event.title }]
}
