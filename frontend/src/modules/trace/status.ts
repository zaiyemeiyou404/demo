import type { TraceEvent } from "@/modules/workflow/types.ts"

export type NodeRunStatus = "idle" | "running" | "done" | "error"

export function statusFromEvents(events: TraceEvent[]): Record<string, NodeRunStatus> {
  const map: Record<string, NodeRunStatus> = {}
  for (const event of events) {
    if (!event.node_id) continue
    if (event.kind === "node_completed") map[event.node_id] = "done"
    else if (event.kind === "node_error") map[event.node_id] = "error"
    else map[event.node_id] = "running"
  }
  return map
}
