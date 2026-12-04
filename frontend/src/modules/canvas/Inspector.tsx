import { useState } from "react"
import { Button } from "@/components/ui/button.tsx"
import { Input } from "@/components/ui/input.tsx"
import { Textarea } from "@/components/ui/textarea.tsx"
import type { FlowNode } from "@/modules/canvas/nodeTypes.ts"
import { nodeMeta } from "@/modules/canvas/nodeMeta.ts"
import { nodeVisual } from "@/modules/canvas/nodeVisuals.tsx"
import { flag, stringList, text } from "@/modules/workflow/fields.ts"
import type { NodeType, ToolSpec } from "@/modules/workflow/types.ts"

type InspectorProps = {
  node: FlowNode | null
  tools: ToolSpec[]
  onChange: (patch: Record<string, unknown>) => void
  onDelete: () => void
}

export function Inspector({ node, tools, onChange, onDelete }: InspectorProps) {
  if (!node || !node.type) {
    return (
      <div className="px-4 py-8 text-center">
        <p className="text-sm font-medium text-ink">未选择节点</p>
        <p className="mt-1 text-xs leading-5 text-muted">点选画布上的节点，在这里修改它的设置。</p>
      </div>
    )
  }
  const type = node.type as NodeType
  const meta = nodeMeta[type]
  const visual = nodeVisual[type]
  const Icon = visual.icon
  return (
    <div className="px-4 py-4">
      <div className="flex items-center gap-2.5">
        <span className={`grid h-8 w-8 place-items-center rounded-lg text-white ${visual.tile}`}>
          <Icon className="h-4 w-4" />
        </span>
        <div>
          <div className="text-sm font-semibold text-ink">{text(node.data, "label") || meta.label}</div>
          <div className="text-xs text-muted">{meta.kicker}</div>
        </div>
      </div>
      <div className="mt-5 text-[11px] font-semibold tracking-[0.08em] text-subtle">设置</div>
      <label className="mt-3 block text-xs font-medium text-[#344054]">
        名称
        <Input
          className="mt-1"
          value={text(node.data, "label")}
          onChange={(event) => onChange({ label: event.target.value })}
        />
      </label>
      {type === "llm" ? <LlmFields node={node} tools={tools} onChange={onChange} /> : null}
      {type === "agent" ? <AgentFields node={node} tools={tools} onChange={onChange} /> : null}
      {type === "tool" ? <ToolFields node={node} tools={tools} onChange={onChange} /> : null}
      {type === "branch" ? <BranchFields node={node} onChange={onChange} /> : null}
      {type === "memory" ? <MemoryFields node={node} onChange={onChange} /> : null}
      <Button type="button" variant="ghost" size="sm" className="mt-4 px-0 text-rose" onClick={onDelete}>
        删除这个节点
      </Button>
    </div>
  )
}

function LlmFields({
  node,
  tools,
  onChange,
}: {
  node: FlowNode
  tools: ToolSpec[]
  onChange: (patch: Record<string, unknown>) => void
}) {
  const selected = stringList(node.data, "tool_names")
  return (
    <div className="mt-3 space-y-3">
      <label className="block text-xs text-muted">
        系统提示词
        <Textarea
          className="mt-1"
          value={text(node.data, "system_prompt")}
          onChange={(event) => onChange({ system_prompt: event.target.value })}
        />
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={flag(node.data, "include_memory")}
          onChange={(event) => onChange({ include_memory: event.target.checked })}
        />
        把短期记忆放进提示词
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={flag(node.data, "use_tools")}
          onChange={(event) => {
            if (!event.target.checked) {
              onChange({ use_tools: false })
              return
            }
            const names = selected.length ? selected : tools.some((tool) => tool.name === "calculator") ? ["calculator"] : []
            onChange({ use_tools: true, tool_names: names })
          }}
        />
        允许在这个节点里调用工具
      </label>
      {flag(node.data, "use_tools") ? (
        <fieldset className="space-y-1">
          <legend className="text-xs text-muted">可用工具</legend>
          {tools.map((tool) => (
            <label key={tool.name} className="flex items-start gap-2 text-sm">
              <input
                type="checkbox"
                className="mt-1"
                checked={selected.includes(tool.name)}
                onChange={(event) => {
                  const next = event.target.checked
                    ? [...selected, tool.name]
                    : selected.filter((name) => name !== tool.name)
                  onChange({ tool_names: next })
                }}
              />
              <span>
                <span className="font-mono text-xs">{tool.name}</span>
                <span className="block text-xs text-muted">{tool.description}</span>
              </span>
            </label>
          ))}
          <label className="block pt-1 text-xs text-muted">
            最多工具轮数
            <Input
              className="mt-1"
              type="number"
              min={0}
              max={6}
              value={Number(node.data.max_tool_rounds ?? 2)}
              onChange={(event) => onChange({ max_tool_rounds: Number(event.target.value) })}
            />
          </label>
        </fieldset>
      ) : null}
    </div>
  )
}

