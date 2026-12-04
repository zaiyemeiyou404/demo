import {
  Background,
  BackgroundVariant,
  Controls,
  ReactFlow,
  type Connection,
  type Edge,
  type OnEdgesChange,
  type OnNodesChange,
} from "@xyflow/react"
import { useEffect, useMemo, useState, type WheelEvent as ReactWheelEvent } from "react"
import { flowNodeTypes } from "@/modules/canvas/StudioNode.tsx"
import type { FlowNode } from "@/modules/canvas/nodeTypes.ts"
import type { NodeRunStatus } from "@/modules/trace/status.ts"

type CanvasBoardProps = {
  boardKey: number
  nodes: FlowNode[]
  edges: Edge[]
  status: Record<string, NodeRunStatus>
  onNodesChange: OnNodesChange<FlowNode>
  onEdgesChange: OnEdgesChange
  onConnect: (connection: Connection) => void
}

export function CanvasBoard({
  boardKey,
  nodes,
  edges,
  status,
  onNodesChange,
  onEdgesChange,
  onConnect,
}: CanvasBoardProps) {
  const visualNodes = useMemo(
    () =>
      nodes.map((node) => ({
        ...node,
        data: { ...node.data, status: status[node.id] ?? "idle" },
      })),
    [nodes, status],
  )
  const compact = useCompact()
  const visualEdges = useMemo(
    () =>
      edges.map((edge) => ({
        ...edge,
        animated: status[edge.source] === "running",
        style: { stroke: edgeColor(edge, status), strokeWidth: 1.7 },
      })),
    [edges, status],
  )

  return (
    <div className="h-full w-full" onWheelCapture={keepPageScrollOnSmallScreens}>
    <ReactFlow
      key={boardKey}
      className={compact ? "nowheel" : undefined}
      nodes={visualNodes}
      edges={visualEdges}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onConnect={onConnect}
      nodeTypes={flowNodeTypes}
      fitView
      fitViewOptions={{ padding: 0.24 }}
      minZoom={0.2}
      maxZoom={1.4}
      zoomOnScroll={!compact}
      panOnDrag={!compact}
      preventScrolling={!compact}
      deleteKeyCode={["Backspace", "Delete"]}
      proOptions={{ hideAttribution: false }}
      defaultEdgeOptions={{ type: "smoothstep" }}
    >
      <Background variant={BackgroundVariant.Dots} gap={20} size={1.15} color="#d0d5dd" />
      <Controls showInteractive={false} position="bottom-right" />
    </ReactFlow>
    </div>
  )
}

function keepPageScrollOnSmallScreens(event: ReactWheelEvent<HTMLDivElement>) {
  if (window.matchMedia("(max-width: 1023px)").matches) event.stopPropagation()
}

function useCompact(): boolean {
  const [compact, setCompact] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(max-width: 1023px)").matches,
  )
  useEffect(() => {
    const query = window.matchMedia("(max-width: 1023px)")
    const apply = () => setCompact(query.matches)
    apply()
    query.addEventListener("change", apply)
    window.addEventListener("resize", apply)
    return () => {
      query.removeEventListener("change", apply)
      window.removeEventListener("resize", apply)
    }
  }, [])
  return compact
}

function edgeColor(edge: Edge, status: Record<string, NodeRunStatus>): string {
  const active =
    status[edge.source] === "running" ||
    status[edge.target] === "running" ||
    status[edge.target] === "done"
  if (edge.sourceHandle === "true") return active ? "#079455" : "#abefc6"
  if (edge.sourceHandle === "false") return active ? "#dc6803" : "#fedf89"
  return active ? "#155eef" : "#d0d5dd"
}
