import type { ModelChoice } from "@/modules/workflow/types.ts"

const STORAGE_KEY = "xunji.model.v1"

export function loadModelChoice(): ModelChoice {
  const fallback: ModelChoice = {
    provider: "mock",
    base_url: "http://127.0.0.1:11434/v1",
    api_key: "",
    model: "qwen2.5:7b",
  }
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return fallback
    const parsed = JSON.parse(raw) as Partial<ModelChoice>
    if (parsed.provider !== "mock" && parsed.provider !== "openai_compatible") return fallback
    return {
      provider: parsed.provider,
      base_url: parsed.base_url || fallback.base_url,
      api_key: parsed.api_key ?? "",
      model: parsed.model || fallback.model,
    }
  } catch {
    return fallback
  }
}

export function saveModelChoice(choice: ModelChoice) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(choice))
}

export function hasSavedModelChoice(): boolean {
  return localStorage.getItem(STORAGE_KEY) !== null
}
