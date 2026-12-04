import type { NodeType } from "@/modules/workflow/types.ts"
import type { StudioNodeData } from "@/modules/canvas/nodeTypes.ts"
import { clip, text } from "@/modules/workflow/fields.ts"

export type NodeTone = "clay" | "amber" | "teal" | "iris" | "sea" | "pine"

export const nodeMeta: Record<
  NodeType,
  { label: string; kicker: string; hint: string; tone: NodeTone; hasTarget: boolean; hasSource: boolean }
> = {
  input: {
    label: "输入",
    kicker: "Input",
    hint: "这次运行的问题",
    tone: "clay",
    hasTarget: false,
    hasSource: true,
  },
  llm: {
    label: "模型",
    kicker: "LLM",
    hint: "推理，也可在节点内调用工具",
    tone: "amber",
    hasTarget: true,
    hasSource: true,
  },
  agent: {
    label: "Agent",
    kicker: "ReAct",
    hint: "思考、行动、观察，直到可以回答",
    tone: "iris",
    hasTarget: true,
    hasSource: true,
  },
  tool: {
    label: "工具",
    kicker: "Tool",
    hint: "调用注册表里的一个工具",
    tone: "teal",
    hasTarget: true,
    hasSource: true,
  },
  branch: {
    label: "分支",
    kicker: "Branch",
    hint: "按条件走「是」或「否」",
    tone: "iris",
    hasTarget: true,
    hasSource: false,
  },
  memory: {
    label: "记忆",
    kicker: "Memory",
    hint: "写下或读出这次运行的短期记忆",
    tone: "sea",
    hasTarget: true,
    hasSource: true,
  },
  end: {
    label: "结束",
    kicker: "End",
    hint: "收集最终回答",
    tone: "pine",
    hasTarget: true,
    hasSource: false,
  },
}

export function summarize(type: NodeType, data: StudioNodeData): string {
  if (type === "input") return "把这次的问题送进图里"
  if (type === "llm" || type === "agent") {
    const first = text(data, "system_prompt").split("\n")[0] ?? ""
    if (type === "agent") {
      const steps = data.max_steps
      const prefix = typeof steps === "number" ? `最多 ${steps} 步 · ` : ""
      return first ? `${prefix}${clip(first, 42)}` : "思考 → 行动 → 观察"
    }
    return first ? clip(first, 72) : "调用模型"
  }
  if (type === "tool") return text(data, "tool_name") || "选择一个工具"
  if (type === "branch") {
    const op = text(data, "op") || "contains"
    const path = text(data, "path")
    const value = text(data, "value")
    if (op === "json_eq") return `${path || "output"} = ${value}`
    if (op === "truthy") return path ? `${path} 为真` : "上一步为真"
    return value ? `包含「${value}」` : "包含一段文字"
  }
  if (type === "memory") {
    const action = text(data, "action") === "read" ? "读取" : "写入"
    return `${action} ${text(data, "key") || "note"}`
  }
  return "收集最终回答"
}
