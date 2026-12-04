import type { StudioNodeData } from "@/modules/canvas/nodeTypes.ts"

export function text(data: StudioNodeData, key: string, fallback = ""): string {
  const value = data[key]
  return typeof value === "string" ? value : fallback
}

export function flag(data: StudioNodeData, key: string): boolean {
  return data[key] === true
}

export function stringList(data: StudioNodeData, key: string): string[] {
  const value = data[key]
  if (!Array.isArray(value)) return []
  return value.filter((item): item is string => typeof item === "string")
}

export function clip(value: string, limit: number): string {
  const trimmed = value.trim()
  if (trimmed.length <= limit) return trimmed
  return `${trimmed.slice(0, limit - 1)}…`
}
