import { useEffect, useRef } from "react"
import { Badge } from "@/components/ui/badge.tsx"
import type { NodeRunStatus } from "@/modules/trace/status.ts"
import type { TraceEvent } from "@/modules/workflow/types.ts"

type TracePanelProps = {
  hint: string
  phase: "idle" | "starting" | "running" | "succeeded" | "failed"
  events: TraceEvent[]
  finalOutput: string | null
  error: string | null
  activeLabel: string | null
}

export function TracePanel({ hint, phase, events, finalOutput, error, activeLabel }: TracePanelProps) {
  const visible = events.filter(isVisible)
  const scroller = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const node = scroller.current
    if (!node) return
    node.scrollTop = node.scrollHeight
  }, [events, finalOutput, phase])
  return (
    <div className="flex h-full flex-col">
      {phase === "running" && activeLabel ? (
        <p className="border-b border-line bg-accent-soft px-4 py-2 text-xs font-medium text-accent">
          正在执行：{activeLabel}
        </p>
      ) : null}
      <div ref={scroller} className="min-h-0 flex-1 overflow-auto px-4 py-3" aria-live="polite">
        {visible.length === 0 ? (
          <div className="rounded-xl bg-paper-2 px-3 py-4 text-sm leading-6 text-muted">{error ?? hint}</div>
        ) : (
          <ol className="space-y-2">
            {groupTrace(visible).map((block) =>
              block.kind === "round" ? (
                <RoundCard key={`round-${block.nodeId}-${block.n}`} round={block.n} events={block.events} />
              ) : (
                <TraceRow key={block.event.seq} event={block.event} />
              ),
            )}
          </ol>
        )}
        {error && visible.length > 0 ? (
          <p className="mt-3 rounded-xl bg-[#fef3f2] px-3 py-2 text-sm text-rose">{error}</p>
        ) : null}
        {phase === "succeeded" && finalOutput !== null ? (
          <div className="mt-4 rounded-xl border border-[#b2ccff] bg-accent-soft px-3 py-3">
            <div className="text-[11px] font-semibold tracking-wide text-accent">最终回答</div>
            <p className="mt-1.5 text-sm leading-6 whitespace-pre-wrap text-ink">
              {finalOutput || "结束节点没有留下文字。"}
            </p>
          </div>
        ) : null}
      </div>
    </div>
  )
}

function groupTrace(events: TraceEvent[]): Array<
  { kind: "round"; n: number; nodeId: string; events: TraceEvent[] } | { kind: "single"; event: TraceEvent }
> {
  const blocks: Array<
    { kind: "round"; n: number; nodeId: string; events: TraceEvent[] } | { kind: "single"; event: TraceEvent }
  > = []
  let index = 0
  while (index < events.length) {
    const event = events[index]
    if (event.iteration && event.kind !== "node_completed") {
      const round = event.iteration
      const nodeId = event.node_id
      const items: TraceEvent[] = []
      while (
        index < events.length &&
        events[index].iteration === round &&
        events[index].node_id === nodeId &&
        events[index].kind !== "node_completed"
      ) {
        items.push(events[index])
        index += 1
      }
      blocks.push({ kind: "round", n: round, nodeId, events: items })
    } else {
      blocks.push({ kind: "single", event })
      index += 1
    }
  }
  return blocks
}

function RoundCard({ round, events }: { round: number; events: TraceEvent[] }) {
  return (
    <li className="overflow-hidden rounded-xl border border-line bg-white">
      <div className="bg-accent-soft px-3 py-1.5 text-xs font-semibold text-accent">第 {round} 轮</div>
      <div className="space-y-2 px-3 py-2">
        {events.map((event) => (
          <RoundStep key={event.seq} event={event} />
        ))}
      </div>
    </li>
  )
}

