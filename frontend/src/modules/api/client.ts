import type { Meta, ToolSpec, TraceEvent, WorkflowGraph } from "@/modules/workflow/types.ts"

export type CreateRunBody = {
  graph: WorkflowGraph
  user_input: string
  pace_ms: number
  model: {
    provider: "mock" | "openai_compatible"
    base_url?: string | null
    api_key?: string | null
    model?: string | null
  }
}

async function readError(response: Response): Promise<string> {
  const payload = (await response.json().catch(() => null)) as { detail?: unknown } | null
  const detail = payload?.detail
  if (detail && typeof detail === "object" && "errors" in detail) {
    const errors = (detail as { errors?: unknown }).errors
    if (Array.isArray(errors)) return errors.map(String).join("\n")
  }
  if (typeof detail === "string") return detail
  return `请求失败（${response.status}）`
}

export async function fetchExamples(): Promise<WorkflowGraph[]> {
  const response = await fetch("/api/examples")
  if (!response.ok) throw new Error(await readError(response))
  return response.json() as Promise<WorkflowGraph[]>
}

export async function fetchTools(): Promise<ToolSpec[]> {
  const response = await fetch("/api/tools")
  if (!response.ok) throw new Error(await readError(response))
  return response.json() as Promise<ToolSpec[]>
}

export async function fetchMeta(): Promise<Meta> {
  const response = await fetch("/api/meta")
  if (!response.ok) throw new Error(await readError(response))
  return response.json() as Promise<Meta>
}

export async function createRun(body: CreateRunBody): Promise<{ id: string; status: string }> {
  const response = await fetch("/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error(await readError(response))
  return response.json() as Promise<{ id: string; status: string }>
}

export function streamRun(
  runId: string,
  onEvent: (event: TraceEvent) => void,
  onDone: (payload: { status: string; final_output: string | null; error: string | null }) => void,
): () => void {
  const source = new EventSource(`/api/runs/${runId}/events`)
  source.addEventListener("trace", (message) => {
    const event = JSON.parse((message as MessageEvent).data) as TraceEvent
    onEvent(event)
  })
  source.addEventListener("done", (message) => {
    const payload = JSON.parse((message as MessageEvent).data) as {
      status: string
      final_output: string | null
      error: string | null
    }
    onDone(payload)
    source.close()
  })
  return () => source.close()
}
