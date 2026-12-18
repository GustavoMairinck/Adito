<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, type ComponentPublicInstance } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertCircle,
  AlertTriangle,
  BarChart2,
  Check,
  CheckCircle2,
  ChevronDown,
  Code2,
  Compass,
  Copy,
  FileText,
  GripVertical,
  Info,
  LayoutGrid,
  Loader2,
  Maximize2,
  MessageSquare,
  Minimize2,
  PanelLeft,
  PanelRight,
  PanelTop,
  Pencil,
  RefreshCw,
  Sparkles,
  Table,
  Trash2,
  X
} from 'lucide-vue-next'
import { escapeTooltipHtml, fmt, formatSeriesLabel } from '@/modules/chat/utils/format'
import VueApexCharts from 'vue3-apexcharts'
import type { ApexOptions } from 'apexcharts'

import AppSelect, { type AppSelectOption } from '@/common/components/AppSelect.vue'
import ConfirmModal from '@/common/components/feedback/ConfirmModal.vue'
import ChatSingleRecordCard from '@/modules/chat/components/ChatSingleRecordCard.vue'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import { useContextos } from '@/common/composables/useContextos'
import { useFontScale } from '@/common/composables/useFontScale'
import { usePersonalDashboard, type Widget } from '@/modules/dashboard/composables/usePersonalDashboard'
import DashboardReportModal, { type DashboardReportWidgetItem } from '@/modules/dashboard/components/DashboardReportModal.vue'
import WidgetTable from '@/modules/dashboard/components/WidgetTable.vue'
import {
  getExplorerChartConfig,
  hasExplorerChartConfig,
  removeExplorerChartConfig,
  setPendingExplorerChartConfig,
  setPendingExplorerSql,
} from '@/modules/dataExplorer/utils/chartBuilderStorage'
import { chartKeys } from '@/common/utils/chartKeys'
import { columnLabel } from '@/common/utils/friendlyNames'
import { canUsePie } from '@/modules/chat/utils/chartType'
import { GridLayout, GridItem } from 'grid-layout-plus'
import { axisKind, formatValue, valueKind } from '@/common/utils/valueFormat'
import {
  adjustRowNeighborWidth,
  buildWidgetLimitOptions,
  buildWidgetTypeOptions,
  computeHorizontalYAxisLayout,
  computeTableGridHeight,
  computeVerticalXAxisLayout,
  friendlyWidgetErrorMessage,
  gridRowHeightForFontScale,
  shouldGroupPieOthers,
  type GridLayoutBox,
} from '@/modules/dashboard/utils/chartLayout'

const {
  widgets,
  widgetData,
  loading,
  fetchWidgets,
  refreshWidgetData,
  updateWidget,
  updateWidgetsBulk,
  deleteWidget
} = usePersonalDashboard()

// --- Grid Size Helpers ---

type GridDimensions = {
  w: number
  h: number
}

const MIN_W_METRIC = 3
const MIN_H_METRIC = 5
const MAX_H_METRIC = 9
const MIN_W_TABLE = 4
const MIN_H_TABLE = 6
const MAX_H_TABLE = 18
const MIN_W_CHART = 4
const MIN_H_CHART = 10
const MAX_H_CHART = 20
const MAX_H_SINGLE_RECORD = 26

const gridResizeOption = {
  edges: { right: true, bottom: true, left: false, top: false },
}

const widgetSortOptions: AppSelectOption[] = [
  { value: 'none', label: 'Original' },
  { value: 'desc', label: 'Decrescente' },
  { value: 'asc', label: 'Crescente' },
]

function widgetSizeOptions(size?: string): AppSelectOption[] {
  const base: AppSelectOption[] = [
    { value: 'small', label: 'Pequeno' },
    { value: 'medium', label: 'Padrão' },
    { value: 'large', label: 'Largo' },
    { value: 'full', label: 'Tela cheia' },
  ]
  if (size?.includes?.(':')) {
    base.push({ value: size, label: 'Personalizado' })
  }
  return base
}

function getWidgetRawRowCount(widgetId: string): number {
  const data = widgetData.value[widgetId]
  return Array.isArray(data) ? data.length : 0
}

function getWidgetLimitOptions(widget: Widget): AppSelectOption[] {
  return buildWidgetLimitOptions(getWidgetRawRowCount(widget.id), widget.limit_rows || 0)
}

function shouldShowLimitControl(widget: Widget): boolean {
  if (widget.chart_type === 'pie') return false
  return getWidgetLimitOptions(widget).length > 1
}

const hasIndicatorWidgets = computed(() =>
  widgets.value.some((w: Widget) => w.chart_type === 'metric_card'),
)

const hasChartWidgets = computed(() =>
  widgets.value.some((w: Widget) => ['bar', 'line', 'horizontal_bar', 'area', 'pie'].includes(w.chart_type)),
)

const hasTableWidgets = computed(() =>
  widgets.value.some((w: Widget) => w.chart_type === 'table'),
)

const tableSortByWidget = ref<Record<string, { key: string | null; dir: 'asc' | 'desc' | null }>>({})

const getTableSort = (widgetId: string) =>
  tableSortByWidget.value[widgetId] ?? { key: null, dir: null }

const setTableSortKey = (widgetId: string, key: string | null) => {
  const current = getTableSort(widgetId)
  tableSortByWidget.value = {
    ...tableSortByWidget.value,
    [widgetId]: { ...current, key }
  }
}

const setTableSortDir = (widgetId: string, dir: 'asc' | 'desc' | null) => {
  const current = getTableSort(widgetId)
  tableSortByWidget.value = {
    ...tableSortByWidget.value,
    [widgetId]: { ...current, dir }
  }
}

const resetTableSort = (widgetId: string) => {
  tableSortByWidget.value = {
    ...tableSortByWidget.value,
    [widgetId]: { key: null, dir: null }
  }
}

const getMinDimensions = (chartType: string, _size?: string) => {
  if (chartType === 'metric_card') return { minW: MIN_W_METRIC, minH: MIN_H_METRIC }
  if (chartType === 'table') return { minW: MIN_W_TABLE, minH: MIN_H_TABLE }
  return { minW: MIN_W_CHART, minH: MIN_H_CHART }
}

const singleRecordScrollRefs = new Map<string, HTMLElement>()
const registerSingleRecordSlot = (widgetId: string, target: Element | ComponentPublicInstance | null) => {
  const el = target instanceof HTMLElement ? target : null
  if (el) singleRecordScrollRefs.set(widgetId, el)
  else singleRecordScrollRefs.delete(widgetId)
}

const getMaxHeight = (widget: Widget): number => {
  if (widget.chart_type === 'metric_card') return MAX_H_METRIC
  if (widget.chart_type === 'table') {
    if (isSingleRecordWidget(widget) && getSingleRecordMode(widget.id) === 'card') {
      return MAX_H_SINGLE_RECORD
    }
    const rowCount = getWidgetRawRowCount(widget.id)
    if (rowCount > 0) {
      return Math.max(MIN_H_TABLE, Math.min(MAX_H_TABLE, computeTableGridHeight(rowCount, false)))
    }
    return MAX_H_TABLE
  }
  return MAX_H_CHART
}

const clampGridDimensions = (dims: GridDimensions, chartType: string, size?: string, maxH?: number): GridDimensions => {
  const mins = getMinDimensions(chartType, size)
  const effectiveMaxH = maxH ?? (chartType === 'metric_card' ? MAX_H_METRIC : chartType === 'table' ? MAX_H_TABLE : MAX_H_CHART)
  return {
    w: Math.max(mins.minW, Math.min(12, dims.w)),
    h: Math.max(mins.minH, Math.min(effectiveMaxH, dims.h))
  }
}

const getNamedGridDimensions = (
  size: string,
  chartType: string,
  rowCount?: number,
  isSingleRecord = false,
): GridDimensions => {
  const isMetric = chartType === 'metric_card'
  const isTable = chartType === 'table'
  const tableH = isTable && rowCount !== undefined ? computeTableGridHeight(rowCount, isSingleRecord) : null

  if (size === 'small') {
    return { w: isMetric ? 4 : 5, h: isMetric ? 7 : tableH ?? 12 }
  }

  if (size === 'medium') {
    return { w: isMetric ? 5 : 6, h: isMetric ? 7 : tableH ?? 12 }
  }

  if (size === 'large') {
    return { w: isMetric ? 6 : 8, h: isMetric ? 8 : tableH ?? 14 }
  }

  if (size === 'full') {
    return { w: 12, h: isMetric ? 8 : tableH ?? 16 }
  }

  return { w: isMetric ? 5 : 6, h: isMetric ? 7 : tableH ?? 12 }
}

const parseCustomGridDimensions = (size: string, chartType: string, maxH?: number): GridDimensions | null => {
  if (!size?.includes?.(':')) return null

  const [rawW, rawH] = size.split(':').map((value: string) => Number.parseInt(value, 10))
  if (!Number.isFinite(rawW) || !Number.isFinite(rawH)) return null

  if (rawW <= 12 && rawH <= 40) {
    return clampGridDimensions({ w: rawW, h: rawH }, chartType, size, maxH)
  }

  return clampGridDimensions(
    {
      w: Math.round(rawW / 100),
      h: Math.round((rawH + 10) / 40)
    },
    chartType,
    size,
    maxH
  )
}

const getGridDimensionsFromSize = (
  size: string,
  chartType: string,
  rowCount?: number,
  isSingleRecord = false,
) => {
  const maxH = isSingleRecord ? MAX_H_SINGLE_RECORD : undefined
  return clampGridDimensions(
    parseCustomGridDimensions(size, chartType, maxH) || getNamedGridDimensions(size, chartType, rowCount, isSingleRecord),
    chartType,
    size,
    maxH
  )
}

const getWidgetGridDimensions = (widget: Widget): GridDimensions => {
  const maxH = getMaxHeight(widget)
  const singleRecord = isSingleRecordWidget(widget)
  if ((widget.grid_w ?? 0) > 0 && (widget.grid_h ?? 0) > 0) {
    return clampGridDimensions({ w: widget.grid_w ?? 0, h: widget.grid_h ?? 0 }, widget.chart_type, widget.size, maxH)
  }

  return getGridDimensionsFromSize(widget.size || 'medium', widget.chart_type, getWidgetRawRowCount(widget.id), singleRecord)
}

const buildLayoutItem = (
  widget: Widget,
  overrides: Partial<{ x: number; y: number; w: number; h: number }> = {}
) => {
  const mins = getMinDimensions(widget.chart_type, widget.size)
  const maxH = getMaxHeight(widget)
  const widgetDims = getWidgetGridDimensions(widget)
  const dims = clampGridDimensions(
    {
      w: overrides.w ?? widgetDims.w,
      h: overrides.h ?? widgetDims.h
    },
    widget.chart_type,
    widget.size,
    maxH
  )

  return {
    x: overrides.x ?? (widget.grid_x !== undefined ? widget.grid_x : 0),
    y: overrides.y ?? (widget.grid_y !== undefined ? widget.grid_y : 0),
    w: dims.w,
    h: dims.h,
    i: widget.id,
    minW: mins.minW,
    minH: mins.minH,
    maxH,
    widget
  }
}

const buildAutoLayout = (items: Widget[]) => {
  let currentX = 0
  let currentY = 0
  let currentRowHeight = 0

  return items.map((widget: Widget) => {
    const dims = getWidgetGridDimensions(widget)

    if (currentX + dims.w > 12) {
      currentX = 0
      currentY += currentRowHeight
      currentRowHeight = 0
    }

    const item = buildLayoutItem(widget, {
      x: currentX,
      y: currentY,
      w: dims.w,
      h: dims.h
    })

    currentX += item.w
    currentRowHeight = Math.max(currentRowHeight, item.h)
    return item
  })
}

const layoutItemsOverlap = (
  first: { x: number; y: number; w: number; h: number },
  second: { x: number; y: number; w: number; h: number }
) => {
  return (
    first.x < second.x + second.w &&
    first.x + first.w > second.x &&
    first.y < second.y + second.h &&
    first.y + first.h > second.y
  )
}

const normalizeResolvedLayout = (items: Widget[]) => {
  const placedItems: any[] = []

  const widgetsByPosition = [...items].sort((a: Widget, b: Widget) => {
    const yDiff = (a.grid_y ?? 0) - (b.grid_y ?? 0)
    if (yDiff !== 0) return yDiff
    const xDiff = (a.grid_x ?? 0) - (b.grid_x ?? 0)
    if (xDiff !== 0) return xDiff
    return 0
  })

  for (const widget of widgetsByPosition) {
    const widgetDims = getWidgetGridDimensions(widget)
    const nextItem = buildLayoutItem(widget, {
      x: Math.max(0, Math.min(12 - widgetDims.w, widget.grid_x ?? 0)),
      y: Math.max(0, widget.grid_y ?? 0),
      w: widgetDims.w,
      h: widgetDims.h
    })

    let hasCollision = true
    while (hasCollision) {
      const conflictingItem = placedItems.find((placedItem: any) => layoutItemsOverlap(nextItem, placedItem))
      if (!conflictingItem) {
        hasCollision = false
      } else {
        nextItem.y = conflictingItem.y + conflictingItem.h
      }
    }

    placedItems.push(nextItem)
  }

  return placedItems
}

// --- Widget Order Persistence ---

