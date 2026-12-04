export const nodeTypes = ["input", "llm", "agent", "tool", "branch", "memory", "end"] as const

export type NodeType = (typeof nodeTypes)[number]

export type WorkflowNode = {
  id: string
  type: NodeType
  position: { x: number; y: number }
  data: Record<string, unknown>
}

export type WorkflowEdge = {
  id: string
  source: string
  target: string
  source_handle?: string | null
  target_handle?: string | null
}

export type WorkflowGraph = {
  id: string
  name: string
  description: string
  hint: string
  sample_input: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
}

export type ToolSpec = {
  name: string
  description: string
  parameters: Record<string, unknown>
}

export type Meta = {
  node_types: string[]
  providers: { id: string; label: string }[]
  defaults: {
    openai_base_url: string
    openai_model: string
  }
}

export type TraceKind =
  | "node_started"
  | "thought"
  | "tool_call"
  | "observation"
  | "branch"
  | "memory"
  | "node_completed"
  | "node_error"
  | "module"
  | "run_completed"

export type TraceEvent = {
  seq: number
  kind: TraceKind
  node_id: string
  node_type: string
  title: string
  detail?: string | null
  thought?: string | null
  tool_call?: { name: string; arguments: Record<string, unknown>; id?: string | null } | null
  observation?: string | null
  output?: unknown
  handle?: string | null
  run_status?: string | null
  iteration?: number | null
  at?: string
}

export type ModelProvider = "mock" | "openai_compatible"

export type ModelChoice = {
  provider: ModelProvider
  base_url: string
  api_key: string
  model: string
}
