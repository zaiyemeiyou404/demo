import type { NodeType } from "@/modules/workflow/types.ts"
import type { StudioNodeData } from "@/modules/canvas/nodeTypes.ts"

export const defaultData: Record<NodeType, StudioNodeData> = {
  input: { label: "输入" },
  llm: {
    label: "模型",
    system_prompt: "你是教学助手。用简洁的中文回答上一步的内容。",
    include_memory: false,
    use_tools: false,
    tool_names: [],
    max_tool_rounds: 2,
  },
  agent: {
    label: "Agent",
    system_prompt:
      "你是教学用的智能体。先思考，再决定要不要调用工具。遇到算术必须调用计算器，不要心算。拿到观察结果后，用一句话给出最终回答。",
    include_memory: false,
    tool_names: ["calculator"],
    max_steps: 4,
  },
  tool: {
    label: "工具",
    tool_name: "calculator",
    arguments: { expression: "{{output.expression}}" },
  },
  branch: {
    label: "分支",
    op: "contains",
    path: "",
    value: "",
  },
  memory: {
    label: "记忆",
    action: "write",
    key: "note",
    value_template: "{{upstream}}",
  },
  end: { label: "结束" },
}
