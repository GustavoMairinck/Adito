export interface SavedChartBuilderFilter {
  view: string
  column: string
  op: string
  value: string
  value2: string
  values: string[]
  own?: boolean
  shortcut?: boolean
  period?: string
  n?: number
  unit?: string
  rangeKind?: 'month' | 'date'
}

export interface SavedChartBuilderConfig {
  values: Array<{ view: string; column: string; agg: string; count?: boolean }>
  x: { view: string; column: string } | null
  legend: { view: string; column: string } | null
  filters: SavedChartBuilderFilter[]
  chosenKind: string
  limit: number
  sort: 'value' | 'label'
}

export interface PendingExplorerChartConfig {
  widgetId?: string
  title?: string
  config: SavedChartBuilderConfig
}

export interface PendingExplorerSql {
  sql: string
  title?: string
}

const STORAGE_KEY = 'adito_explorer_chart_configs_v1'

let pendingChartConfig: PendingExplorerChartConfig | null = null
let pendingExplorerSql: PendingExplorerSql | null = null

function readStorageMap(): Record<string, SavedChartBuilderConfig> {
  if (typeof window === 'undefined') return {}
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

function writeStorageMap(map: Record<string, SavedChartBuilderConfig>): void {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(map))
  } catch {
    // Ignora falha de quota/storage privado.
  }
}

export function saveExplorerChartConfig(widgetId: string, config: SavedChartBuilderConfig): void {
  if (!widgetId) return
  const map = readStorageMap()
  map[widgetId] = config
  writeStorageMap(map)
}

export function getExplorerChartConfig(widgetId: string): SavedChartBuilderConfig | null {
  if (!widgetId) return null
  return readStorageMap()[widgetId] ?? null
}

export function hasExplorerChartConfig(widgetId: string): boolean {
  return getExplorerChartConfig(widgetId) !== null
}

export function removeExplorerChartConfig(widgetId: string): void {
  if (!widgetId) return
  const map = readStorageMap()
  if (widgetId in map) {
    delete map[widgetId]
    writeStorageMap(map)
  }
}

export function setPendingExplorerChartConfig(payload: PendingExplorerChartConfig): void {
  pendingChartConfig = payload
}

export function consumePendingExplorerChartConfig(): PendingExplorerChartConfig | null {
  const next = pendingChartConfig
  pendingChartConfig = null
  return next
}

export function setPendingExplorerSql(payload: PendingExplorerSql): void {
  pendingExplorerSql = payload
}

export function consumePendingExplorerSql(): PendingExplorerSql | null {
  const next = pendingExplorerSql
  pendingExplorerSql = null
  return next
}
