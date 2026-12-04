import { createContext, useContext, type ReactNode } from "react"

type StudioActions = {
  onTestRun: () => void
  running: boolean
}

const StudioActionsContext = createContext<StudioActions | null>(null)

export function StudioActionsProvider({
  value,
  children,
}: {
  value: StudioActions
  children: ReactNode
}) {
  return <StudioActionsContext.Provider value={value}>{children}</StudioActionsContext.Provider>
}

export function useStudioActions(): StudioActions | null {
  return useContext(StudioActionsContext)
}