const sortWidgetsBySavedOrder = (fetchedWidgets: Widget[]) => {
  const savedOrderRaw = localStorage.getItem('dashboard_widget_order')
  if (!savedOrderRaw) return fetchedWidgets

  try {
    const orderIds = JSON.parse(savedOrderRaw) as string[]
    return [...fetchedWidgets].sort((a: Widget, b: Widget) => {
      const indexA = orderIds.indexOf(a.id)
      const indexB = orderIds.indexOf(b.id)

      if (indexA === -1 && indexB === -1) return 0
      if (indexA === -1) return 1
      if (indexB === -1) return -1
      return indexA - indexB
    })
  } catch {
    return fetchedWidgets
  }
}

const loadDash = async () => {
  await fetchWidgets()
  const hasGridPositions = widgets.value.some((w: Widget) => w.grid_x || w.grid_y)
  if (!hasGridPositions) {
    widgets.value = sortWidgetsBySavedOrder(widgets.value)
  }
}

// --- Layout State (arraste e redimensionamento sempre ativos com salvamento automático) ---

interface DashboardLayoutItem extends GridLayoutBox {
  minW: number
  minH: number
  maxH: number
  widget: Widget
}

const layout = ref<DashboardLayoutItem[]>([])
const selectedLayoutPreset = ref<string | null>(null)
const presetsMenuOpen = ref(false)
const presetsMenuRef = ref<HTMLElement | null>(null)

const layoutPresetOptions = computed(() => [
  {
    value: 'metrics_left',
    label: 'Indicadores à esquerda',
    icon: PanelLeft,
    disabled: !hasIndicatorWidgets.value,
    title: hasIndicatorWidgets.value
      ? 'Posiciona indicadores à esquerda e gráficos à direita'
      : 'Indisponível: este painel não possui indicadores numéricos',
  },
  {
    value: 'metrics_right',
    label: 'Indicadores à direita',
    icon: PanelRight,
    disabled: !hasIndicatorWidgets.value,
    title: hasIndicatorWidgets.value
      ? 'Posiciona gráficos à esquerda e indicadores à direita'
      : 'Indisponível: este painel não possui indicadores numéricos',
  },
  {
    value: 'metrics_top',
    label: 'Indicadores no topo',
    icon: PanelTop,
    disabled: !hasIndicatorWidgets.value,
    title: hasIndicatorWidgets.value
      ? 'Move os indicadores numéricos para o topo do painel'
      : 'Indisponível: este painel não possui indicadores numéricos',
  },
  {
    value: 'charts_top',
    label: 'Gráficos no topo',
    icon: BarChart2,
    disabled: !hasChartWidgets.value,
    title: hasChartWidgets.value
      ? 'Coloca os gráficos em destaque no topo do painel'
      : 'Indisponível: este painel não possui gráficos',
  },
  {
    value: 'tables_top',
    label: 'Tabelas no topo',
    icon: Table,
    disabled: !hasTableWidgets.value,
    title: hasTableWidgets.value
      ? 'Coloca as tabelas de dados no topo do painel'
      : 'Indisponível: este painel não possui tabelas',
  },
])

const selectedPresetLabel = computed(
  () => layoutPresetOptions.value.find((o) => o.value === selectedLayoutPreset.value)?.label ?? 'Padrões de layout',
)

const handleSelectLayoutPreset = (preset: string, disabled: boolean) => {
  if (disabled) return
  presetsMenuOpen.value = false
  selectedLayoutPreset.value = preset
  void applyLayoutPreset(preset)
}

const onPresetsOutsideClick = (event: MouseEvent) => {
  if (!presetsMenuOpen.value) return
  const target = event.target as Node | null
  if (presetsMenuRef.value && target && !presetsMenuRef.value.contains(target)) {
    presetsMenuOpen.value = false
  }
}

const onPresetsKeydown = (event: KeyboardEvent) => {
  if (event.key !== 'Escape') return
  if (sqlModal.value.isOpen) {
    event.preventDefault()
    event.stopImmediatePropagation()
    closeSqlModal()
    return
  }
  if (presetsMenuOpen.value) {
    presetsMenuOpen.value = false
  }
}

onMounted(() => {
  document.addEventListener('mousedown', onPresetsOutsideClick)
  window.addEventListener('keydown', onPresetsKeydown, true)
})

onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onPresetsOutsideClick)
  window.removeEventListener('keydown', onPresetsKeydown, true)
})
const resizeStartWidths = new Map<string, number>()
let autoSaveTimer: ReturnType<typeof setTimeout> | null = null
let isInternalLayoutSync = false
let isUpdatingFromGrid = false

const syncLayoutFromWidgets = (items: Widget[]) => {
  isInternalLayoutSync = true
  const needsAutoLayout = items.length > 1 && items.every((w: Widget) => !w.grid_x && !w.grid_y)
  layout.value = needsAutoLayout ? buildAutoLayout(items) : normalizeResolvedLayout(items)
  void nextTick(() => {
    isInternalLayoutSync = false
  })
}

watch(widgets, (newWidgets: Widget[]) => {
  if (isUpdatingFromGrid) return
  syncLayoutFromWidgets(newWidgets)
}, { immediate: true, deep: true })

const persistCurrentLayout = async (silent = true) => {
  if (widgets.value.length === 0) return
  const updates = widgets.value.map((w: Widget) => {
    const namedDims = w.size && !w.size.includes(':')
      ? getGridDimensionsFromSize(w.size, w.chart_type, getWidgetRawRowCount(w.id), isSingleRecordWidget(w))
      : null
    const sizeStr = namedDims && w.grid_w === namedDims.w && w.grid_h === namedDims.h
      ? w.size
      : `${w.grid_w}:${w.grid_h}`
    return {
      id: w.id,
      updates: {
        grid_x: w.grid_x,
        grid_y: w.grid_y,
        grid_w: w.grid_w,
        grid_h: w.grid_h,
        size: sizeStr
      }
    }
  })

  const orderIds = widgets.value.map((w: Widget) => w.id)
  localStorage.setItem('dashboard_widget_order', JSON.stringify(orderIds))

  try {
    await updateWidgetsBulk(updates)
  } catch {
    if (!silent) showToast('Falha ao salvar o layout no servidor.', 'error')
  }
}

const scheduleAutoSaveLayout = () => {
  selectedLayoutPreset.value = null
  if (autoSaveTimer !== null) clearTimeout(autoSaveTimer)
  autoSaveTimer = setTimeout(() => {
    autoSaveTimer = null
    void persistCurrentLayout(true)
  }, 450)
}

const onLayoutUpdated = (newLayout: GridLayoutBox[]) => {
  isUpdatingFromGrid = true
  newLayout.forEach((item: GridLayoutBox) => {
    const w = widgets.value.find((widget: Widget) => widget.id === item.i)
    if (w) {
      w.grid_x = item.x
      w.grid_y = item.y
      w.grid_w = item.w
      w.grid_h = item.h
    }
  })
  void nextTick(() => {
    isUpdatingFromGrid = false
  })
}

const onItemMoved = () => {
  if (!isInternalLayoutSync) scheduleAutoSaveLayout()
}

const resizeLimitFeedback = ref<{ widgetId: string; message: string } | null>(null)
let resizeLimitReleaseCleanup: (() => void) | null = null

const clearResizeLimitFeedback = () => {
  resizeLimitFeedback.value = null
  resizeLimitReleaseCleanup?.()
  resizeLimitReleaseCleanup = null
}

const buildResizeLimitMessage = (hitMinW: boolean, hitMinH: boolean, hitMaxH: boolean): string | null => {
  if (hitMinW && hitMinH) return 'Tamanho mínimo atingido para manter a leitura'
  if (hitMinW) return 'Largura mínima atingida para manter a leitura'
  if (hitMinH) return 'Altura mínima atingida para manter a leitura'
  if (hitMaxH) return 'Altura máxima atingida para este conteúdo'
  return null
}

const setResizeLimitFeedback = (widgetId: string, message: string | null, clearOnPointerRelease = false) => {
  if (!message) {
    if (!widgetId || resizeLimitFeedback.value?.widgetId === widgetId) {
      clearResizeLimitFeedback()
    }
    return
  }
  resizeLimitFeedback.value = { widgetId, message }
  if (clearOnPointerRelease && !resizeLimitReleaseCleanup && typeof window !== 'undefined') {
    const onRelease = () => {
      clearResizeLimitFeedback()
    }
    window.addEventListener('pointerup', onRelease, { once: true, capture: true })
    window.addEventListener('mouseup', onRelease, { once: true, capture: true })
    window.addEventListener('blur', onRelease, { once: true })
    resizeLimitReleaseCleanup = () => {
      window.removeEventListener('pointerup', onRelease, true)
      window.removeEventListener('mouseup', onRelease, true)
      window.removeEventListener('blur', onRelease)
    }
  }
}

const onItemResizeStart = (i: string | number, newH?: number, newW?: number) => {
  const id = String(i)
  const item = layout.value.find((entry: any) => String(entry.i) === id)
  if (!item) return
  if (!resizeStartWidths.has(id)) {
    resizeStartWidths.set(id, item.w)
  }
  if (typeof newW === 'number' && typeof newH === 'number') {
    const maxH = item.maxH ?? getMaxHeight(item.widget)
    const msg = buildResizeLimitMessage(newW <= item.minW, newH <= item.minH, newH >= maxH)
    if (msg) {
      setResizeLimitFeedback(id, msg, true)
    } else if (resizeLimitFeedback.value?.widgetId === id) {
      clearResizeLimitFeedback()
    }
  }
}

const onItemResized = (i: string | number, _newH: number, newW: number) => {
  const id = String(i)
  const prevW = resizeStartWidths.get(id)
  resizeStartWidths.delete(id)
  clearResizeLimitFeedback()

  if (prevW !== undefined && prevW !== newW) {
    const adjusted = adjustRowNeighborWidth(layout.value, id, prevW, newW)
    if (adjusted) {
      onLayoutUpdated(layout.value)
    }
  }
  if (!isInternalLayoutSync) scheduleAutoSaveLayout()
}

// Redimensionamento pela borda esquerda e cantos nw/ne/sw (direita, baixo e canto SE são nativos do grid-layout-plus; centro da borda superior fica livre para arraste).
const gridContainerRef = ref<HTMLElement | null>(null)
let activeEdgeResizeCleanup: (() => void) | null = null

const startEdgeResize = (event: PointerEvent, item: DashboardLayoutItem, edge: 'left' | 'nw' | 'ne' | 'sw') => {
  if (event.button !== 0) return
  activeEdgeResizeCleanup?.()

  const widgetId = String(item.i)
  const containerWidth = gridContainerRef.value?.clientWidth || window.innerWidth
  const colStep = Math.max(24, (containerWidth - 10) / 12)
  const rowStep = gridRowHeight.value + 10

  const startClientX = event.clientX
  const startClientY = event.clientY
  const startX = item.x
  const startY = item.y
  const startW = item.w
  const startH = item.h
  const rightEdge = startX + startW
  const bottomEdge = startY + startH
  const minW = item.minW ?? 3
  const minH = item.minH ?? 5
  const maxH = item.maxH ?? getMaxHeight(item.widget)

  const affectsLeft = edge === 'left' || edge === 'nw' || edge === 'sw'
  const affectsRight = edge === 'ne'
  const affectsTop = edge === 'nw' || edge === 'ne'
  const affectsBottom = edge === 'sw'

  const leftNeighborRef = affectsLeft
    ? layout.value.find((other: any) =>
        String(other.i) !== widgetId &&
        other.y === startY &&
        other.x + other.w === startX
      )
    : null
  const leftNeighborId = leftNeighborRef ? String(leftNeighborRef.i) : null
  const leftNeighborStartW = leftNeighborRef ? leftNeighborRef.w : 0
  const leftNeighborMinW = leftNeighborRef ? (leftNeighborRef.minW ?? 3) : 3

  const rightNeighborRef = affectsRight
    ? layout.value.find((other: any) =>
        String(other.i) !== widgetId &&
        other.y === startY &&
        other.x === rightEdge
      )
    : null
  const rightNeighborId = rightNeighborRef ? String(rightNeighborRef.i) : null
  const rightNeighborStartX = rightNeighborRef ? rightNeighborRef.x : 0
  const rightNeighborStartW = rightNeighborRef ? rightNeighborRef.w : 0
  const rightNeighborMinW = rightNeighborRef ? (rightNeighborRef.minW ?? 3) : 3

  const cursorByEdge: Record<typeof edge, string> = {
    left: 'ew-resize',
    nw: 'nw-resize',
    ne: 'ne-resize',
    sw: 'sw-resize',
  }

  let changed = false
  document.body.style.userSelect = 'none'
  document.body.style.cursor = cursorByEdge[edge]

  const onPointerMove = (moveEvent: PointerEvent) => {
    const currentItem = layout.value.find((entry: any) => String(entry.i) === widgetId)
    if (!currentItem) return
    const leftNeighbor = leftNeighborId
      ? layout.value.find((entry: any) => String(entry.i) === leftNeighborId)
      : null
    const rightNeighbor = rightNeighborId
      ? layout.value.find((entry: any) => String(entry.i) === rightNeighborId)
      : null

    let dirty = false
    let hitMinW = false
    let hitMinH = false
    let hitMaxH = false

    if (affectsLeft) {
      const deltaCols = Math.round((moveEvent.clientX - startClientX) / colStep)
      const minAllowedX = leftNeighbor ? leftNeighbor.x + leftNeighborMinW : 0
      const maxAllowedX = rightEdge - minW
      const rawX = startX + deltaCols
      if (rawX > maxAllowedX) hitMinW = true
      const nextX = Math.max(minAllowedX, Math.min(maxAllowedX, rawX))
      const nextW = rightEdge - nextX

      if (nextX !== currentItem.x || nextW !== currentItem.w) {
        currentItem.x = nextX
        currentItem.w = nextW
        if (leftNeighbor) {
          leftNeighbor.w = leftNeighborStartW + (nextX - startX)
        }
        dirty = true
      }
    }

    if (affectsRight) {
      const deltaCols = Math.round((moveEvent.clientX - startClientX) / colStep)
      const maxAllowedW = rightNeighbor
        ? (rightNeighborStartX + rightNeighborStartW - rightNeighborMinW) - startX
        : 12 - startX
      const rawW = startW + deltaCols
      if (rawW < minW) hitMinW = true
      const nextW = Math.max(minW, Math.min(maxAllowedW, rawW))

      if (nextW !== currentItem.w) {
        const diff = nextW - startW
        currentItem.w = nextW
        if (rightNeighbor) {
          rightNeighbor.x = rightNeighborStartX + diff
          rightNeighbor.w = rightNeighborStartW - diff
        }
        dirty = true
      }
    }

    if (affectsTop) {
      const deltaRows = Math.round((moveEvent.clientY - startClientY) / rowStep)
      const rawH = startY > 0
        ? bottomEdge - Math.max(0, startY + deltaRows)
        : startH - deltaRows
      if (rawH < minH) hitMinH = true
      if (rawH > maxH) hitMaxH = true
      const nextH = Math.max(minH, Math.min(maxH, rawH))
      const nextY = startY > 0 ? Math.max(0, bottomEdge - nextH) : 0

      if (nextY !== currentItem.y || nextH !== currentItem.h) {
        currentItem.y = nextY
        currentItem.h = nextH
        dirty = true
      }
    }

    if (affectsBottom) {
      const deltaRows = Math.round((moveEvent.clientY - startClientY) / rowStep)
      const rawH = startH + deltaRows
      if (rawH < minH) hitMinH = true
      if (rawH > maxH) hitMaxH = true
      const nextH = Math.max(minH, Math.min(maxH, rawH))
      if (nextH !== currentItem.h) {
        currentItem.h = nextH
        dirty = true
      }
    }

    const limitMsg = buildResizeLimitMessage(hitMinW, hitMinH, hitMaxH)
    if (limitMsg) setResizeLimitFeedback(widgetId, limitMsg)
    else if (resizeLimitFeedback.value?.widgetId === widgetId) clearResizeLimitFeedback()

    if (dirty) {
      changed = true
    }
  }

  const cleanup = () => {
    window.removeEventListener('pointermove', onPointerMove)
    window.removeEventListener('pointerup', onPointerUp)
    window.removeEventListener('pointercancel', onPointerUp)
    document.body.style.userSelect = ''
    document.body.style.cursor = ''
    clearResizeLimitFeedback()
    activeEdgeResizeCleanup = null
  }

  const onPointerUp = () => {
    cleanup()
    if (changed) {
      layout.value = [...layout.value]
      onLayoutUpdated(layout.value)
      if (!isInternalLayoutSync) scheduleAutoSaveLayout()
    }
  }

  activeEdgeResizeCleanup = cleanup
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)
  window.addEventListener('pointercancel', onPointerUp)
}

