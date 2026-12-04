import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react"
import { addEdge, useEdgesState, useNodesState, type Connection, type Edge } from "@xyflow/react"
import { GitBranch, Plus, Waypoints, Workflow } from "lucide-react"
import { ArchitectureView } from "@/modules/architecture/ArchitectureView.tsx"
import { Button } from "@/components/ui/button.tsx"
import { Input } from "@/components/ui/input.tsx"
import { useCatalog } from "@/modules/api/useCatalog.ts"
import { CanvasBoard } from "@/modules/canvas/CanvasBoard.tsx"
import { Inspector } from "@/modules/canvas/Inspector.tsx"
import { NodePicker } from "@/modules/canvas/Palette.tsx"
import { StudioActionsProvider } from "@/modules/canvas/studioActions.tsx"
import type { FlowNode } from "@/modules/canvas/nodeTypes.ts"
import { useRun } from "@/modules/run/useRun.ts"
import { hasSavedModelChoice, loadModelChoice, saveModelChoice } from "@/modules/settings/modelChoice.ts"
import { activeNodeLabel, TracePanel } from "@/modules/trace/TracePanel.tsx"
import { statusFromEvents } from "@/modules/trace/status.ts"
import { defaultData } from "@/modules/workflow/defaults.ts"
import { toFlow, toWorkflowGraph } from "@/modules/workflow/mapGraph.ts"
import type { ModelChoice, NodeType, WorkflowGraph } from "@/modules/workflow/types.ts"

