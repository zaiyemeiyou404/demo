import type { Edge } from "@xyflow/react"
import type { FlowNode } from "@/modules/canvas/nodeTypes.ts"
import type { NodeType, WorkflowGraph } from "@/modules/workflow/types.ts"

const nodeTypeSet = new Set<string>(["input", "llm", "agent", "tool", "branch", "memory", "end"])

export function toFlow(graph: WorkflowGraph): { nodes: FlowNode[]; edges: Edge[] } {
  return {
    nodes: graph.nodes.map((node) => ({
      id: node.id,
      type: node.type,
      position: node.position,
      data: {
        ...node.data,
        label: typeof node.data.label === "string" ? node.data.label : node.type,
      },
    })),
    edges: graph.edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      sourceHandle: edge.source_handle ?? undefined,
      targetHandle: edge.target_handle ?? undefined,
      type: "smoothstep",
    })),
  }
}

export function toWorkflowGraph(input: {
  id: string
  name: string
  description: string
  hint: string
  sampleInput: string
  nodes: FlowNode[]
  edges: Edge[]
}): WorkflowGraph {
  return {
    id: input.id,
    name: input.name,
    description: input.description,
    hint: input.hint,
    sample_input: input.sampleInput,
    nodes: input.nodes.map((node) => {
      if (!node.type || !nodeTypeSet.has(node.type)) {
        throw new Error("有节点缺少可以执行的类型。")
      }
      const data = { ...node.data }
      delete data.status
      return {
        id: node.id,
        type: node.type as NodeType,
        position: { x: node.position.x, y: node.position.y },
        data,
      }
    }),
    edges: input.edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      source_handle: edge.sourceHandle ?? null,
      target_handle: edge.targetHandle ?? null,
    })),
  }
}