onBeforeUnmount(() => {
  activeEdgeResizeCleanup?.()
  clearResizeLimitFeedback()
})

onMounted(loadDash)

onBeforeUnmount(() => {
  if (autoSaveTimer !== null) {
    clearTimeout(autoSaveTimer)
    autoSaveTimer = null
  }
})

const { dadosReloadSeq } = useAtualizacoes()
watch(dadosReloadSeq, (seq) => {
  if (seq <= 0) return
  void loadDash()
})

// --- Delete Modal ---

const deleteModal = ref<{ isOpen: boolean; widgetId: string | null }>({ isOpen: false, widgetId: null })

// --- Inline Title Editing ---

const editingTitleId = ref<string | null>(null)
const editingTitleDraft = ref('')
const titleInputRef = ref<HTMLInputElement | HTMLInputElement[] | null>(null)

const startEditingTitle = (widget: Widget) => {
  editingTitleId.value = widget.id
  editingTitleDraft.value = widget.title
  void nextTick(() => {
    const el = Array.isArray(titleInputRef.value) ? titleInputRef.value[0] : titleInputRef.value
    el?.focus()
    el?.select()
  })
}

const cancelEditingTitle = () => {
  editingTitleId.value = null
  editingTitleDraft.value = ''
}

const saveEditingTitle = async (widget: Widget) => {
  if (editingTitleId.value !== widget.id) return
  const nextTitle = editingTitleDraft.value.trim().slice(0, 120)
  cancelEditingTitle()
  if (!nextTitle || nextTitle === widget.title) return

  const previousTitle = widget.title
  widget.title = nextTitle
  try {
    await updateWidget(widget.id, { title: nextTitle })
    showToast('Título do card atualizado.', 'success')
  } catch {
    widget.title = previousTitle
    showToast('Falha ao renomear o card.', 'error')
  }
}

// --- Auto Layout & Layout Presets ---

const applyAutoLayout = async () => {
  if (widgets.value.length === 0) return
  selectedLayoutPreset.value = null

  const metrics = widgets.value.filter((w: Widget) => w.chart_type === 'metric_card')
  const charts = widgets.value.filter((w: Widget) => ['bar', 'line', 'horizontal_bar', 'area', 'pie'].includes(w.chart_type))
  const tables = widgets.value.filter((w: Widget) => w.chart_type === 'table')
  const others = widgets.value.filter((w: Widget) => !['metric_card', 'bar', 'line', 'horizontal_bar', 'area', 'pie', 'table'].includes(w.chart_type))

  const nextWidgets: Widget[] = []
  let currentY = 0

  // 1. Indicadores no topo distribuídos de forma uniforme em até 3 por linha (12 cols).
  if (metrics.length > 0) {
    const perRow = Math.min(3, metrics.length)
    const widthEach = Math.floor(12 / perRow)
    metrics.forEach((metric, index) => {
      const col = index % perRow
      const row = Math.floor(index / perRow)
      const isLastInRow = col === perRow - 1 || index === metrics.length - 1
      const x = col * widthEach
      const w = isLastInRow ? Math.max(MIN_W_METRIC, 12 - x) : widthEach
      const h = 7
      nextWidgets.push({ ...metric, grid_x: x, grid_y: currentY + row * h, grid_w: w, grid_h: h, size: `${w}:${h}` })
    })
    currentY += Math.ceil(metrics.length / perRow) * 7
  }

  // 2. Gráficos em pares equilibrados (6+6); se sobrar um gráfico ímpar no final, expande para 12 cols.
  charts.forEach((chart, index) => {
    const isLonelyLast = charts.length % 2 === 1 && index === charts.length - 1
    const col = index % 2
    const row = Math.floor(index / 2)
    const w = isLonelyLast ? 12 : 6
    const x = isLonelyLast ? 0 : col * 6
    const h = 12
    nextWidgets.push({ ...chart, grid_x: x, grid_y: currentY + row * h, grid_w: w, grid_h: h, size: isLonelyLast ? 'full' : 'medium' })
  })
  if (charts.length > 0) {
    currentY += Math.ceil(charts.length / 2) * 12
  }

  // 3. Tabelas e fichas em largura total (12 cols) com altura compacta conforme a quantidade de linhas.
  for (const table of [...tables, ...others]) {
    const h = computeTableGridHeight(getWidgetRawRowCount(table.id), isSingleRecordWidget(table))
    nextWidgets.push({ ...table, grid_x: 0, grid_y: currentY, grid_w: 12, grid_h: h, size: 'full' })
    currentY += h
  }

  widgets.value = nextWidgets
  syncLayoutFromWidgets(nextWidgets)
  await persistCurrentLayout(false)
  showToast('Auto layout aplicado e salvo!', 'success')
}

const applyLayoutPreset = async (preset: string) => {
  if (widgets.value.length === 0) return

  const descriptions: Record<string, string> = {
    metrics_left: 'Indicadores à esquerda e gráficos à direita.',
    metrics_right: 'Gráficos à esquerda e indicadores à direita.',
    metrics_top: 'Indicadores movidos para o topo do painel.',
    charts_top: 'Gráficos colocados em destaque no topo.',
    tables_top: 'Tabelas de dados movidas para o topo.'
  }

  const metrics = widgets.value.filter((w: Widget) => w.chart_type === 'metric_card')
  const charts = widgets.value.filter((w: Widget) => ['bar', 'line', 'horizontal_bar', 'area', 'pie'].includes(w.chart_type))
  const tables = widgets.value.filter((w: Widget) => w.chart_type === 'table')
  const others = widgets.value.filter((w: Widget) => !['metric_card', 'bar', 'line', 'horizontal_bar', 'area', 'pie', 'table'].includes(w.chart_type))

  if ((preset === 'metrics_left' || preset === 'metrics_right') && metrics.length === 0) {
    showToast('Este painel não possui indicadores numéricos para organizar na lateral.', 'error')
    return
  }

  let orderedList: Widget[] = []
  if (preset === 'metrics_top' || preset === 'metrics_left') {
    orderedList = [...metrics, ...charts, ...tables, ...others]
  } else if (preset === 'charts_top' || preset === 'metrics_right') {
    orderedList = [...charts, ...tables, ...metrics, ...others]
  } else if (preset === 'tables_top') {
    orderedList = [...tables, ...charts, ...metrics, ...others]
  }

  const getPresetDimensions = (widget: Widget): GridDimensions => {
    return getGridDimensionsFromSize('medium', widget.chart_type, getWidgetRawRowCount(widget.id), isSingleRecordWidget(widget))
  }

  let newOrder: Widget[] = []

  if (preset === 'metrics_left' || preset === 'metrics_right') {
    const metricColumnWidth = 4
    const contentColumnWidth = 12 - metricColumnWidth
    const metricColumnX = preset === 'metrics_left' ? 0 : contentColumnWidth
    const contentColumnX = preset === 'metrics_left' ? metricColumnWidth : 0
    let metricY = 0
    let contentY = 0

    newOrder = orderedList.map((widget: Widget) => {
      const isMetric = widget.chart_type === 'metric_card'
      const defaultDims = getPresetDimensions(widget)
      const grid_w = isMetric ? metricColumnWidth : contentColumnWidth
      const grid_h = isMetric ? defaultDims.h : (widget.chart_type === 'table' ? defaultDims.h : Math.max(defaultDims.h, 12))
      const grid_x = isMetric ? metricColumnX : contentColumnX
      const grid_y = isMetric ? metricY : contentY

      if (isMetric) {
        metricY += grid_h
      } else {
        contentY += grid_h
      }

      return {
        ...widget,
        grid_x,
        grid_y,
        grid_w,
        grid_h,
        size: `${grid_w}:${grid_h}`
      }
    })
  } else {
    const orderedWidgets = orderedList.map((widget: Widget) => {
      const dims = getPresetDimensions(widget)
      return {
        ...widget,
        grid_w: dims.w,
        grid_h: dims.h,
        size: `${dims.w}:${dims.h}`
      }
    })

    const presetLayout = buildAutoLayout(orderedWidgets)
    newOrder = presetLayout.map((item: any) => ({
      ...item.widget,
      grid_x: item.x,
      grid_y: item.y,
      grid_w: item.w,
      grid_h: item.h,
      size: `${item.w}:${item.h}`
    }))
  }

  widgets.value = newOrder
  syncLayoutFromWidgets(newOrder)
  await persistCurrentLayout(false)

  showToast(descriptions[preset] || 'Layout reorganizado e salvo.', 'success')
}

// --- Toast ---

const toast = ref<{ type: 'success' | 'error'; message: string } | null>(null)
const isSyncingAll = ref(false)
const syncingWidgetIds = ref<string[]>([])

const showToast = (message: string, type: 'success' | 'error') => {
  toast.value = { message, type }
  window.setTimeout(() => {
    if (toast.value?.message === message) toast.value = null
  }, 4000)
}

watch(widgetData, () => {
  let changed = false
  layout.value.forEach((entry: any) => {
    const nextMaxH = getMaxHeight(entry.widget)
    if (entry.maxH !== nextMaxH) {
      entry.maxH = nextMaxH
      changed = true
    }
    if (entry.widget.chart_type === 'table' && !isSingleRecordWidget(entry.widget) && entry.h > nextMaxH) {
      entry.h = nextMaxH
      entry.widget.grid_h = nextMaxH
      changed = true
    }
  })
  if (changed) {
    layout.value = [...layout.value]
  }
}, { deep: true })

// --- Sync / Refresh ---

const handleSyncAll = async () => {
  if (isSyncingAll.value || widgets.value.length === 0) return
  isSyncingAll.value = true
  try {
    syncingWidgetIds.value = widgets.value.map((widget: Widget) => widget.id)
    await loadDash()
    showToast('Dados atualizados com a base atual.', 'success')
  } catch {
    showToast('Falha ao atualizar os dados do painel.', 'error')
  } finally {
    window.setTimeout(() => {
      isSyncingAll.value = false
      syncingWidgetIds.value = []
    }, 350)
  }
}

const handleForceRefresh = async (widgetId: string) => {
  try {
    if (!syncingWidgetIds.value.includes(widgetId)) {
      syncingWidgetIds.value = [...syncingWidgetIds.value, widgetId]
    }
    widgetData.value[widgetId] = null
    await refreshWidgetData(widgetId)
    showToast('Dados do card atualizados com sucesso.', 'success')
  } catch {
    showToast('Erro ao atualizar os dados do card.', 'error')
  } finally {
    syncingWidgetIds.value = syncingWidgetIds.value.filter((id: string) => id !== widgetId)
  }
}

// --- Widget Update / Delete ---

