import { Bot, Brain, Flag, GitBranch, House, Sparkles, Wrench, type LucideIcon } from "lucide-react"
import type { NodeType } from "@/modules/workflow/types.ts"

export const nodeVisual: Record<NodeType, { icon: LucideIcon; tile: string }> = {
  input: { icon: House, tile: "bg-[#155eef]" },
  llm: { icon: Sparkles, tile: "bg-[#6938ef]" },
  agent: { icon: Bot, tile: "bg-[#444ce7]" },
  tool: { icon: Wrench, tile: "bg-[#0e9384]" },
  branch: { icon: GitBranch, tile: "bg-[#079455]" },
  memory: { icon: Brain, tile: "bg-[#444ce7]" },
  end: { icon: Flag, tile: "bg-[#f79009]" },
}
