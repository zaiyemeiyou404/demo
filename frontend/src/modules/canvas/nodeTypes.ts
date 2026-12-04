import type { Node, NodeProps } from "@xyflow/react"
import type { NodeType } from "@/modules/workflow/types.ts"

export type StudioNodeData = {
  label: string
} & Record<string, unknown>

export type FlowNode = Node<StudioNodeData, NodeType>

export type StudioNodeProps = NodeProps<FlowNode>