function RoundStep({ event }: { event: TraceEvent }) {
  if (event.kind === "thought") {
    return (
      <div>
        <div className="text-[11px] font-semibold text-indigo">思考</div>
        <p className="mt-0.5 text-sm leading-6 text-ink">{event.thought}</p>
      </div>
    )
  }
  if (event.kind === "tool_call" && event.tool_call) {
    return (
      <div>
        <div className="text-[11px] font-semibold text-teal">行动</div>
        <p className="mt-0.5 font-mono text-xs text-teal">{event.tool_call.name}</p>
        <pre className="mt-1 overflow-auto rounded-lg bg-paper-2 px-2 py-1.5 font-mono text-[11px] leading-5 whitespace-pre-wrap text-ink">
          {JSON.stringify(event.tool_call.arguments, null, 2)}
        </pre>
      </div>
    )
  }
  if (event.kind === "observation") {
    return (
      <div>
        <div className="text-[11px] font-semibold text-green">观察</div>
        <p className="mt-0.5 text-sm leading-6 whitespace-pre-wrap text-ink">{event.observation}</p>
      </div>
    )
  }
  return null
}

function TraceRow({ event }: { event: TraceEvent }) {
  if (event.kind === "node_started") {
    return <li className="font-mono text-[11px] text-muted">{event.title}</li>
  }
  if (event.kind === "thought") {
    return (
      <li className="rounded-xl border border-line bg-white px-3 py-2">
        <RowLabel tone="indigo" kind="思考" title={event.title} />
        <p className="mt-1 text-sm leading-6 text-ink">{event.thought}</p>
      </li>
    )
  }
  if (event.kind === "tool_call" && event.tool_call) {
    return (
      <li className="rounded-xl border border-line bg-white px-3 py-2">
        <RowLabel tone="teal" kind="工具调用" title={event.title} />
        <p className="mt-1 font-mono text-xs text-teal">{event.tool_call.name}</p>
        <pre className="mt-1 overflow-auto whitespace-pre-wrap font-mono text-[11px] leading-5 text-ink">
          {JSON.stringify(event.tool_call.arguments, null, 2)}
        </pre>
      </li>
    )
  }
  if (event.kind === "observation") {
    return (
      <li className="rounded-xl border border-[#99f6e0] bg-[#f0fdf9] px-3 py-2">
        <RowLabel tone="teal" kind="观察" title={event.title} />
        <p className="mt-1 whitespace-pre-wrap text-sm leading-6">{event.observation}</p>
      </li>
    )
  }
  if (event.kind === "branch") {
    return (
      <li className="rounded-xl border border-line bg-white px-3 py-2">
        <RowLabel tone="green" kind="分支" title={event.title} />
        <p className="mt-1 text-sm leading-6 text-muted">{event.detail}</p>
      </li>
    )
  }
  if (event.kind === "memory") {
    return (
      <li className="rounded-xl border border-line bg-white px-3 py-2">
        <RowLabel tone="blue" kind="记忆" title={event.title} />
        <p className="mt-1 whitespace-pre-wrap text-sm leading-6">{event.detail}</p>
      </li>
    )
  }
  if (event.kind === "node_error") {
    return (
      <li className="rounded-xl bg-[#fef3f2] px-3 py-2">
        <RowLabel tone="rose" kind="失败" title={event.title} />
        <p className="mt-1 text-sm leading-6 text-rose">{event.detail}</p>
      </li>
    )
  }
  return (
    <li className="rounded-xl bg-paper-2 px-3 py-2">
      <RowLabel
        tone="neutral"
        kind={
          event.title.includes("最终回答") ? "最终回答" : event.node_type === "end" ? "回答" : "输出"
        }
        title={event.title}
      />
      {event.detail ? <p className="mt-1 whitespace-pre-wrap text-sm leading-6">{event.detail}</p> : null}
    </li>
  )
}

function RowLabel({
  tone,
  kind,
  title,
}: {
  tone: "neutral" | "blue" | "indigo" | "teal" | "green" | "orange" | "rose"
  kind: string
  title: string
}) {
  return (
    <div className="flex items-center justify-between gap-2">
      <Badge tone={tone}>{kind}</Badge>
      <span className="truncate text-[11px] text-muted">{title}</span>
    </div>
  )
}

export function activeNodeLabel(
  status: Record<string, NodeRunStatus>,
  labels: Record<string, string>,
): string | null {
  const running = Object.entries(status).find(([, value]) => value === "running")
  if (!running) return null
  return labels[running[0]] ?? running[0]
}

function isVisible(event: TraceEvent): boolean {
  if (event.kind === "run_completed" || event.kind === "module") return false
  if (
    event.kind === "node_completed" &&
    event.node_type !== "end" &&
    event.node_type !== "input" &&
    event.node_type !== "llm" &&
    event.node_type !== "agent"
  ) {
    return false
  }
  return true
}
