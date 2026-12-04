import { useEffect, useState } from "react"
import { fetchExamples, fetchMeta, fetchTools } from "@/modules/api/client.ts"
import type { Meta, ToolSpec, WorkflowGraph } from "@/modules/workflow/types.ts"

export type CatalogState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; examples: WorkflowGraph[]; tools: ToolSpec[]; meta: Meta }

export function useCatalog() {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState<CatalogState>({ status: "loading" })

  useEffect(() => {
    let cancelled = false
    Promise.all([fetchExamples(), fetchTools(), fetchMeta()])
      .then(([examples, tools, meta]) => {
        if (!cancelled) setState({ status: "ready", examples, tools, meta })
      })
      .catch((error: unknown) => {
        if (cancelled) return
        const message = error instanceof Error ? error.message : "连接失败"
        setState({ status: "error", message })
      })
    return () => {
      cancelled = true
    }
  }, [attempt])

  return {
    state,
    retry: () => {
      setState({ status: "loading" })
      setAttempt((value) => value + 1)
    },
  }
}