const previousWidgetSizes = ref<Record<string, Widget['size']>>({})

const isWidgetFullWidth = (item: { w: number; widget: Widget }) => {
  return item.w >= 12 || item.widget.size === 'full'
}

const toggleExpandWidget = async (item: { w: number; h: number; widget: Widget }) => {
  const widgetId = item.widget.id
  if (isWidgetFullWidth(item)) {
    const restored = previousWidgetSizes.value[widgetId] || 'medium'
    await handleUpdateWidget(widgetId, { size: restored })
    return
  }
  previousWidgetSizes.value[widgetId] =
    item.widget.size && item.widget.size !== 'full'
      ? item.widget.size
      : `${item.w}:${item.h}`

  const widget = item.widget
  let targetH: number
  if (widget.chart_type === 'metric_card') {
    targetH = Math.min(MAX_H_METRIC, Math.max(MIN_H_METRIC, item.h))
  } else if (widget.chart_type === 'table') {
    if (isSingleRecordWidget(widget) && getSingleRecordMode(widgetId) === 'card') {
      // Expande a largura primeiro e mede a altura real da ficha para exibir tudo sem scroll.
      await handleUpdateWidget(widgetId, { size: `12:${Math.max(10, item.h)}` })
      await nextTick()
      const slotEl = singleRecordScrollRefs.get(widgetId)
      if (slotEl) {
        const contentPx = slotEl.scrollHeight + 150
        const rowStep = gridRowHeight.value + 10
        const fittedH = Math.max(8, Math.min(MAX_H_SINGLE_RECORD, Math.ceil((contentPx + 10) / rowStep)))
        if (fittedH !== widget.grid_h) {
          await handleUpdateWidget(widgetId, { size: `12:${fittedH}` })
        }
      }
      return
    }
    targetH = Math.max(MIN_H_TABLE, Math.min(MAX_H_TABLE, computeTableGridHeight(getWidgetRawRowCount(widgetId), false)))
  } else {
    targetH = widget.chart_type === 'horizontal_bar' && getWidgetRawRowCount(widgetId) >= 8 ? 16 : 14
  }

  await handleUpdateWidget(widgetId, { size: `12:${targetH}` })
}

const handleUpdateType = async (widgetId: string, newType: Widget['chart_type']) => {
  const widget = widgets.value.find((w: Widget) => w.id === widgetId)
  let updates: Partial<Widget> = { chart_type: newType }

  if (widget && newType === 'pie' && !canUsePieChart(widget)) {
    showToast('Gráfico de pizza só pode ser usado com uma única série de valores positivos.', 'error')
    return
  }

  if (widget) {
    widget.chart_type = newType
    const dims = getWidgetGridDimensions(widget)
    widget.grid_w = dims.w
    widget.grid_h = dims.h
    updates = {
      ...updates,
      grid_w: dims.w,
      grid_h: dims.h,
      size: widget.size || `${dims.w}:${dims.h}`
    }
  }
  try {
    await updateWidget(widgetId, updates)
    layout.value = normalizeResolvedLayout(widgets.value)
    showToast('Visualização atualizada.', 'success')
  } catch {
    showToast('Falha ao atualizar a visualização.', 'error')
  }
}

const handleUpdateWidget = async (widgetId: string, updates: Partial<Widget>) => {
  const widget = widgets.value.find((w: Widget) => w.id === widgetId)
  if (updates.size && widget) {
    const dims = getGridDimensionsFromSize(
      updates.size,
      widget.chart_type,
      getWidgetRawRowCount(widget.id),
      isSingleRecordWidget(widget),
    )
    updates.grid_w = dims.w
    updates.grid_h = dims.h
    widget.size = updates.size
    widget.grid_w = dims.w
    widget.grid_h = dims.h

    // Re-resolve colisões imediatamente para expandir sem sobrepor cards vizinhos.
    const resolved = normalizeResolvedLayout(widgets.value)
    layout.value = resolved
    onLayoutUpdated(resolved)
  }
  if (updates.limit_rows !== undefined) {
    expandedWidgets.value[widgetId] = false
  }
  try {
    await updateWidget(widgetId, updates)
  } catch {
    showToast('Falha ao atualizar o card.', 'error')
  }
}

const requestDelete = (widgetId: string) => {
  deleteModal.value = { isOpen: true, widgetId }
}

const confirmDelete = async () => {
  const widgetId = deleteModal.value.widgetId
  if (!widgetId) return
  try {
    await deleteWidget(widgetId)
    removeExplorerChartConfig(widgetId)
    // Remove imediatamente da grade para evitar card órfão com spinner.
    layout.value = layout.value.filter((item: any) => item.i !== widgetId)
    showToast('Análise removida do painel.', 'success')
  } catch {
    showToast('Falha ao excluir.', 'error')
  } finally {
    deleteModal.value = { isOpen: false, widgetId: null }
  }
}

// --- Theme ---

const isDark = ref(false)
let themeObserver: MutationObserver | null = null

onMounted(() => {
  if (typeof document !== 'undefined') {
    isDark.value = document.documentElement.classList.contains('dark')
    themeObserver = new MutationObserver(() => {
      isDark.value = document.documentElement.classList.contains('dark')
    })
    themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
  }
})

onBeforeUnmount(() => {
  themeObserver?.disconnect()
})

// --- Chart Data Processing ---

const expandedWidgets = ref<Record<string, boolean>>({})

type DashboardChartPoint = {
  x: string
  values: Record<string, number>
  total: number
}

type DashboardChartSeries = {
  name: string
  data: number[]
}

type DashboardChartModel = {
  categories: string[]
  series: DashboardChartSeries[]
  dimensionLabel: string
}

const parseNumericValue = (value: unknown) => {
  const parsed = Number.parseFloat(String(value ?? ''))
  return Number.isFinite(parsed) ? parsed : null
}

const normalizeSeriesLabel = (value: string) => {
  return columnLabel(value)
}

// Mesma regra do chat (common/utils/chartKeys.ts): ano, mês e colunas de texto viram o eixo.
const getChartDimensionKey = (data: Array<Record<string, any>>) => {
  if (!Array.isArray(data) || data.length === 0) return null
  const keys = Object.keys(data[0] || {})
  return chartKeys(data).dimensionKeys[0] || keys[0] || null
}

const isTemporalDimension = (data: Array<Record<string, any>>) => {
  const key = getChartDimensionKey(data)
  if (!key) return false
  return /(^|_)(ano|mes|mês|data|periodo|período|trimestre|semestre)($|_)/i.test(key)
}

const getChartMetricKeys = (data: Array<Record<string, any>>) => {
  if (!Array.isArray(data) || data.length === 0) return []
  const dimensionKey = getChartDimensionKey(data)
  return chartKeys(data).metricKeys.filter((key: string) => key !== dimensionKey)
}

const getBaseChartPoints = (widget: Widget): DashboardChartPoint[] => {
  const data = widgetData.value[widget.id]
  if (!Array.isArray(data)) return []

  const dimensionKey = getChartDimensionKey(data)
  const metricKeys = getChartMetricKeys(data)

  return data.map((row: Record<string, any>, index: number) => {
    const values = Object.fromEntries(
      metricKeys.map((key: string) => [key, parseNumericValue(row[key]) ?? 0])
    )

    return {
      x: String((dimensionKey ? row[dimensionKey] : null) || `Item ${index}`),
      values,
      total: Object.values(values).reduce((sum: number, current: number) => sum + current, 0)
    }
  })
}

const hasOthersOption = (widget: Widget) => {
  if (widget.chart_type !== 'pie') return false
  const raw = widgetData.value[widget.id] || []
  const points = getBaseChartPoints(widget)
  return shouldGroupPieOthers(points, isTemporalDimension(raw))
}

const getChartModel = (widget: Widget): DashboardChartModel => {
  const metricKeys = getChartMetricKeys(widgetData.value[widget.id] || [])
  let points = getBaseChartPoints(widget)

  if (widget.sort_order === 'asc') points = points.sort((a: DashboardChartPoint, b: DashboardChartPoint) => a.total - b.total)
  if (widget.sort_order === 'desc') points = points.sort((a: DashboardChartPoint, b: DashboardChartPoint) => b.total - a.total)

  if (hasOthersOption(widget) && !expandedWidgets.value[widget.id]) {
    const maxTotal = Math.max(...points.map((point: DashboardChartPoint) => point.total))
    const threshold = maxTotal * 0.05
    const largeItems = points.filter((point: DashboardChartPoint) => point.total >= threshold)
    const smallItems = points.filter((point: DashboardChartPoint) => point.total < threshold)

    if (smallItems.length >= 2 && largeItems.length > 0) {
      const groupedValues = Object.fromEntries(metricKeys.map((key: string) => [key, 0]))

      for (const item of smallItems) {
        for (const key of metricKeys) {
          groupedValues[key] = (groupedValues[key] || 0) + (item.values[key] || 0)
        }
      }

      points = [
        ...largeItems,
        {
          x: 'Outros',
          values: groupedValues,
          total: Object.values(groupedValues).reduce((sum: number, current: number) => sum + current, 0)
        }
      ]
    }
  }

  if (widget.chart_type !== 'pie' && widget.limit_rows && widget.limit_rows > 0) {
    points = points.slice(0, widget.limit_rows)
  }

  return {
    categories: points.map((point: DashboardChartPoint) => point.x),
    series: metricKeys.map((key: string) => ({
      name: normalizeSeriesLabel(key),
      data: points.map((point: DashboardChartPoint) => point.values[key] || 0)
    })),
    dimensionLabel: normalizeSeriesLabel(getChartDimensionKey(widgetData.value[widget.id] || []) || 'Categoria')
  }
}

const formatMetricValue = (row: Record<string, any>) => {
  const [chave, valor] = Object.entries(row || {})[0] || []
  if (chave === undefined) return ''
  const kind = valueKind(chave)
  return kind === 'number' ? valor : formatValue(valor, kind, true)
}

/**
 * Motivo da falha quando o SQL do widget não roda mais (o núcleo devolve status BROKEN e uma
 * linha {error}). Sem isso o gráfico desenhava a mensagem de erro como se fosse uma categoria.
 */
const widgetError = (widget: Widget): string | null => {
  const data = widgetData.value[widget.id]
  const first = Array.isArray(data) && data.length === 1 ? data[0] : null
  if (first && typeof first.error === 'string') return first.error
  if (widget.status === 'BROKEN') return 'A consulta deste painel falhou.'
  return null
}

const router = useRouter()
const askAgainInChat = (widget: Widget) => {
  router.push({ path: '/chat', state: { initialQuery: widget.question_original } })
}

const openInExplorer = (widget: Widget) => {
  const sql = widget.sql_validated?.trim()
  if (!sql) return
  setPendingExplorerSql({ sql, title: widget.title })
  router.push('/explorar')
}

const openInChartBuilder = (widget: Widget) => {
  const saved = getExplorerChartConfig(widget.id)
  if (!saved) return
  setPendingExplorerChartConfig({ widgetId: widget.id, title: widget.title, config: saved })
  router.push('/explorar')
}

const { contextos, selectedId: selectedContextoId, loadContextos } = useContextos()
const activeContextoNome = computed(() =>
  contextos.value.find((c) => c.id === selectedContextoId.value)?.name ?? null,
)
const reportModalOpen = ref(false)

onMounted(() => {
  void loadContextos()
})

const reportEligibleWidgets = computed<DashboardReportWidgetItem[]>(() => {
  const ordered = [...layout.value].sort((a: any, b: any) => (a.y - b.y) || (a.x - b.x))
  return ordered
    .map((entry: any) => entry.widget as Widget)
    .filter((widget: Widget) => {
      const raw = widgetData.value[widget.id]
      return Array.isArray(raw) && raw.length > 0 && !widgetError(widget)
    })
    .map((widget: Widget) => ({
      id: widget.id,
      title: widget.title,
      chartType: widget.chart_type,
      sql: widget.sql_validated || '',
      rows: widget.chart_type === 'metric_card' || isSingleRecordWidget(widget)
        ? (widgetData.value[widget.id] as Array<Record<string, any>>)
        : (getProcessedData(widget) as Array<Record<string, any>>),
    }))
})

const sqlModal = ref<{ isOpen: boolean; title: string; sql: string }>({
  isOpen: false,
  title: '',
  sql: '',
})
const sqlModalCloseBtnRef = ref<HTMLButtonElement | null>(null)
const sqlCopied = ref(false)

const openSqlModal = (widget: Widget) => {
  const sql = widget.sql_validated?.trim()
  if (!sql) return
  sqlCopied.value = false
  sqlModal.value = {
    isOpen: true,
    title: widget.title,
    sql,
  }
  void nextTick(() => {
    sqlModalCloseBtnRef.value?.focus()
  })
}

const closeSqlModal = () => {
  sqlModal.value = { isOpen: false, title: '', sql: '' }
  sqlCopied.value = false
}

const copyModalSql = async () => {
  if (!sqlModal.value.sql) return
  try {
    await navigator.clipboard.writeText(sqlModal.value.sql)
    sqlCopied.value = true
    setTimeout(() => { sqlCopied.value = false }, 1800)
  } catch {
    showToast('Não foi possível copiar o SQL.', 'error')
  }
}

const openModalSqlInExplorer = () => {
  if (!sqlModal.value.sql) return
  setPendingExplorerSql({ sql: sqlModal.value.sql, title: sqlModal.value.title })
  closeSqlModal()
  router.push('/explorar')
}

// Registro único com >= 4 colunas (ex.: currículo Lattes, detalhe de projeto) abre em Ficha por padrão.
const singleRecordViewMode = ref<Record<string, 'card' | 'table'>>({})