function AgentFields({
  node,
  tools,
  onChange,
}: {
  node: FlowNode
  tools: ToolSpec[]
  onChange: (patch: Record<string, unknown>) => void
}) {
  const selected = stringList(node.data, "tool_names")
  return (
    <div className="mt-3 space-y-3">
      <label className="block text-xs font-medium text-[#344054]">
        系统提示词
        <Textarea
          className="mt-1"
          value={text(node.data, "system_prompt")}
          onChange={(event) => onChange({ system_prompt: event.target.value })}
        />
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={flag(node.data, "include_memory")}
          onChange={(event) => onChange({ include_memory: event.target.checked })}
        />
        把短期记忆放进提示词
      </label>
      <fieldset className="space-y-1">
        <legend className="text-xs font-medium text-[#344054]">允许的工具</legend>
        {tools.map((tool) => (
          <label key={tool.name} className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={selected.includes(tool.name)}
              onChange={(event) => {
                const next = event.target.checked
                  ? [...selected, tool.name]
                  : selected.filter((name) => name !== tool.name)
                onChange({ tool_names: next })
              }}
            />
            <span>
              <span className="font-mono text-xs">{tool.name}</span>
              <span className="block text-xs text-muted">{tool.description}</span>
            </span>
          </label>
        ))}
      </fieldset>
      <label className="block text-xs font-medium text-[#344054]">
        决策方式
        <select
          className="mt-1 h-9 w-full rounded-lg border border-line-strong bg-white px-2 text-sm"
          value={text(node.data, "decision", "model")}
          onChange={(event) => onChange({ decision: event.target.value })}
        >
          <option value="model">模型决策</option>
          <option value="rule">规则决策</option>
        </select>
      </label>
      <label className="block text-xs font-medium text-[#344054]">
        最大步数
        <Input
          className="mt-1"
          type="number"
          min={1}
          max={6}
          value={Number(node.data.max_steps ?? 4)}
          onChange={(event) => onChange({ max_steps: Number(event.target.value) })}
        />
      </label>
      <p className="text-xs leading-5 text-muted">每一步先思考，需要时调用工具并读取观察，直到给出最终回答或用完步数。</p>
    </div>
  )
}

function ToolFields({
  node,
  tools,
  onChange,
}: {
  node: FlowNode
  tools: ToolSpec[]
  onChange: (patch: Record<string, unknown>) => void
}) {
  return (
    <div className="mt-3 space-y-3">
      <label className="block text-xs text-muted">
        工具
        <select
          className="mt-1 h-10 w-full rounded-full border border-line bg-card px-3 text-sm"
          value={text(node.data, "tool_name")}
          onChange={(event) => onChange({ tool_name: event.target.value })}
        >
          {tools.map((tool) => (
            <option key={tool.name} value={tool.name}>
              {tool.name}
            </option>
          ))}
        </select>
      </label>
      <ArgumentsField
        key={node.id}
        value={node.data.arguments}
        onChange={(argumentsValue) => onChange({ arguments: argumentsValue })}
      />
      <p className="text-xs leading-5 text-muted">
        参数里可以写 {"{{input}}"}、{"{{output.field}}"}、{"{{memory.key}}"}。
      </p>
    </div>
  )
}

function ArgumentsField({
  value,
  onChange,
}: {
  value: unknown
  onChange: (next: Record<string, unknown>) => void
}) {
  const [draft, setDraft] = useState(() => JSON.stringify(value ?? {}, null, 2))
  const [error, setError] = useState<string | null>(null)
  return (
    <label className="block text-xs text-muted">
      参数 JSON
      <Textarea
        className="mt-1 font-mono text-xs"
        value={draft}
        onChange={(event) => {
          const next = event.target.value
          setDraft(next)
          try {
            const parsed = JSON.parse(next) as unknown
            if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
              setError("参数需要是一个 JSON 对象。")
              return
            }
            setError(null)
            onChange(parsed as Record<string, unknown>)
          } catch {
            setError("JSON 还没写完。")
          }
        }}
      />
      {error ? <span className="mt-1 block text-clay">{error}</span> : null}
    </label>
  )
}

function BranchFields({
  node,
  onChange,
}: {
  node: FlowNode
  onChange: (patch: Record<string, unknown>) => void
}) {
  return (
    <div className="mt-3 space-y-3">
      <label className="block text-xs text-muted">
        条件
        <select
          className="mt-1 h-10 w-full rounded-full border border-line bg-card px-3 text-sm"
          value={text(node.data, "op", "contains")}
          onChange={(event) => onChange({ op: event.target.value })}
        >
          <option value="json_eq">JSON 字段相等</option>
          <option value="contains">文本包含</option>
          <option value="truthy">值为真</option>
        </select>
      </label>
      <label className="block text-xs text-muted">
        字段路径
        <Input
          className="mt-1"
          value={text(node.data, "path")}
          placeholder="例如 route"
          onChange={(event) => onChange({ path: event.target.value })}
        />
      </label>
      <label className="block text-xs text-muted">
        期望值
        <Input
          className="mt-1"
          value={text(node.data, "value")}
          placeholder="例如 calculate"
          onChange={(event) => onChange({ value: event.target.value })}
        />
      </label>
    </div>
  )
}

function MemoryFields({
  node,
  onChange,
}: {
  node: FlowNode
  onChange: (patch: Record<string, unknown>) => void
}) {
  const action = text(node.data, "action", "write")
  return (
    <div className="mt-3 space-y-3">
      <label className="block text-xs text-muted">
        动作
        <select
          className="mt-1 h-10 w-full rounded-full border border-line bg-card px-3 text-sm"
          value={action}
          onChange={(event) => onChange({ action: event.target.value })}
        >
          <option value="write">写入</option>
          <option value="read">读取</option>
        </select>
      </label>
      <label className="block text-xs text-muted">
        键
        <Input className="mt-1" value={text(node.data, "key", "note")} onChange={(event) => onChange({ key: event.target.value })} />
      </label>
      {action !== "read" ? (
        <label className="block text-xs text-muted">
          写入内容
          <Input
            className="mt-1 font-mono text-xs"
            value={text(node.data, "value_template", "{{upstream}}")}
            onChange={(event) => onChange({ value_template: event.target.value })}
          />
        </label>
      ) : null}
    </div>
  )
}