/** Composes the canvas, a run, and the trace. Those pieces stay in their own modules. */
export function Studio() {
  const catalog = useCatalog()
  const run = useRun()
  const [nodes, setNodes, onNodesChange] = useNodesState<FlowNode>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([])
  const [exampleId, setExampleId] = useState<string | null>(null)
  const [question, setQuestion] = useState("")
  const [boardKey, setBoardKey] = useState(0)
  const [model, setModel] = useState<ModelChoice>(() => loadModelChoice())
  const [seededModel, setSeededModel] = useState(() => hasSavedModelChoice())
  const [formError, setFormError] = useState<string | null>(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [sideTab, setSideTab] = useState<"settings" | "trace">("settings")
  const [modelOpen, setModelOpen] = useState(false)
  const [screen, setScreen] = useState<"canvas" | "architecture">("canvas")

  const resetRun = run.reset
  const loadExample = useCallback(
    (graph: WorkflowGraph) => {
      const flow = toFlow(graph)
      setNodes(flow.nodes)
      setEdges(flow.edges)
      setExampleId(graph.id)
      setQuestion(graph.sample_input)
      setBoardKey((value) => value + 1)
      setFormError(null)
      setSideTab("settings")
      resetRun()
    },
    [resetRun, setEdges, setNodes],
  )

  useEffect(() => {
    if (catalog.state.status !== "ready" || exampleId) return
    const first = catalog.state.examples[0]
    if (first) loadExample(first)
  }, [catalog.state, exampleId, loadExample])

  const defaults = catalog.state.status === "ready" ? catalog.state.meta.defaults : null
  if (defaults && !seededModel) {
    setSeededModel(true)
    setModel((current) => ({
      ...current,
      base_url: defaults.openai_base_url || current.base_url,
      model: defaults.openai_model || current.model,
    }))
  }

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((current) =>
        addEdge({ ...connection, id: `e-${crypto.randomUUID().slice(0, 8)}`, type: "smoothstep" }, current),
      )
    },
    [setEdges],
  )

  const status = useMemo(() => statusFromEvents(run.events), [run.events])
  const labels = useMemo(() => {
    const map: Record<string, string> = {}
    for (const node of nodes) map[node.id] = node.data.label
    return map
  }, [nodes])

  const running = run.phase === "starting" || run.phase === "running"

  const submitRun = useCallback(async () => {
    if (catalog.state.status !== "ready" || running) return
    const examples = catalog.state.examples
    const current = examples.find((item) => item.id === exampleId) ?? examples[0]
    if (!current) return
    setFormError(null)
    setSideTab("trace")
    try {
      const graph = toWorkflowGraph({
        id: current.id,
        name: current.name,
        description: current.description,
        hint: current.hint,
        sampleInput: question,
        nodes,
        edges,
      })
      await run.start({
        graph,
        user_input: question,
        pace_ms: model.provider === "mock" ? 420 : 40,
        model: {
          provider: model.provider,
          base_url: model.base_url,
          api_key: model.api_key || null,
          model: model.model,
        },
      })
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "这张图还不能运行")
    }
  }, [catalog.state, edges, exampleId, model, nodes, question, run, running])

  if (catalog.state.status !== "ready") {
    return (
      <main className="grid min-h-dvh place-items-center bg-paper px-6">
        <div className="max-w-md text-center">
          <div className="mx-auto grid h-10 w-10 place-items-center rounded-xl bg-accent text-sm font-semibold text-white">
            循
          </div>
          <p className="mt-4 text-base font-semibold text-ink">循迹</p>
          {catalog.state.status === "loading" ? (
            <p className="mt-2 text-sm text-muted">正在连接执行引擎…</p>
          ) : (
            <>
              <p className="mt-2 text-sm leading-6 text-muted">
                没有连上执行引擎。请确认后端在 http://127.0.0.1:8741 运行，然后重试。
              </p>
              <p className="mt-2 text-xs text-subtle">{catalog.state.message}</p>
              <Button className="mt-4" type="button" onClick={catalog.retry}>
                重试
              </Button>
            </>
          )}
        </div>
      </main>
    )
  }

  const examples = catalog.state.examples
  const current = examples.find((item) => item.id === exampleId) ?? examples[0]
  const selected = nodes.find((node) => node.selected) ?? null

  function addNode(type: NodeType) {
    const id = `${type}-${crypto.randomUUID().slice(0, 6)}`
    const xs = nodes.map((node) => node.position.x)
    const ys = nodes.map((node) => node.position.y)
    const right = xs.length ? Math.max(...xs) : 40
    const top = ys.length ? Math.min(...ys) : 0
    const created: FlowNode = {
      id,
      type,
      position: { x: right + 280, y: top },
      data: { ...defaultData[type] },
      selected: true,
    }
    setNodes((currentNodes) => [...currentNodes.map((node) => ({ ...node, selected: false })), created])
    setBoardKey((value) => value + 1)
    setPickerOpen(false)
    setSideTab("settings")
  }

  function patchSelected(patch: Record<string, unknown>) {
    if (!selected) return
    setNodes((currentNodes) =>
      currentNodes.map((node) =>
        node.id === selected.id ? { ...node, data: { ...node.data, ...patch } } : node,
      ),
    )
  }

  function removeSelected() {
    if (!selected) return
    setNodes((currentNodes) => currentNodes.filter((node) => node.id !== selected.id))
    setEdges((currentEdges) =>
      currentEdges.filter((edge) => edge.source !== selected.id && edge.target !== selected.id),
    )
  }

  function updateModel(next: ModelChoice) {
    setModel(next)
    saveModelChoice(next)
  }

  function onRun(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void submitRun()
  }

  async function demoArchitecture() {
    const agent = examples.find((item) => item.id === "example-agent")
    if (!agent || running) return
    const flow = toFlow(agent)
    setNodes(flow.nodes)
    setEdges(flow.edges)
    setExampleId(agent.id)
    setQuestion(agent.sample_input)
    setScreen("architecture")
    setFormError(null)
    await run.start({
      graph: agent,
      user_input: agent.sample_input,
      pace_ms: model.provider === "mock" ? 420 : 40,
      model: {
        provider: model.provider,
        base_url: model.base_url,
        api_key: model.api_key || null,
        model: model.model,
      },
    })
  }

  return (
    <div className="flex min-h-dvh flex-col bg-paper text-ink lg:h-dvh">
      <header className="flex h-14 shrink-0 items-center gap-3 border-b border-line bg-white px-3">
        <div className="flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-accent text-sm font-semibold text-white">
            循
          </span>
          <span className="hidden text-sm font-semibold sm:inline">循迹</span>
          <button
            type="button"
            className="rounded-lg px-2 py-1 text-xs font-medium text-muted hover:bg-paper-2 lg:hidden"
            onClick={() => setScreen(screen === "architecture" ? "canvas" : "architecture")}
          >
            {screen === "architecture" ? "编排" : "架构"}
          </button>
        </div>
        <div className="hidden h-5 w-px bg-line sm:block" />
        <div className="min-w-0">
          <div className="truncate text-sm font-medium text-ink">{current?.name ?? "工作流"}</div>
          <div className="text-[11px] text-subtle">本地草稿</div>
        </div>
        <form onSubmit={onRun} className="ml-auto flex min-w-0 items-center gap-2">
          <Input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="测试输入"
            aria-label="这次的问题"
            className="hidden h-8 w-[240px] sm:flex"
          />
          <div className="relative">
            <button
              type="button"
              className="h-8 rounded-lg border border-line-strong bg-white px-2.5 text-xs text-ink shadow-sm hover:bg-paper-2"
              onClick={() => setModelOpen((open) => !open)}
            >
              {model.provider === "mock" ? "模拟模型" : model.model || "兼容接口"}
            </button>
            {modelOpen ? (
              <div className="absolute top-10 right-0 z-30 w-[320px] rounded-xl border border-line bg-white p-3 shadow-[0_12px_32px_rgb(16_24_40_/_0.12)]">
                <label className="block text-xs font-medium text-[#344054]">
                  提供方
                  <select
                    className="mt-1 h-9 w-full rounded-lg border border-line-strong bg-white px-2 text-sm"
                    value={model.provider}
                    onChange={(event) =>
                      updateModel({
                        ...model,
                        provider: event.target.value === "openai_compatible" ? "openai_compatible" : "mock",
                      })
                    }
                  >
                    <option value="mock">模拟模型</option>
                    <option value="openai_compatible">OpenAI 兼容接口</option>
                  </select>
                </label>
                {model.provider === "openai_compatible" ? (
                  <div className="mt-3 space-y-2">
                    <label className="block text-xs font-medium text-[#344054]">
                      Base URL
                      <Input
                        className="mt-1 font-mono text-xs"
                        value={model.base_url}
                        onChange={(event) => updateModel({ ...model, base_url: event.target.value })}
                        placeholder="http://127.0.0.1:11434/v1"
                      />
                    </label>
                    <label className="block text-xs font-medium text-[#344054]">
                      模型名
                      <Input
                        className="mt-1 font-mono text-xs"
                        value={model.model}
                        onChange={(event) => updateModel({ ...model, model: event.target.value })}
                        placeholder="qwen2.5:7b"
                      />
                    </label>
                    <label className="block text-xs font-medium text-[#344054]">
                      API Key
                      <Input
                        className="mt-1 font-mono text-xs"
                        type="password"
                        value={model.api_key}
                        onChange={(event) => updateModel({ ...model, api_key: event.target.value })}
                        placeholder="Ollama 可留空"
                        autoComplete="off"
                      />
                    </label>
                    <p className="text-xs leading-5 text-muted">密钥只留在这台浏览器里，随运行发给本地后端。</p>
                  </div>
                ) : (
                  <p className="mt-3 text-xs leading-5 text-muted">模拟模型不需要显卡，用来看清思考、工具和分支。</p>
                )}
              </div>
            ) : null}
          </div>
          <Button type="submit" size="sm" disabled={running}>
            {running ? "运行中" : "测试运行"}
          </Button>
        </form>
      </header>

      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[220px_minmax(0,1fr)_360px]">
        <aside className="order-3 hidden flex-col border-r border-line bg-white lg:order-1 lg:flex">
          <div className="px-4 pt-4 pb-2">
            <div className="text-[11px] font-medium tracking-wide text-subtle">当前工作流</div>
            <div className="mt-1 truncate text-sm font-semibold">{current?.name}</div>
          </div>
          <nav className="space-y-1 px-2">
            <button
              type="button"
              onClick={() => setScreen("canvas")}
              className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium ${
                screen === "canvas" ? "bg-accent-soft text-accent" : "text-muted hover:bg-paper-2"
              }`}
            >
              <Workflow className="h-4 w-4" />
              编排
            </button>
            <button
              type="button"
              onClick={() => setScreen("architecture")}
              className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium ${
                screen === "architecture" ? "bg-accent-soft text-accent" : "text-muted hover:bg-paper-2"
              }`}
            >
              <Waypoints className="h-4 w-4" />
              架构
            </button>
          </nav>
          <div className="mt-4 px-4 text-[11px] font-medium tracking-wide text-subtle">示例</div>
          <div className="mt-1 min-h-0 flex-1 overflow-auto px-2 pb-3">
            {examples.map((item) => {
              const active = item.id === current?.id
              return (
                <button
                  key={item.id}
                  type="button"
                  disabled={running}
                  onClick={() => loadExample(item)}
                  className={`mt-1 w-full rounded-lg px-2.5 py-2 text-left ${
                    active ? "bg-paper-2 text-ink" : "text-muted hover:bg-paper-2 hover:text-ink"
                  }`}
                >
                  <span className="block text-sm font-medium">{item.name}</span>
                  <span className="mt-0.5 block text-xs leading-5 text-subtle">{item.description}</span>
                </button>
              )
            })}
            <button
              type="button"
              className="mt-3 w-full rounded-lg px-2.5 py-2 text-left text-sm text-muted hover:bg-paper-2 hover:text-ink"
              disabled={!current || running}
              onClick={() => current && loadExample(current)}
            >
              恢复这个示例
            </button>
          </div>
        </aside>

        {screen === "architecture" ? (
          <ArchitectureView
            events={run.events}
            running={running}
            onDemo={() => void demoArchitecture()}
          />
        ) : null}
        <div className={`relative order-1 h-[52vh] min-h-[340px] lg:order-2 lg:h-full lg:min-h-0 ${screen === "architecture" ? "hidden" : ""}`}>
          <div className="absolute top-3 left-3 z-20">
            <button
              type="button"
              aria-label="添加节点"
              className="grid h-9 w-9 place-items-center rounded-xl border border-line bg-white text-ink shadow-sm hover:bg-paper-2"
              onClick={() => setPickerOpen((open) => !open)}
            >
              <Plus className="h-4 w-4" />
            </button>
            {pickerOpen ? (
              <div className="absolute top-11 left-0">
                <NodePicker onAdd={addNode} />
              </div>
            ) : null}
          </div>
          <div className="absolute inset-0">
            <StudioActionsProvider value={{ onTestRun: () => void submitRun(), running }}>
              <CanvasBoard
                boardKey={boardKey}
                nodes={nodes}
                edges={edges}
                status={status}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
              />
            </StudioActionsProvider>
          </div>
          <form onSubmit={onRun} className="absolute inset-x-3 bottom-3 z-20 sm:hidden">
            <Input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="测试输入"
              aria-label="这次的问题"
              className="bg-white"
            />
          </form>
        </div>

        <aside className={`order-2 flex min-h-[320px] flex-col border-t border-line bg-white lg:order-3 lg:min-h-0 lg:border-t-0 lg:border-l ${screen === "architecture" ? "hidden" : ""}`}>
          <div className="flex items-center gap-4 border-b border-line px-4">
            <button
              type="button"
              className={`border-b-2 py-3 text-sm font-medium ${
                sideTab === "settings" ? "border-accent text-accent" : "border-transparent text-muted"
              }`}
              onClick={() => setSideTab("settings")}
            >
              设置
            </button>
            <button
              type="button"
              className={`border-b-2 py-3 text-sm font-medium ${
                sideTab === "trace" ? "border-accent text-accent" : "border-transparent text-muted"
              }`}
              onClick={() => setSideTab("trace")}
            >
              上次运行
            </button>
            {selected ? (
              <span className="ml-auto hidden items-center gap-1 text-xs text-subtle sm:flex">
                <GitBranch className="h-3.5 w-3.5" />
                已选中
              </span>
            ) : null}
          </div>
          <div className="min-h-0 flex-1 overflow-auto">
            {sideTab === "settings" ? (
              <Inspector
                node={selected}
                tools={catalog.state.tools}
                onChange={patchSelected}
                onDelete={removeSelected}
              />
            ) : (
              <TracePanel
                hint={current?.hint || "运行后，思考、工具调用、观察和分支会按顺序出现在这里。"}
                phase={run.phase}
                events={run.events}
                finalOutput={run.finalOutput}
                error={formError ?? run.error}
                activeLabel={activeNodeLabel(status, labels)}
              />
            )}
          </div>
          <div className="border-t border-line px-4 py-2 lg:hidden">
            <label className="text-xs text-muted">
              示例
              <select
                className="mt-1 h-9 w-full rounded-lg border border-line-strong bg-white px-2 text-sm"
                value={current?.id ?? ""}
                disabled={running}
                onChange={(event) => {
                  const next = examples.find((item) => item.id === event.target.value)
                  if (next) loadExample(next)
                }}
              >
                {examples.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </aside>
      </div>
    </div>
  )
}