const isSingleRecordWidget = (widget: Widget): boolean => {
  if (widget.chart_type !== 'table') return false
  const data = widgetData.value[widget.id]
  if (!Array.isArray(data) || data.length !== 1) return false
  const first = data[0]
  if (!first || typeof first !== 'object' || typeof first.error === 'string') return false
  return Object.keys(first).length >= 4
}

const getSingleRecordMode = (widgetId: string): 'card' | 'table' => {
  return singleRecordViewMode.value[widgetId] ?? 'card'
}

const isChartable = (widgetId: string) => {
  const data = widgetData.value[widgetId]
  if (!Array.isArray(data) || data.length === 0) return false
  const firstRow = data[0]
  const values = Object.values(firstRow)
  if (values.length < 2) return false

  // Verifica especificamente se a segunda coluna tem dados numéricos válidos
  // (getParsedData usa a segunda coluna como o valor 'y')
  return getChartMetricKeys(data).length > 0
}

const canUsePieChart = (widget: Widget) => {
  if (!isChartable(widget.id)) return false
  // Mesma regra do chat: uma série só, sem negativos e com algum valor positivo.
  return canUsePie(getChartModel(widget).series)
}

const canSwitchVisualization = (widget: Widget) => {
  if (widget.chart_type === 'metric_card') return false
  return isChartable(widget.id)
}

const getProcessedData = (widget: Widget) => {
  const data = widgetData.value[widget.id]
  if (!Array.isArray(data)) return []

  let processed = [...data]

  if (widget.sort_order && widget.sort_order !== 'none') {
    processed.sort((a: Record<string, any>, b: Record<string, any>) => {
      const valA = Number.parseFloat(String(Object.values(a)[1] || 0)) || 0
      const valB = Number.parseFloat(String(Object.values(b)[1] || 0)) || 0
      return widget.sort_order === 'asc' ? valA - valB : valB - valA
    })
  }

  if (widget.limit_rows && widget.limit_rows > 0) {
    processed = processed.slice(0, widget.limit_rows)
  }

  return processed
}

// --- Tooltip Builder ---

const buildChartTooltip = (
  label: string,
  rows: Array<{ name: string; value: number; color: string }>
) => {
  const bg = isDark.value ? '#1A221D' : '#ffffff'
  const border = isDark.value ? 'rgba(54,146,81,0.25)' : '#E2E8DF'
  const text = isDark.value ? '#F0F4F1' : '#241920'
  const muted = isDark.value ? 'rgba(255,255,255,0.72)' : '#465249'
  const safeLabel = escapeTooltipHtml(label)

  if (rows.length === 1) {
    const [row] = rows
    return `
      <div style="background:${bg}; border:1px solid ${border}; color:${text}; box-shadow:rgba(0,0,0,0.16) 0px 6px 16px; min-width:150px; max-width:280px; white-space:normal; word-break:break-word; padding:10px 14px; border-radius:10px;">
        <div style="font-weight:600; font-size:13px; line-height:1.3; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid ${border};">${safeLabel}</div>
        <div class="flex items-center gap-2">
          <span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${row.color};flex-shrink:0;"></span>
          <span class="font-bold text-sm" style="color:${row.color}">${formatValue(row.value, valueKind(row.name), true)}</span>
        </div>
      </div>
    `
  }

  const content = rows.map((row) => `
      <div class="flex items-center justify-between gap-4 mt-1.5">
        <div class="flex items-center gap-1.5 min-w-0">
          <span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${row.color};flex-shrink:0;"></span>
          <span style="color:${muted};" class="text-xs font-medium">${escapeTooltipHtml(formatSeriesLabel(row.name))}</span>
        </div>
        <span class="font-bold text-sm shrink-0" style="color:${row.color}">${formatValue(row.value, valueKind(row.name), true)}</span>
      </div>
    `).join('')
  return `
    <div style="background:${bg}; border:1px solid ${border}; color:${text}; box-shadow:rgba(0,0,0,0.16) 0px 6px 16px; min-width:180px; max-width:280px; white-space:normal; word-break:break-word; padding:10px 14px; border-radius:10px;">
      <div style="font-weight:600; font-size:13px; line-height:1.3; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid ${border};">${safeLabel}</div>
      ${content}
    </div>
  `
}

// --- Chart Options & Responsive Sizing ---

const { fontScale, chartFontScale, scaleChartPx } = useFontScale()
const chartPx = (basePx: number) => scaleChartPx(basePx, fontScale.value)
const gridRowHeight = computed(() => gridRowHeightForFontScale(fontScale.value))

// Mede largura e altura reais do slot de gráfico via ResizeObserver para nunca vazar no rodapé
// ao mudar o tamanho da fonte ou expandir/redimensionar cards.
const chartSlotSizes = ref<Record<string, { width: number; height: number }>>({})
const chartSlotObservers = new Map<string, ResizeObserver>()
const chartSlotElements = new Map<string, HTMLElement>()
let pendingSizeFrame: number | null = null
const pendingSizeUpdates = new Map<string, { width: number; height: number }>()

function flushChartSlotSizes() {
  pendingSizeFrame = null
  if (pendingSizeUpdates.size === 0) return
  let changed = false
  const next = { ...chartSlotSizes.value }
  for (const [id, size] of pendingSizeUpdates.entries()) {
    const prev = next[id]
    if (!prev || Math.abs(prev.width - size.width) >= 4 || Math.abs(prev.height - size.height) >= 4) {
      next[id] = size
      changed = true
    }
  }
  pendingSizeUpdates.clear()
  if (changed) {
    chartSlotSizes.value = next
  }
}

function scheduleSlotSizeUpdate(widgetId: string, width: number, height: number) {
  if (width <= 0 && height <= 0) return
  pendingSizeUpdates.set(widgetId, { width: Math.round(width), height: Math.round(height) })
  if (pendingSizeFrame === null && typeof window !== 'undefined' && typeof window.requestAnimationFrame === 'function') {
    pendingSizeFrame = window.requestAnimationFrame(flushChartSlotSizes)
  } else if (typeof window === 'undefined' || typeof window.requestAnimationFrame !== 'function') {
    flushChartSlotSizes()
  }
}

function registerChartSlot(widgetId: string, target: Element | ComponentPublicInstance | null) {
  const el = target instanceof HTMLElement ? target : null
  const existingEl = chartSlotElements.get(widgetId)
  if (existingEl === el) return

  chartSlotObservers.get(widgetId)?.disconnect()
  chartSlotObservers.delete(widgetId)
  chartSlotElements.delete(widgetId)

  if (!el) return
  chartSlotElements.set(widgetId, el)

  const measure = () => {
    const rect = el.getBoundingClientRect()
    scheduleSlotSizeUpdate(widgetId, rect.width || el.clientWidth, rect.height || el.clientHeight)
  }
  measure()

  if (typeof ResizeObserver !== 'undefined') {
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0]
      if (!entry) return
      scheduleSlotSizeUpdate(widgetId, entry.contentRect.width, entry.contentRect.height)
    })
    observer.observe(el)
    chartSlotObservers.set(widgetId, observer)
  }
}

onBeforeUnmount(() => {
  if (pendingSizeFrame !== null && typeof window !== 'undefined') {
    window.cancelAnimationFrame(pendingSizeFrame)
    pendingSizeFrame = null
  }
  chartSlotObservers.forEach((observer) => observer.disconnect())
  chartSlotObservers.clear()
  chartSlotElements.clear()
})

const getChartOptions = (widget: Widget): ApexOptions => {
  const chartType = widget.chart_type
  const model = getChartModel(widget)
  const categories = model.categories
  const seriesColors = ['#2B7A42', '#749E30', '#1E5E3A', '#0d9488', '#d97706', '#C50707', '#4f46e5', '#0284c7']
  const activeScale = chartFontScale.value
  const labelColor = isDark.value ? 'rgba(255,255,255,0.78)' : '#465249'
  const slotWidth = chartSlotSizes.value[widget.id]?.width || (getWidgetGridDimensions(widget).w >= 8 ? 780 : 480)

  // === PIZZA: legenda completa com porcentagem abaixo do gráfico ===
  if (chartType === 'pie') {
    const pieValues = (model.series[0]?.data || []).map((v) => Number(v) || 0)
    const pieTotal = pieValues.reduce((sum, v) => sum + v, 0)
    return {
      chart: {
        type: 'pie' as any,
        toolbar: { show: false },
        fontFamily: 'IBM Plex Sans, system-ui, sans-serif',
        background: 'transparent',
        accessibility: { enabled: false },
        animations: { enabled: true, speed: 400 },
        events: {
          dataPointSelection: (_event: any, _chartContext: any, config?: any) => {
            const label = categories[config?.dataPointIndex ?? -1]
            if (label === 'Outros') {
              expandedWidgets.value[widget.id] = true
            }
          },
          legendClick: (_chartContext: any, seriesIndex?: number) => {
            const label = categories[seriesIndex ?? -1]
            if (label === 'Outros') {
              expandedWidgets.value[widget.id] = true
            }
          }
        }
      },
      labels: categories,
      plotOptions: {
        pie: {
          customScale: 0.92,
          dataLabels: {
            minAngleToShowLabel: 5
          }
        }
      },
      grid: {
        padding: {
          top: 6,
          right: 8,
          bottom: 6,
          left: 8
        }
      },
      dataLabels: {
        enabled: true,
        formatter: (value: number) => `${fmt(Number(value), 1)}%`,
        style: { fontSize: chartPx(11), fontWeight: 600 },
        dropShadow: { enabled: false }
      },
      tooltip: {
        followCursor: true,
        theme: isDark.value ? 'dark' : 'light',
        custom: ({ series, seriesIndex, w }: any) => {
          const label = w.globals.labels[seriesIndex]
          const val = series[seriesIndex]
          const sliceColor = w.globals.colors[seriesIndex]
          return buildChartTooltip(label, [{ name: model.series[0]?.name || 'Total', value: val, color: sliceColor }])
        }
      },
      stroke: {
        width: 2,
        colors: [isDark.value ? '#1A221D' : '#ffffff']
      },
      colors: seriesColors,
      legend: {
        show: true,
        position: 'bottom',
        horizontalAlign: 'center',
        fontSize: chartPx(11),
        formatter: (legendName: string, opts?: { seriesIndex?: number }) => {
          const idx = opts?.seriesIndex ?? -1
          if (pieTotal <= 0 || idx < 0 || idx >= pieValues.length) return legendName
          const pct = (pieValues[idx] / pieTotal) * 100
          return `${legendName} (${fmt(pct, 1)}%)`
        },
        markers: {
          size: Math.round(4 * activeScale),
          offsetX: 0,
          offsetY: 0
        },
        itemMargin: {
          horizontal: 10,
          vertical: 4
        },
        labels: {
          colors: labelColor
        }
      }
    }
  }

  // === BAR VERTICAL, BAR HORIZONTAL, LINE, AREA ===
  const isLine = chartType === 'line'
  const isArea = chartType === 'area'
  const isHorizontalBar = chartType === 'horizontal_bar'
  const eixoValores = axisKind(model.series.map((serie: DashboardChartSeries) => serie.name))
  const valueAxisTitle = model.series.length === 1 ? formatSeriesLabel(model.series[0].name) : 'Valor'
  const verticalXAxis = computeVerticalXAxisLayout(categories, slotWidth, activeScale)
  const horizontalYAxis = computeHorizontalYAxisLayout(categories, slotWidth, activeScale)
  const chartIsWide = getWidgetGridDimensions(widget).w >= 8

  let apexType: string = 'bar'
  if (isLine) apexType = 'line'
  if (isArea) apexType = 'area'

  return {
    chart: {
      type: apexType as any,
      toolbar: { show: false },
      fontFamily: 'IBM Plex Sans, system-ui, sans-serif',
      background: 'transparent',
      accessibility: { enabled: false },
      animations: { enabled: true, speed: 400 },
      events: {
        dataPointSelection: (_event: any, _chartContext: any, config?: any) => {
          const label = categories[config?.dataPointIndex ?? -1]
          if (label === 'Outros') {
            expandedWidgets.value[widget.id] = true
          }
        },
        click: (_event: any, _chartContext: any, config?: any) => {
          if (config && config.dataPointIndex !== undefined && config.dataPointIndex !== -1) {
            const label = categories[config.dataPointIndex]
            if (label === 'Outros') {
              expandedWidgets.value[widget.id] = true
            }
          }
        },
        xAxisLabelClick: (_event: any, _chartContext: any, config?: any) => {
          if (config && config.labelIndex !== undefined) {
            const label = categories[config.labelIndex]
            if (label === 'Outros') {
              expandedWidgets.value[widget.id] = true
            }
          }
        }
      }
    },
    dataLabels: { enabled: false },
    grid: {
      borderColor: isDark.value ? 'rgba(255,255,255,0.08)' : 'rgba(22,70,43,0.08)',
      strokeDashArray: 3,
      padding: {
        left: isHorizontalBar ? horizontalYAxis.leftPadding : Math.round(8 * activeScale),
        right: Math.round(16 * activeScale),
        bottom: isHorizontalBar ? Math.round(8 * activeScale) : verticalXAxis.bottomPadding,
      }
    },
    xaxis: isHorizontalBar
      ? {
          categories: horizontalYAxis.formattedCategories,
          tooltip: { enabled: false },
          title: {
            text: valueAxisTitle,
            offsetY: 2,
            style: {
              fontSize: chartPx(11),
              fontWeight: 600,
              color: labelColor
            }
          },
          labels: {
            show: true,
            style: {
              fontSize: chartPx(10.5),
              fontWeight: 600,
              colors: labelColor
            },
            formatter: (value: any) => formatValue(value, eixoValores)
          },
          axisBorder: { show: false },
          axisTicks: { show: false }
        }
      : {
          categories: verticalXAxis.formattedCategories,
          tooltip: { enabled: false },
          // Pontos/colunas centralizados na categoria: impede corte do 1º e último rótulo nas bordas.
          tickPlacement: 'between',
          title: {
            text: formatSeriesLabel(model.dimensionLabel),
            offsetY: 2,
            style: {
              fontSize: chartPx(11),
              fontWeight: 600,
              color: labelColor
            }
          },
          labels: {
            show: true,
            rotate: verticalXAxis.rotate,
            rotateAlways: verticalXAxis.rotateAlways,
            hideOverlappingLabels: false,
            trim: false,
            maxHeight: verticalXAxis.maxHeight,
            style: {
              fontSize: chartPx(verticalXAxis.fontSizePx),
              fontWeight: 600,
              colors: labelColor
            }
          },
          axisBorder: { show: false },
          axisTicks: { show: true }
        },
    yaxis: isHorizontalBar
      ? {
          tooltip: { enabled: false },
          labels: {
            show: true,
            maxWidth: horizontalYAxis.maxWidth,
            style: {
              fontSize: chartPx(horizontalYAxis.fontSizePx),
              fontWeight: 600,
              colors: labelColor
            }
          }
        }
      : {
          tooltip: { enabled: false },
          min: isArea && model.series.every((serie) => serie.data.every((v) => v >= 0)) ? 0 : undefined,
          title: {
            text: valueAxisTitle,
            style: {
              fontSize: chartPx(11),
              fontWeight: 600,
              color: labelColor
            }
          },
          labels: {
            show: true,
            style: {
              fontSize: chartPx(10.5),
              fontWeight: 600,
              colors: labelColor
            },
            formatter: (value: any) => formatValue(value, eixoValores)
          }
        },
    tooltip: {
      theme: isDark.value ? 'dark' : 'light',
      shared: true,
      intersect: false,
      followCursor: true,
      custom: ({ series, dataPointIndex }: any) => {
        const label = categories[dataPointIndex]
        const rows = model.series.map((serie: any, index: number) => ({
          name: serie.name,
          value: series[index]?.[dataPointIndex] ?? 0,
          color: seriesColors[index % seriesColors.length]
        }))
        return buildChartTooltip(label, rows)
      }
    },
    stroke: {
      curve: 'smooth',
      width: (isLine || isArea) ? 3 : 0
    },
    fill: {
      type: isArea ? 'gradient' : 'solid',
      gradient: isArea ? { shadeIntensity: 1, opacityFrom: 0.6, opacityTo: 0.16, stops: [0, 90, 100] } : undefined
    },
    markers: {
      size: (isLine || isArea) ? 4 : 0,
      hover: { size: 6 }
    },
    plotOptions: {
      bar: {
        horizontal: isHorizontalBar,
        borderRadius: 6,
        borderRadiusApplication: 'end',
        columnWidth: chartIsWide ? '68%' : '62%',
        barHeight: '64%'
      }
    },
    colors: seriesColors,
    legend: {
      show: model.series.length > 1,
      position: 'top',
      horizontalAlign: 'left',
      fontSize: chartPx(12),
      markers: {
        size: Math.round(4 * activeScale),
        offsetX: 0,
        offsetY: 0
      },
      itemMargin: {
        horizontal: 10,
        vertical: 4
      },
      formatter: (seriesName: string) => formatSeriesLabel(seriesName),
      labels: {
        colors: labelColor
      }
    }
  }
}

