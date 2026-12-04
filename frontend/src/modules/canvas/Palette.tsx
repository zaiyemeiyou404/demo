import { useMemo, useState } from "react"
import { Search } from "lucide-react"
import { nodeMeta } from "@/modules/canvas/nodeMeta.ts"
import { nodeVisual } from "@/modules/canvas/nodeVisuals.tsx"
import type { NodeType } from "@/modules/workflow/types.ts"

const groups: { title: string; types: NodeType[] }[] = [
  { title: "流程", types: ["input", "end"] },
  { title: "模型与工具", types: ["llm", "agent", "tool", "memory"] },
  { title: "逻辑", types: ["branch"] },
]

export function NodePicker({ onAdd }: { onAdd: (type: NodeType) => void }) {
  const [query, setQuery] = useState("")
  const needle = query.trim().toLowerCase()
  const filtered = useMemo(
    () =>
      groups
        .map((group) => ({
          ...group,
          types: group.types.filter((type) => {
            const meta = nodeMeta[type]
            const haystack = `${meta.label} ${meta.kicker} ${meta.hint}`.toLowerCase()
            return needle === "" || haystack.includes(needle)
          }),
        }))
        .filter((group) => group.types.length > 0),
    [needle],
  )

  return (
    <div className="w-[280px] overflow-hidden rounded-2xl border border-line bg-white shadow-[0_12px_32px_rgb(16_24_40_/_0.12)]">
      <div className="border-b border-line px-3 pt-3">
        <div className="flex gap-4 text-sm">
          <span className="border-b-2 border-accent pb-2 font-medium text-accent">节点</span>
          <span className="pb-2 text-muted">工具在节点里选择</span>
        </div>
        <label className="mt-3 mb-3 flex items-center gap-2 rounded-lg bg-paper-2 px-2.5 py-1.5 text-muted">
          <Search className="h-3.5 w-3.5" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索节点"
            className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-subtle"
          />
        </label>
      </div>
      <div className="max-h-[360px] overflow-auto px-2 py-2">
        {filtered.length === 0 ? (
          <p className="px-2 py-6 text-center text-sm text-muted">没有匹配的节点</p>
        ) : (
          filtered.map((group) => (
            <div key={group.title} className="mb-2">
              <div className="px-2 py-1 text-[11px] font-medium tracking-wide text-subtle">{group.title}</div>
              {group.types.map((type) => {
                const meta = nodeMeta[type]
                const visual = nodeVisual[type]
                const Icon = visual.icon
                return (
                  <button
                    key={type}
                    type="button"
                    onClick={() => onAdd(type)}
                    className="flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-left hover:bg-paper-2"
                  >
                    <span className={`grid h-7 w-7 place-items-center rounded-lg text-white ${visual.tile}`}>
                      <Icon className="h-3.5 w-3.5" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-sm font-medium text-ink">{meta.label}</span>
                      <span className="block truncate text-xs text-muted">{meta.hint}</span>
                    </span>
                  </button>
                )
              })}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
