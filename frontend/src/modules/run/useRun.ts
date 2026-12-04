import { useCallback, useEffect, useRef, useState } from "react"
import { createRun, streamRun, type CreateRunBody } from "@/modules/api/client.ts"
import type { TraceEvent } from "@/modules/workflow/types.ts"

export type RunPhase = "idle" | "starting" | "running" | "succeeded" | "failed"

export function useRun() {
  const [events, setEvents] = useState<TraceEvent[]>([])
  const [phase, setPhase] = useState<RunPhase>("idle")
  const [finalOutput, setFinalOutput] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const closeRef = useRef<(() => void) | null>(null)

  const reset = useCallback(() => {
    closeRef.current?.()
    closeRef.current = null
    setEvents([])
    setPhase("idle")
    setFinalOutput(null)
    setError(null)
  }, [])

  const start = useCallback(async (body: CreateRunBody) => {
    closeRef.current?.()
    closeRef.current = null
    setEvents([])
    setFinalOutput(null)
    setError(null)
    setPhase("starting")
    try {
      const created = await createRun(body)
      setPhase("running")
      closeRef.current = streamRun(
        created.id,
        (event) => {
          setEvents((current) => (current.some((item) => item.seq === event.seq) ? current : [...current, event]))
          if (event.kind === "run_completed") {
            setPhase(event.run_status === "succeeded" ? "succeeded" : "failed")
            if (typeof event.output === "string") setFinalOutput(event.output)
            if (event.run_status !== "succeeded" && event.detail) setError(event.detail)
          }
        },
        (payload) => {
          setPhase(payload.status === "succeeded" ? "succeeded" : "failed")
          if (typeof payload.final_output === "string") setFinalOutput(payload.final_output)
          if (payload.status !== "succeeded" && payload.error) setError(payload.error)
        },
      )
    } catch (caught) {
      setPhase("failed")
      setError(caught instanceof Error ? caught.message : "运行没有开始")
    }
  }, [])

  useEffect(() => () => closeRef.current?.(), [])

  return { events, phase, finalOutput, error, start, reset }
}