const getChartSeries = (widget: Widget) => {
  const model = getChartModel(widget)
  if (widget.chart_type === 'pie') return model.series[0]?.data || []
  return model.series
}

// Usa a altura real medida no container flex-1 do card; enquanto não mede, usa estimativa escalada por fontScale.
const getChartPixelHeight = (item: any): number => {
  const measured = chartSlotSizes.value[item.widget.id]?.height
  if (measured && measured > 60) {
    return Math.max(120, Math.floor(measured) - 8)
  }
  const rowHeight = gridRowHeight.value
  const marginY = 10
  const totalGridHeight = item.h * rowHeight + Math.max(0, item.h - 1) * marginY
  const reserved = Math.round(170 * chartFontScale.value)
  return Math.max(totalGridHeight - reserved, 160)
}
</script>

<template>
  <div class="p-4 md:p-8 min-h-full">
    <!-- Header Section -->
    <div class="relative mb-6 border-b border-border-subtle pb-6 dark:border-white/5 space-y-4">
      <transition
        enter-active-class="transition duration-200 ease-out"
        enter-from-class="opacity-0 translate-y-1 scale-95"
        enter-to-class="opacity-100 translate-y-0 scale-100"
        leave-active-class="transition duration-150 ease-in"
        leave-from-class="opacity-100 translate-y-0 scale-100"
        leave-to-class="opacity-0 translate-y-1 scale-95"
      >
        <div
          v-if="toast"
          role="status"
          aria-live="polite"
          class="absolute right-0 bottom-3 z-[60] flex min-w-[270px] max-w-md items-stretch overflow-hidden rounded-xl border border-border-standard bg-surface text-text-primary shadow-2xl dark:bg-[#1a221d]"
        >
          <div
            :class="[
              'w-2 shrink-0',
              toast.type === 'success' ? 'bg-[#1f5c31] dark:bg-[#4ade80]' : 'bg-[#b91c1c] dark:bg-red-500'
            ]"
            aria-hidden="true"
          />
          <div class="flex flex-1 items-center gap-2.5 px-3.5 py-2.5">
            <CheckCircle2
              v-if="toast.type === 'success'"
              class="h-5 w-5 shrink-0 text-[#1f5c31] dark:text-[#4ade80]"
              aria-hidden="true"
            />
            <AlertCircle
              v-else
              class="h-5 w-5 shrink-0 text-[#b91c1c] dark:text-red-400"
              aria-hidden="true"
            />
            <span class="flex-1 text-xs font-semibold leading-snug sm:text-sm">{{ toast.message }}</span>
            <button
              type="button"
              class="cursor-pointer rounded-md p-1 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
              aria-label="Fechar aviso"
              @click="toast = null"
            >
              <X class="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </transition>
      <div class="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-start">
        <div class="min-w-0 flex-1">
          <h1 class="text-3xl font-semibold tracking-[-0.04em] text-primary dark:text-white md:text-4xl">
            Meu painel
          </h1>
          <p class="mt-2 text-sm font-medium leading-relaxed text-text-secondary dark:text-gray-400 md:text-base">
            Acompanhe suas análises salvas de pesquisa e extensão. Arraste ou redimensione qualquer card pelas bordas ou cantos — as posições são salvas automaticamente.
          </p>
          <p class="mt-2.5 inline-flex items-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated/70 px-3 py-1.5 text-sm text-text-muted">
            <Info class="h-4 w-4 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" aria-hidden="true" />
            <span><strong class="font-semibold text-text-secondary">Editar gráfico</strong> fica disponível apenas em análises criadas na aba <strong class="font-semibold text-text-secondary">Gráfico</strong> do Explorar Dados.</span>
          </p>
        </div>

        <button
          type="button"
          :disabled="isSyncingAll || widgets.length === 0"
          title="Recarrega todos os gráficos e tabelas com a base de dados atual"
          @click="handleSyncAll"
          class="btn-primary flex h-10 w-full shrink-0 items-center justify-center gap-2 overflow-hidden whitespace-nowrap px-4 text-sm disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto cursor-pointer"
        >
          <RefreshCw
            class="w-4 h-4"
            :class="{ 'animate-spin': isSyncingAll }"
          />
          <span>{{ isSyncingAll ? 'Atualizando...' : 'Atualizar dados' }}</span>
        </button>
      </div>

      <!-- Organização do painel (Auto layout + dropdown de Padrões de layout) -->
      <div v-if="widgets.length > 0" class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-[var(--brand-primary)]/30 bg-[var(--accent-light)] px-3 text-xs font-semibold text-[var(--brand-primary)] transition-colors hover:border-[var(--brand-primary)]/65 hover:bg-[#d5e7dc] hover:text-[var(--brand-dark)] dark:border-[#68d388]/30 dark:bg-[#2B7A42]/20 dark:text-[#68d388] dark:hover:border-[#68d388]/65 dark:hover:bg-[#2B7A42]/35 dark:hover:text-[#8de0a8]"
          title="Organiza indicadores, gráficos e tabelas automaticamente da forma mais equilibrada"
          @click="applyAutoLayout"
        >
          <Sparkles class="h-3.5 w-3.5 shrink-0" />
          <span>Auto layout</span>
        </button>

        <div ref="presetsMenuRef" class="relative">
          <button
            type="button"
            role="combobox"
            aria-label="Padrões de layout"
            aria-haspopup="listbox"
            :aria-expanded="presetsMenuOpen"
            class="group inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-border-standard bg-surface px-3 text-xs font-medium text-text-primary transition-colors hover:border-[var(--brand-primary)]/45 hover:bg-surface-elevated hover:text-[var(--brand-primary)] dark:hover:text-[#68d388]"
            @click="presetsMenuOpen = !presetsMenuOpen"
          >
            <LayoutGrid class="h-3.5 w-3.5 shrink-0 text-text-muted transition-colors group-hover:text-[var(--brand-primary)] dark:group-hover:text-[#68d388]" aria-hidden="true" />
            <span>{{ selectedPresetLabel }}</span>
            <ChevronDown :class="['h-3.5 w-3.5 text-text-muted transition-all group-hover:text-[var(--brand-primary)] dark:group-hover:text-[#68d388]', presetsMenuOpen ? 'rotate-180' : '']" aria-hidden="true" />
          </button>

          <transition
            enter-active-class="transition duration-150 ease-out"
            enter-from-class="opacity-0 -translate-y-1 scale-[0.98]"
            enter-to-class="opacity-100 translate-y-0 scale-100"
            leave-active-class="transition duration-100 ease-in"
            leave-from-class="opacity-100 translate-y-0 scale-100"
            leave-to-class="opacity-0 -translate-y-1 scale-[0.98]"
          >
            <ul
              v-if="presetsMenuOpen"
              role="listbox"
              aria-label="Padrões de layout"
              class="absolute left-0 top-full z-[70] mt-1.5 w-56 rounded-xl border border-border-standard/80 bg-surface p-1.5 shadow-elevated"
            >
              <li
                v-for="opt in layoutPresetOptions"
                :key="opt.value"
                role="option"
                :aria-selected="selectedLayoutPreset === opt.value"
                :aria-disabled="opt.disabled ? 'true' : undefined"
                :title="opt.title"
                :class="[
                  'flex items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-xs font-medium transition-colors',
                  opt.disabled
                    ? 'cursor-not-allowed text-text-muted opacity-45'
                    : selectedLayoutPreset === opt.value
                      ? 'cursor-pointer bg-[var(--accent-light)] font-semibold text-[var(--brand-primary)] dark:bg-[#2B7A42]/25 dark:text-[#68d388]'
                      : 'cursor-pointer text-text-primary hover:bg-surface-elevated hover:text-[var(--brand-primary)] dark:hover:text-[#68d388]'
                ]"
                @click="handleSelectLayoutPreset(opt.value, opt.disabled)"
              >
                <span class="flex items-center gap-2">
                  <component :is="opt.icon" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>{{ opt.label }}</span>
                </span>
                <Check v-if="selectedLayoutPreset === opt.value" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              </li>
            </ul>
          </transition>
        </div>

        <button
          type="button"
          :disabled="reportEligibleWidgets.length === 0"
          class="group inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-border-standard bg-surface px-3 text-xs font-medium text-text-primary transition-colors hover:border-[var(--brand-primary)]/45 hover:bg-surface-elevated hover:text-[var(--brand-primary)] disabled:cursor-not-allowed disabled:opacity-45 dark:hover:text-[#68d388]"
          :title="reportEligibleWidgets.length > 0 ? 'Escolher cards do painel e gerar relatório em PDF' : 'Aguarde os dados dos cards carregarem para gerar o relatório'"
          @click="reportModalOpen = true"
        >
          <FileText class="h-3.5 w-3.5 shrink-0 text-text-muted transition-colors group-hover:text-[var(--brand-primary)] dark:group-hover:text-[#68d388]" aria-hidden="true" />
          <span>Gerar relatório</span>
        </button>
      </div>
    </div>

    <div v-if="loading && widgets.length === 0" class="flex justify-center p-12">
      <Loader2 class="h-8 w-8 animate-spin text-accent" />
    </div>

    <div v-else-if="widgets.length === 0" class="rounded-xl border-2 border-dashed border-[var(--border-standard)] bg-surface/80 p-12 text-center shadow-xs transition-colors">
      <div class="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-[var(--brand-primary)]/10 border border-[var(--brand-primary)]/20">
        <BarChart2 class="h-6 w-6 text-[var(--brand-primary)] dark:text-[#68d388]" />
      </div>
      <h3 class="text-lg font-semibold text-text-primary">Nenhum card fixado</h3>
      <p class="mt-1.5 text-sm text-text-secondary">
        Crie uma análise no Chat Estratégico ou no Explorar Dados e clique em "Fixar no Meu Painel".
      </p>
    </div>

    <div v-else ref="gridContainerRef">
    <GridLayout
      v-model:layout="layout"
      :col-num="12"
      :row-height="gridRowHeight"
      :is-draggable="true"
      :is-resizable="true"
      :vertical-compact="true"
      :margin="[10, 10]"
      :use-css-transforms="true"
      @layout-updated="onLayoutUpdated"
    >
      <GridItem
        v-for="item in layout"
        :key="item.i"
        :x="item.x"
        :y="item.y"
        :w="item.w"
        :h="item.h"
        :i="item.i"
        :min-w="item.minW"
        :min-h="item.minH"
        :max-h="item.maxH"
        :resize-option="gridResizeOption"
        drag-allow-from=".widget-drag-handle"
        drag-ignore-from="button, input, select, a, [role='combobox'], [role='listbox'], .widget-edge-resize"
        class="premium-card dashboard-grid-card relative flex flex-col"
        :class="[
          item.widget.chart_type === 'table' || item.widget.chart_type === 'metric_card' ? 'overflow-hidden' : 'overflow-visible hover:z-20',
          syncingWidgetIds.includes(item.widget.id) ? 'ring-1 ring-accent/25 shadow-elevated' : '',
          resizeLimitFeedback?.widgetId === item.widget.id ? 'ring-2 ring-amber-400/80 border-amber-400' : ''
        ]"
        @moved="onItemMoved"
        @resize="onItemResizeStart"
        @resized="onItemResized"
      >
        <!-- Alça na borda esquerda e nos 3 cantos extras (direita, baixo e canto SE são nativos; centro do topo fica livre para arraste) -->
        <div
          class="widget-edge-resize absolute inset-y-4 left-0 z-20 w-2 cursor-ew-resize"
          title="Arraste a borda esquerda para redimensionar"
          @pointerdown.stop.prevent="startEdgeResize($event, item, 'left')"
          @mousedown.stop.prevent
        />
        <div
          class="widget-edge-resize widget-corner-handle widget-corner-nw"
          title="Arraste o canto superior esquerdo para redimensionar"
          @pointerdown.stop.prevent="startEdgeResize($event, item, 'nw')"
          @mousedown.stop.prevent
        />
        <div
          class="widget-edge-resize widget-corner-handle widget-corner-ne"
          title="Arraste o canto superior direito para redimensionar"
          @pointerdown.stop.prevent="startEdgeResize($event, item, 'ne')"
          @mousedown.stop.prevent
        />
        <div
          class="widget-edge-resize widget-corner-handle widget-corner-sw"
          title="Arraste o canto inferior esquerdo para redimensionar"
          @pointerdown.stop.prevent="startEdgeResize($event, item, 'sw')"
          @mousedown.stop.prevent
        />
        <div
          v-if="syncingWidgetIds.includes(item.widget.id)"
          class="absolute inset-0 pointer-events-none z-10 animate-[shimmer_1.2s_linear_infinite] bg-gradient-to-r from-transparent via-accent/8 to-transparent"
        />

        <!-- Header limpo: sem badge "ANÁLISE", sem check verde OK, título editável e arraste sempre livre -->
        <div :class="[
          'widget-drag-handle group/header flex shrink-0 cursor-move items-start justify-between gap-2 border-b border-border-subtle bg-surface/40 dark:border-white/5',
          item.widget.chart_type === 'metric_card' ? 'px-4 py-3' : 'px-4 py-3.5',
        ]">
          <div class="min-w-0 flex-1 flex items-start gap-2">
            <div class="mt-1 shrink-0 opacity-40 transition-opacity group-hover/header:opacity-90" title="Arrastar para reposicionar">
              <GripVertical class="h-4 w-4 text-text-muted" />
            </div>
            <div class="min-w-0 flex-1">
              <div
                v-if="editingTitleId === item.widget.id"
                class="flex items-center rounded-lg border border-[var(--border-standard)] bg-surface pl-2.5 pr-1 py-0.5 shadow-xs transition-colors focus-within:border-[var(--brand-primary)]/60"
                @mousedown.stop
              >
                <input
                  ref="titleInputRef"
                  v-model="editingTitleDraft"
                  type="text"
                  maxlength="120"
                  aria-label="Novo título do card"
                  class="widget-title-input min-w-0 flex-1 bg-transparent py-0.5 text-sm font-semibold text-text-primary outline-none focus:shadow-none focus-visible:shadow-none"
                  @keydown.enter.prevent="saveEditingTitle(item.widget)"
                  @keydown.escape.prevent="cancelEditingTitle"
                  @blur="saveEditingTitle(item.widget)"
                />
                <div class="ml-1 flex shrink-0 items-center gap-0.5">
                  <button
                    type="button"
                    aria-label="Salvar título"
                    title="Salvar título (Enter)"
                    class="cursor-pointer rounded-md p-1 text-[var(--brand-primary)] transition-colors hover:bg-[var(--accent-light)] dark:text-[#68d388] dark:hover:bg-[#2B7A42]/25"
                    @mousedown.prevent
                    @click="saveEditingTitle(item.widget)"
                  >
                    <Check class="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label="Cancelar edição de título"
                    title="Cancelar (Esc)"
                    class="cursor-pointer rounded-md p-1 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
                    @mousedown.prevent
                    @click="cancelEditingTitle"
                  >
                    <X class="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <div v-else class="flex items-center gap-1.5">
                <h3
                  class="flex min-w-0 items-center gap-1.5 font-semibold leading-tight text-primary dark:text-white"
                  :class="item.widget.chart_type === 'metric_card' ? 'text-sm' : 'text-base'"
                >
                  <span class="truncate" :title="item.widget.title">{{ item.widget.title }}</span>
                  <RefreshCw v-if="item.widget.status === 'STALE'" class="h-3.5 w-3.5 shrink-0 text-amber-500" title="Dados em cache" />
                  <AlertTriangle v-if="item.widget.status === 'BROKEN'" class="h-3.5 w-3.5 shrink-0 text-red-500" title="Consulta com erro" />
                </h3>
                <button
                  type="button"
                  aria-label="Renomear card"
                  title="Renomear card"
                  class="shrink-0 rounded p-1 text-text-muted opacity-55 transition-all hover:bg-surface-elevated hover:text-text-primary hover:opacity-100"
                  @mousedown.stop
                  @click="startEditingTitle(item.widget)"
                >
                  <Pencil class="h-3 w-3" />
                </button>
              </div>
              <p
                v-if="item.widget.question_original"
                class="mt-0.5 truncate text-xs font-medium italic text-text-muted"
                :title="item.widget.question_original"
              >
                "{{ item.widget.question_original }}"
              </p>
            </div>
          </div>

          <div class="flex shrink-0 items-center gap-1" @mousedown.stop>
            <button
              v-if="hasExplorerChartConfig(item.widget.id)"
              type="button"
              class="inline-flex cursor-pointer items-center gap-1 rounded-md border border-[var(--brand-primary)]/30 bg-[var(--accent-light)] px-2 py-1.5 text-xs font-semibold text-[var(--brand-primary)] transition-colors hover:border-[var(--brand-primary)]/65 hover:bg-[#d5e7dc] hover:text-[var(--brand-dark)] dark:border-[#68d388]/30 dark:bg-[#2B7A42]/20 dark:text-[#68d388] dark:hover:border-[#68d388]/65 dark:hover:bg-[#2B7A42]/35 dark:hover:text-[#8de0a8]"
              title="Editar este gráfico no Construtor do Explorar Dados"
              aria-label="Editar gráfico"
              @click="openInChartBuilder(item.widget)"
            >
              <BarChart2 class="h-3.5 w-3.5 shrink-0" />
              <span class="hidden sm:inline">Editar gráfico</span>
            </button>
            <button
              v-if="item.widget.sql_validated"
              type="button"
              class="cursor-pointer rounded-md border border-transparent bg-surface-elevated p-1.5 text-text-muted transition-colors hover:border-accent/20 hover:text-accent dark:bg-white/5 dark:hover:text-white"
              title="Ver consulta SQL deste card"
              aria-label="Ver consulta SQL"
              @click="openSqlModal(item.widget)"
            >
              <Code2 class="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              class="rounded-md border border-transparent bg-surface-elevated p-1.5 text-text-muted transition-colors hover:border-accent/20 hover:text-accent dark:bg-white/5 dark:hover:text-white"
              :title="isWidgetFullWidth(item) ? 'Restaurar tamanho do card' : 'Expandir card para largura total'"
              :aria-label="isWidgetFullWidth(item) ? 'Restaurar tamanho do card' : 'Expandir card'"
              @click="toggleExpandWidget(item)"
            >
              <Minimize2 v-if="isWidgetFullWidth(item)" class="h-3.5 w-3.5" />
              <Maximize2 v-else class="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              class="rounded-md border border-transparent bg-surface-elevated p-1.5 text-text-muted transition-colors hover:border-accent/20 hover:text-accent dark:bg-white/5 dark:hover:text-white"
              title="Atualizar dados deste card"
              aria-label="Atualizar dados"
              @click="handleForceRefresh(item.widget.id)"
            >
              <RefreshCw :class="['h-3.5 w-3.5', syncingWidgetIds.includes(item.widget.id) ? 'animate-spin text-accent' : '']" />
            </button>
            <button
              type="button"
              class="rounded-md border border-transparent bg-surface-elevated p-1.5 text-text-muted transition-colors hover:border-red-200 hover:bg-red-50 hover:text-red-500 dark:bg-white/5 dark:hover:bg-red-500/10"
              title="Excluir card"
              aria-label="Excluir card"
              @click="requestDelete(item.widget.id)"
            >
              <Trash2 class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <!-- Widget Content -->
        <div
          :class="[
            'relative flex min-h-0 flex-1 flex-col justify-center bg-surface',
            item.widget.chart_type === 'table' ? 'overflow-hidden p-0' : item.widget.chart_type === 'metric_card' ? 'overflow-hidden px-2 py-2' : 'overflow-visible px-2 py-2',
          ]"
        >
          <div v-if="!widgetData[item.widget.id]" class="flex items-center justify-center h-full w-full min-h-[140px]">
            <Loader2 class="w-5 h-5 animate-spin text-gray-400" />
          </div>

          <div
            v-else-if="widgetError(item.widget)"
            class="flex h-full w-full min-h-[150px] flex-col items-center justify-center gap-3 px-6 py-4 text-center"
            role="alert"
          >
            <div class="flex h-11 w-11 items-center justify-center rounded-xl bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-300">
              <AlertTriangle class="h-5 w-5" aria-hidden="true" />
            </div>
            <div class="flex max-w-md flex-col gap-1">
              <p class="text-sm font-semibold text-text-primary">A consulta deste card não pôde ser executada</p>
              <p class="text-xs leading-relaxed text-text-secondary">
                {{ friendlyWidgetErrorMessage(widgetError(item.widget)) }}
              </p>
              <p class="text-xs text-text-muted">
                Você pode refazer a pergunta no Chat, inspecionar a consulta no Explorar Dados ou excluir este card.
              </p>
            </div>
            <details
              v-if="widgetError(item.widget) && widgetError(item.widget) !== friendlyWidgetErrorMessage(widgetError(item.widget))"
              class="w-full max-w-md rounded-lg border border-border-subtle bg-surface-elevated/40 px-3 py-1.5 text-left text-xs"
            >
              <summary class="cursor-pointer font-medium text-text-muted">Ver detalhe técnico</summary>
              <code class="mt-1 block break-words font-mono text-[11px] text-text-muted">
                {{ widgetError(item.widget) }}
              </code>
            </details>
            <div class="flex flex-wrap justify-center gap-2 pt-1">
              <button
                type="button"
                class="btn-primary inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold"
                @click="askAgainInChat(item.widget)"
              >
                <MessageSquare class="h-3.5 w-3.5" aria-hidden="true" />
                Refazer no Chat
              </button>
              <button
                v-if="item.widget.sql_validated"
                type="button"
                class="inline-flex items-center gap-1.5 rounded-md border border-border-standard bg-surface px-3 py-1.5 text-xs font-medium text-text-primary transition-colors hover:bg-surface-elevated"
                @click="openInExplorer(item.widget)"
              >
                <Compass class="h-3.5 w-3.5" aria-hidden="true" />
                Abrir no Explorar Dados
              </button>
              <button
                type="button"
                class="inline-flex items-center gap-1.5 rounded-md border border-border-subtle px-3 py-1.5 text-xs font-medium text-text-muted transition-colors hover:border-red-200 hover:text-red-500"
                @click="requestDelete(item.widget.id)"
              >
                <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
                Excluir
              </button>
            </div>
          </div>

          <div
            v-else-if="item.widget.chart_type === 'metric_card'"
            class="dashboard-metric flex h-full w-full flex-col items-center justify-center gap-1.5 px-3 py-2 text-center"
          >
            <p class="text-xs font-medium tracking-wide text-text-muted">Indicador</p>
            <h3 class="dashboard-metric-value font-semibold tracking-tight text-text-primary tabular-nums">
              {{ formatMetricValue(widgetData[item.widget.id][0]) }}
            </h3>
          </div>

          <!-- Registro único com >= 4 colunas (ex.: currículo Lattes): abre em Ficha por padrão com alternador Ficha | Tabela -->
          <div
            v-else-if="isSingleRecordWidget(item.widget)"
            class="flex h-full min-h-0 w-full flex-col"
          >
            <div class="flex shrink-0 items-center justify-end border-b border-border-subtle/60 bg-surface/60 px-3 py-1.5">
              <div class="inline-flex rounded-lg border border-border-subtle bg-surface-elevated/60 p-0.5 text-xs">
                <button
                  type="button"
                  :aria-pressed="getSingleRecordMode(item.widget.id) === 'card'"
                  :class="[
                    'rounded-md px-2.5 py-0.5 font-semibold transition-colors',
                    getSingleRecordMode(item.widget.id) === 'card'
                      ? 'bg-[var(--brand-primary)] text-white hover:bg-[var(--brand-dark)] dark:hover:bg-[#1E5E3A]'
                      : 'text-text-secondary hover:text-text-primary'
                  ]"
                  @click="singleRecordViewMode[item.widget.id] = 'card'"
                >
                  Ficha
                </button>
                <button
                  type="button"
                  :aria-pressed="getSingleRecordMode(item.widget.id) === 'table'"
                  :class="[
                    'rounded-md px-2.5 py-0.5 font-semibold transition-colors',
                    getSingleRecordMode(item.widget.id) === 'table'
                      ? 'bg-[var(--brand-primary)] text-white hover:bg-[var(--brand-dark)] dark:hover:bg-[#1E5E3A]'
                      : 'text-text-secondary hover:text-text-primary'
                  ]"
                  @click="singleRecordViewMode[item.widget.id] = 'table'"
                >
                  Tabela
                </button>
              </div>
            </div>
            <div
              v-if="getSingleRecordMode(item.widget.id) === 'card'"
              :ref="(el) => registerSingleRecordSlot(item.widget.id, el)"
              class="custom-scrollbar min-h-0 flex-1 overflow-auto p-3"
            >
              <ChatSingleRecordCard :row="widgetData[item.widget.id][0]" />
            </div>
            <WidgetTable
              v-else
              :data="getProcessedData(item.widget)"
              :sort-key="getTableSort(item.widget.id).key"
              :sort-dir="getTableSort(item.widget.id).dir"
              class="min-h-0 flex-1 w-full"
              @update:sort-key="setTableSortKey(item.widget.id, $event)"
              @update:sort-dir="setTableSortDir(item.widget.id, $event)"
            />
          </div>

          <WidgetTable
            v-else-if="item.widget.chart_type === 'table'"
            :data="getProcessedData(item.widget)"
            :sort-key="getTableSort(item.widget.id).key"
            :sort-dir="getTableSort(item.widget.id).dir"
            class="h-full w-full"
            @update:sort-key="setTableSortKey(item.widget.id, $event)"
            @update:sort-dir="setTableSortDir(item.widget.id, $event)"
          />

          <div
            v-else
            :ref="(el) => registerChartSlot(item.widget.id, el)"
            role="img"
            :aria-label="`Gráfico: ${item.widget.title}`"
            class="relative min-h-0 flex-1 w-full overflow-visible"
          >
            <div class="absolute inset-0 flex items-center justify-center">
              <VueApexCharts
                :key="`${item.widget.id}-${item.widget.chart_type}-${item.widget.limit_rows}-${item.widget.sort_order}-${expandedWidgets[item.widget.id] ? 'exp' : 'grp'}-${fontScale}-${isDark ? 'dark' : 'light'}-${item.w}-${item.h}`"
                width="100%"
                :height="getChartPixelHeight(item)"
                :options="getChartOptions(item.widget)"
                :series="getChartSeries(item.widget)"
                class="w-full"
              />
            </div>
          </div>
        </div>

        <!-- Overlay suave com fade + pill em linha única no centro do card ao atingir limite mínimo ou máximo -->
        <transition
          enter-active-class="transition duration-150 ease-out"
          enter-from-class="opacity-0"
          enter-to-class="opacity-100"
          leave-active-class="transition duration-150 ease-in"
          leave-from-class="opacity-100"
          leave-to-class="opacity-0"
        >
          <div
            v-if="resizeLimitFeedback?.widgetId === item.widget.id"
            role="status"
            class="pointer-events-none absolute inset-0 z-40 flex items-center justify-center rounded-xl bg-surface/65 backdrop-blur-[1.5px] dark:bg-black/45"
          >
            <div class="whitespace-nowrap rounded-full border border-amber-400 bg-amber-50 px-3.5 py-1.5 text-xs font-semibold text-amber-900 shadow-lg dark:border-amber-400/60 dark:bg-amber-950 dark:text-amber-100">
              {{ resizeLimitFeedback?.message }}
            </div>
          </div>
        </transition>

        <!-- Footer Controls: barra única de dropdowns rotulados e ações lado a lado -->
        <div
          class="flex shrink-0 flex-wrap items-center gap-2 border-t border-border-subtle bg-surface/50 px-3 py-2.5 text-xs text-text-secondary dark:border-white/5"
          @mousedown.stop
        >
            <div v-if="canSwitchVisualization(item.widget)" class="flex items-center gap-1.5">
              <span class="text-xs font-medium text-text-muted">Gráfico</span>
              <div class="min-w-[132px]">
                <AppSelect
                  size="xs"
                  title="Tipo de visualização"
                  aria-label="Tipo de visualização"
                  :model-value="item.widget.chart_type"
                  :options="buildWidgetTypeOptions(canUsePieChart(item.widget))"
                  @update:model-value="handleUpdateType(item.widget.id, String($event) as Widget['chart_type'])"
                />
              </div>
            </div>

            <div class="flex items-center gap-1.5">
              <span class="text-xs font-medium text-text-muted">Tamanho</span>
              <div class="min-w-[104px]">
                <AppSelect
                  size="xs"
                  title="Tamanho do card"
                  aria-label="Tamanho do card"
                  :model-value="item.widget.size || 'medium'"
                  :options="widgetSizeOptions(item.widget.size)"
                  @update:model-value="handleUpdateWidget(item.widget.id, { size: String($event) as Widget['size'] })"
                />
              </div>
            </div>

            <template v-if="item.widget.chart_type !== 'metric_card' && !isSingleRecordWidget(item.widget) && (item.widget.chart_type === 'table' || isChartable(item.widget.id))">
              <div class="flex items-center gap-1.5">
                <span class="text-xs font-medium text-text-muted">Ordem</span>
                <div class="min-w-[122px]">
                  <AppSelect
                    size="xs"
                    title="Ordenação dos dados"
                    aria-label="Ordenação dos dados"
                    :model-value="item.widget.sort_order || 'none'"
                    :options="widgetSortOptions"
                    @update:model-value="handleUpdateWidget(item.widget.id, { sort_order: String($event) as Widget['sort_order'] })"
                  />
                </div>
              </div>

              <div v-if="shouldShowLimitControl(item.widget)" class="flex items-center gap-1.5">
                <span class="text-xs font-medium text-text-muted">Exibir</span>
                <div class="min-w-[106px]">
                  <AppSelect
                    size="xs"
                    title="Quantidade de itens exibidos"
                    aria-label="Quantidade de itens exibidos"
                    :model-value="item.widget.limit_rows || 0"
                    :options="getWidgetLimitOptions(item.widget)"
                    @update:model-value="handleUpdateWidget(item.widget.id, { limit_rows: Number($event) })"
                  />
                </div>
              </div>
            </template>

          <button
            v-if="hasOthersOption(item.widget)"
            type="button"
            class="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-md border border-white/12 bg-[var(--brand-primary)] px-2.5 py-1 text-xs font-semibold text-white transition-all hover:bg-[var(--brand-dark)] active:scale-[0.98] dark:hover:bg-[#1E5E3A]"
            @click="expandedWidgets[item.widget.id] = !expandedWidgets[item.widget.id]"
          >
            {{ expandedWidgets[item.widget.id] ? 'Agrupar menores em "Outros"' : `Mostrar todas (${getWidgetRawRowCount(item.widget.id)})` }}
          </button>

          <button
            v-else-if="item.widget.chart_type === 'table' && getTableSort(item.widget.id).key"
            type="button"
            class="shrink-0 cursor-pointer text-xs font-medium text-[var(--brand-primary)] hover:underline dark:text-[#68d388]"
            @click="resetTableSort(item.widget.id)"
          >
            Redefinir ordenação
          </button>
        </div>
      </GridItem>
    </GridLayout>
    </div>

    <ConfirmModal
      :is-open="deleteModal.isOpen"
      title="Remover do painel"
      message="Tem certeza que deseja excluir esta análise do seu painel? Esta ação não pode ser desfeita."
      confirm-text="Remover"
      cancel-text="Cancelar"
      @close="deleteModal = { isOpen: false, widgetId: null }"
      @confirm="confirmDelete"
    />

    <DashboardReportModal
      :is-open="reportModalOpen"
      :widgets="reportEligibleWidgets"
      :contexto-nome="activeContextoNome"
      @close="reportModalOpen = false"
    />

    <!-- Modal de visualização da consulta SQL do card -->
    <div
      v-if="sqlModal.isOpen"
      class="fixed inset-0 z-[80] flex items-center justify-center bg-black/45 p-4 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label="Consulta SQL do card"
      @click.self="closeSqlModal"
      @keydown.escape.prevent="closeSqlModal"
    >
      <div class="w-full max-w-2xl overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-2xl">
        <div class="flex items-center justify-between gap-3 border-b border-border-subtle px-5 py-3.5">
          <div class="flex min-w-0 items-center gap-2">
            <Code2 class="h-4 w-4 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" aria-hidden="true" />
            <h3 class="truncate text-sm font-semibold text-text-primary">
              Consulta SQL — {{ sqlModal.title }}
            </h3>
          </div>
          <button
            ref="sqlModalCloseBtnRef"
            type="button"
            class="cursor-pointer rounded-md p-1 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
            aria-label="Fechar modal de SQL"
            @click="closeSqlModal"
          >
            <X class="h-4 w-4" />
          </button>
        </div>

        <div class="p-5">
          <pre class="custom-scrollbar max-h-80 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-border-subtle bg-surface-elevated/80 p-3.5 font-mono text-xs leading-relaxed text-text-primary">{{ sqlModal.sql }}</pre>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle bg-surface/60 px-5 py-3">
          <button
            type="button"
            class="btn-secondary inline-flex cursor-pointer items-center gap-1.5 px-3 py-1.5 text-xs"
            @click="openModalSqlInExplorer"
          >
            <span>Abrir na Consulta SQL</span>
          </button>
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="btn-secondary inline-flex cursor-pointer items-center gap-1.5 px-3 py-1.5 text-xs"
              @click="copyModalSql"
            >
              <Check v-if="sqlCopied" class="h-3.5 w-3.5 text-[var(--brand-primary)]" aria-hidden="true" />
              <Copy v-else class="h-3.5 w-3.5" aria-hidden="true" />
              <span>{{ sqlCopied ? 'Copiado!' : 'Copiar SQL' }}</span>
            </button>
            <button
              type="button"
              class="btn-primary cursor-pointer px-3.5 py-1.5 text-xs"
              @click="closeSqlModal"
            >
              Fechar
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Substitui o placeholder vermelho padrão do grid-layout-plus por um destaque suave atrás do card */
:deep(.vgl-item--placeholder) {
  background: rgba(43, 122, 66, 0.08) !important;
  border: 1.5px dashed rgba(43, 122, 66, 0.45) !important;
  border-radius: 0.75rem;
  opacity: 1 !important;
  z-index: 0 !important;
}

