import { Handle, Position } from "@xyflow/react"
import { Play } from "lucide-react"
import { cn } from "@/lib/utils"
import { nodeMeta, summarize } from "@/modules/canvas/nodeMeta.ts"
import type { StudioNodeProps } from "@/modules/canvas/nodeTypes.ts"
import { useStudioActions } from "@/modules/canvas/studioActions.tsx"
import { nodeVisual } from "@/modules/canvas/nodeVisuals.tsx"
import type { NodeRunStatus } from "@/modules/trace/status.ts"
import type { NodeType } from "@/modules/workflow/types.ts"

const statusLabel: Record<NodeRunStatus, string> = {
  idle: "",
  running: "运行中",
  done: "已完成",
  error: "失败",
}

export function StudioNodeView({ id, data, type, selected }: StudioNodeProps) {
  const nodeType = (type ?? "llm") as NodeType
  const meta = nodeMeta[nodeType] ?? nodeMeta.llm
  const visual = nodeVisual[nodeType] ?? nodeVisual.llm
  const Icon = visual.icon
  const status = (data.status as NodeRunStatus | undefined) ?? "idle"
  const actions = useStudioActions()
  const summary = summarize(nodeType, data)

  return (
    <div
      className={cn(
        "studio-node relative w-[248px] rounded-2xl border bg-white px-3 py-2.5 shadow-[0_1px_2px_rgb(16_24_40_/_0.05),0_4px_12px_rgb(16_24_40_/_0.04)]",
        selected ? "border-accent shadow-[0_0_0_1px_#155eef]" : "border-[#e4e7ec]",
        status === "running" && "is-running border-accent",
        status === "error" && "border-rose",
      )}
    >
      {meta.hasTarget ? <Handle type="target" position={Position.Top} /> : null}
      <div className="flex items-center gap-2">
        <span className={cn("grid h-7 w-7 shrink-0 place-items-center rounded-lg text-white", visual.tile)}>
          <Icon className="h-3.5 w-3.5" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[13px] font-semibold text-ink">{data.label || meta.label}</div>
          <div className="text-[11px] text-muted">{nodeType === "input" ? "开始" : meta.kicker}</div>
        </div>
        {nodeType === "input" ? (
          <button
            type="button"
            aria-label="测试运行"
            className="nodrag grid h-7 w-7 place-items-center rounded-lg border border-line bg-white text-muted hover:text-accent"
            onClick={(event) => {
              event.stopPropagation()
              actions?.onTestRun()
            }}
            disabled={actions?.running}
          >
            <Play className="h-3.5 w-3.5 fill-current" />
          </button>
        ) : null}
        {statusLabel[status] ? (
          <span
            className={cn(
              "rounded-md px-1.5 py-0.5 text-[10px] font-medium",
              status === "running" && "bg-accent-soft text-accent",
              status === "done" && "bg-[#ecfdf3] text-green",
              status === "error" && "bg-[#fef3f2] text-rose",
            )}
          >
            {statusLabel[status]}
          </span>
        ) : null}
      </div>
      {summary ? (
        <div className="mt-2 truncate rounded-lg bg-paper-2 px-2 py-1.5 text-[12px] text-[#475467]">{summary}</div>
      ) : null}
      {nodeType === "branch" ? (
        <div className="mt-2 flex justify-between px-6 text-[11px] font-medium text-muted">
          <span>是</span>
          <span>否</span>
        </div>
      ) : null}
      {nodeType === "branch" ? (
        <>
          <Handle type="source" id="true" position={Position.Bottom} className="plus-handle" style={{ left: "32%" }} />
          <Handle type="source" id="false" position={Position.Bottom} className="plus-handle" style={{ left: "72%" }} />
        </>
      ) : null}
      {meta.hasSource ? <Handle type="source" position={Position.Bottom} className="plus-handle" /> : null}
      <span className="sr-only">{id}</span>
    </div>
  )
}

export const flowNodeTypes = {
  input: StudioNodeView,
  llm: StudioNodeView,
  agent: StudioNodeView,
  tool: StudioNodeView,
  branch: StudioNodeView,
  memory: StudioNodeView,
  end: StudioNodeView,
}