:deep(.vgl-item--resizing) {
  z-index: 30 !important;
  opacity: 1 !important;
}

.widget-corner-handle {
  position: absolute;
  width: 16px;
  height: 16px;
  z-index: 25;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.45;
  transition: opacity 150ms ease;
}

.dashboard-grid-card:hover .widget-corner-handle {
  opacity: 0.9;
}

.widget-corner-handle::after {
  content: '';
  width: 7px;
  height: 7px;
  border-color: currentColor;
  border-style: solid;
  border-width: 0;
  color: var(--text-muted);
}

.widget-corner-handle:hover::after {
  color: var(--brand-primary);
}

.widget-corner-nw {
  top: 2px;
  left: 2px;
  cursor: nw-resize;
}

.widget-corner-nw::after {
  border-top-width: 2px;
  border-left-width: 2px;
}

.widget-corner-ne {
  top: 2px;
  right: 2px;
  cursor: ne-resize;
}

.widget-corner-ne::after {
  border-top-width: 2px;
  border-right-width: 2px;
}

.widget-corner-sw {
  bottom: 2px;
  left: 2px;
  cursor: sw-resize;
}

.widget-corner-sw::after {
  border-bottom-width: 2px;
  border-left-width: 2px;
}
.widget-title-input:focus,
.widget-title-input:focus-visible {
  outline: none;
  box-shadow: none;
}

.dashboard-metric {
  container-type: inline-size;
}

.dashboard-metric-value {
  max-width: 100%;
  font-size: 1.5rem;
  font-size: clamp(1.125rem, 7cqi, 1.5rem);
  line-height: 1.2;
  overflow-wrap: anywhere;
}

@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}

:deep(.custom-scrollbar::-webkit-scrollbar) {
  width: 5px;
  height: 5px;
}

:deep(.custom-scrollbar::-webkit-scrollbar-track) {
  background: transparent;
}

:deep(.custom-scrollbar::-webkit-scrollbar-thumb) {
  background: rgba(155, 155, 155, 0.2);
  border-radius: 10px;
}

:deep(.custom-scrollbar::-webkit-scrollbar-thumb:hover) {
  background: rgba(155, 155, 155, 0.4);
}

.dark :deep(.custom-scrollbar::-webkit-scrollbar-thumb) {
  background: rgba(255, 255, 255, 0.1);
}

.dark :deep(.custom-scrollbar::-webkit-scrollbar-thumb:hover) {
  background: rgba(255, 255, 255, 0.2);
}

:deep(.custom-scrollbar::-webkit-scrollbar-corner) {
  background: transparent;
}

:deep(.apexcharts-tooltip) {
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  overflow: visible !important;
  white-space: normal !important;
}
</style>
