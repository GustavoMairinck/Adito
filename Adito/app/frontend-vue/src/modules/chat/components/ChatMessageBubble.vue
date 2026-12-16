<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import {
  AreaChart,
  BarChart2,
  BarChartHorizontal,
  Check,
  ChevronDown,
  Code,
  Copy,
  Database,
  Download,
  FileSpreadsheet,
  FileText,
  Info,
  Lightbulb,
  Maximize2,
  Minimize2,
  PieChart,
  Pin,
  Square,
  TrendingUp
} from 'lucide-vue-next'
import BrandIcon from '@/common/components/BrandIcon.vue'
import AditoReasoningTrace from '@/modules/chat/components/AditoReasoningTrace.vue'
import type { ChatMessage } from '@/modules/chat/types'
import type { ExportFormat } from '@/common/utils/exportData'
import { renderMarkdown } from '@/modules/chat/utils/markdown'
import { CHAT_CHART_TYPES, canUsePie, initialChartType, type ChatChartType } from '@/modules/chat/utils/chartType'
import { formatFieldValue } from '@/modules/chat/utils/format'
import { columnLabel } from '@/common/utils/friendlyNames'
import { openExternalUrl } from '@/common/utils/externalUrl'
import ChatResultChart, { canGroupPieOthers } from '@/modules/chat/components/ChatResultChart.vue'
import ChatResultTable from '@/modules/chat/components/ChatResultTable.vue'
import ChatSingleRecordCard from '@/modules/chat/components/ChatSingleRecordCard.vue'

const props = defineProps<{
  message: ChatMessage
}>()

const emit = defineEmits<{
  (e: 'toggle-sql', id: string): void
  (e: 'pin', message: ChatMessage): void
  (e: 'export', payload: { message: ChatMessage; format: ExportFormat }): void
  (e: 'suggest', question: string): void
  (e: 'chart-type', payload: { id: string; type: ChatChartType }): void
}>()

const hasRenderableTable = computed(() => {
  const rows = props.message.table
  if (!Array.isArray(rows) || rows.length === 0) return false
  if (rows.length === 1 && Object.values(rows[0]).every((v) => v === 'null' || v === null || v === undefined)) {
    return false
  }
  return Object.keys(rows[0] || {}).length > 0
})

const tableRowCount = computed(() => props.message.table?.length || 0)

const CURRICULO_COLUMN_RE = /^(formacoes_academicas|areas_atuacao|linhas_pesquisa|idiomas|data_atualizacao_cv|link_lattes|bolsa_produtividade|categoria_bolsa_produtividade)$/i

const isSingleRecord = computed(() => {
  return (
    hasRenderableTable.value
    && !props.message.isScalarResult
    && tableRowCount.value === 1
    && Object.keys(props.message.table?.[0] || {}).length >= 4
  )
})

const isCurriculoSingleRecord = computed(() => {
  if (!isSingleRecord.value || !props.message.table?.[0]) return false
  const sqlLower = (props.message.sql || '').toLowerCase()
  if (sqlLower.includes('vfact_pesquisador_curriculo_resolved')) return true
  return Object.keys(props.message.table[0]).some((key) => CURRICULO_COLUMN_RE.test(key))
})

const singleRecordView = ref<'card' | 'table'>(isCurriculoSingleRecord.value ? 'card' : 'table')

watch(
  () => [props.message.id, isCurriculoSingleRecord.value] as const,
  ([, isCv]) => {
    singleRecordView.value = isCv ? 'card' : 'table'
  },
)

const hasTrace = computed(() => Boolean(props.message.trace?.steps?.length))

const hasFinalResponseContent = computed(() => {
  const m = props.message
  return Boolean(
    m.text ||
      m.isFallback ||
      m.explanation ||
      hasRenderableTable.value ||
      m.sql ||
      m.suggestions?.length ||
      m.interrupted,
  )
})

const canExportTable = computed(() => hasRenderableTable.value && !props.message.isScalarResult)

const exportMenuOpen = ref(false)
const exportMenuRef = ref<HTMLElement | null>(null)
const exportButtonRef = ref<HTMLButtonElement | null>(null)
const exportDropdownRef = ref<HTMLElement | null>(null)
const exportMenuStyle = ref<Record<string, string>>({})
let exportListenersAttached = false

function updateExportMenuPosition() {
  if (typeof window === 'undefined' || !exportMenuRef.value) return
  const rect = exportMenuRef.value.getBoundingClientRect()
  const dropdownRect = exportDropdownRef.value?.getBoundingClientRect()
  const menuWidth = dropdownRect && dropdownRect.width > 0 ? Math.ceil(dropdownRect.width) : 212
  const menuHeight = dropdownRect && dropdownRect.height > 0 ? Math.ceil(dropdownRect.height) : 96
  const margin = 8
  const left = Math.max(margin, Math.min(rect.left, window.innerWidth - menuWidth - margin))
  const spaceBelow = window.innerHeight - rect.bottom

  if (spaceBelow < menuHeight + 16 && rect.top > spaceBelow) {
    exportMenuStyle.value = {
      left: `${left}px`,
      bottom: `${window.innerHeight - rect.top + 6}px`,
      minWidth: '212px',
    }
  } else {
    exportMenuStyle.value = {
      left: `${left}px`,
      top: `${rect.bottom + 6}px`,
      minWidth: '212px',
    }
  }
}

function attachExportListeners() {
  if (exportListenersAttached || typeof document === 'undefined' || typeof window === 'undefined') return
  document.addEventListener('mousedown', handleExportOutsideClick)
  document.addEventListener('keydown', handleExportKeydown, true)
  window.addEventListener('resize', handleExportViewportChange)
  window.addEventListener('scroll', handleExportViewportChange, true)
  exportListenersAttached = true
}

function detachExportListeners() {
  if (!exportListenersAttached || typeof document === 'undefined' || typeof window === 'undefined') return
  document.removeEventListener('mousedown', handleExportOutsideClick)
  document.removeEventListener('keydown', handleExportKeydown, true)
  window.removeEventListener('resize', handleExportViewportChange)
  window.removeEventListener('scroll', handleExportViewportChange, true)
  exportListenersAttached = false
}

watch(exportMenuOpen, (open) => {
  if (open) {
    updateExportMenuPosition()
    attachExportListeners()
    nextTick(() => updateExportMenuPosition())
  } else {
    detachExportListeners()
  }
})

function toggleExportMenu() {
  exportMenuOpen.value = !exportMenuOpen.value
}

function closeExportMenu() {
  exportMenuOpen.value = false
}

function triggerExport(format: ExportFormat) {
  exportMenuOpen.value = false
  emit('export', { message: props.message, format })
}

function handleExportOutsideClick(event: MouseEvent) {
  if (!exportMenuOpen.value) return
  const target = event.target as Node | null
  if (target && (exportMenuRef.value?.contains(target) || exportDropdownRef.value?.contains(target))) return
  closeExportMenu()
}

function handleExportViewportChange() {
  if (!exportMenuOpen.value || !exportMenuRef.value) return
  const rect = exportMenuRef.value.getBoundingClientRect()
  if (rect.bottom < 0 || rect.top > window.innerHeight) {
    closeExportMenu()
    return
  }
  updateExportMenuPosition()
}

function handleExportKeydown(event: KeyboardEvent) {
  if (!exportMenuOpen.value || event.key !== 'Escape') return
  event.preventDefault()
  event.stopPropagation()
  closeExportMenu()
  exportButtonRef.value?.focus()
}
const rowLimit = ref<number | 'all'>(10)
const pieGroupOthers = ref(true)
watch(
  () => props.message.id,
  () => {
    pieGroupOthers.value = true
  },
)
const chartItemCount = computed(() => props.message.chart?.categories.length || tableRowCount.value)
const canTogglePieOthers = computed(() => chartType.value === 'pie' && canGroupPieOthers(props.message.chart))
const rowLimitOptions = computed<Array<number | 'all'>>(() => {
  const total = chartItemCount.value
  const numeric = [5, 10, 15].filter((n) => n < total)
  return [...numeric, 'all']
})
const activeRowLimit = computed<number | 'all'>(() => {
  const current = rowLimit.value
  if (current === 'all') return 'all'
  return current < chartItemCount.value ? current : 'all'
})
const isCopied = ref(false)
const isSqlCopied = ref(false)


const copyToClipboard = async () => {
  if (isCopied.value || !props.message.text) return
  
  let content = props.message.text
  
  // Adicionar interpretação se houver
  if (props.message.explanation) {
    content += `\n\nInterpretação: ${props.message.explanation}`
  }

  // Adicionar resultado escalar se houver
  if (props.message.isScalarResult && props.message.table?.[0]) {
    const [key, value] = Object.entries(props.message.table[0])[0]
    content += `\n\nResultado: ${formatTableValue(key, value)}`
  }

  // Adicionar dados da tabela se houver (com cabeçalhos amigáveis e teto para não poluir a área de transferência)
  if (hasRenderableTable.value && !props.message.isScalarResult && props.message.table?.length) {
    const table = props.message.table
    const keys = Object.keys(table[0])
    const headers = keys.map((key) => columnLabel(key))
    const maxCopiedRows = 25
    const slice = table.slice(0, maxCopiedRows)
    const headerRow = `| ${headers.join(' | ')} |`
    const divider = `| ${headers.map(() => '---').join(' | ')} |`
    const rows = slice
      .map((r) => `| ${keys.map((key) => formatTableValue(key, r[key])).join(' | ')} |`)
      .join('\n')
    const truncatedNotice =
      table.length > maxCopiedRows
        ? `\n\n_... e mais ${table.length - maxCopiedRows} registros (use Exportar CSV/Excel para a tabela completa)._`
        : ''
    content += `\n\nDados:\n${headerRow}\n${divider}\n${rows}${truncatedNotice}`
  }

  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(content)
    } else {
      const textArea = document.createElement('textarea')
      textArea.value = content
      textArea.style.position = 'absolute'
      textArea.style.left = '-999999px'
      document.body.appendChild(textArea)
      textArea.select()
      document.execCommand('copy')
      textArea.remove()
    }
    isCopied.value = true
    setTimeout(() => {
      isCopied.value = false
    }, 2000)
  } catch (err) {
    console.error('Failed to copy text:', err)
  }
}

const copySqlToClipboard = async () => {
  if (isSqlCopied.value || !props.message.sql) return
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(props.message.sql)
    } else {
      const textArea = document.createElement('textarea')
      textArea.value = props.message.sql
      textArea.style.position = 'absolute'
      textArea.style.left = '-999999px'
      document.body.appendChild(textArea)
      textArea.select()
      document.execCommand('copy')
      textArea.remove()
    }
    isSqlCopied.value = true
    setTimeout(() => {
      isSqlCopied.value = false
    }, 2000)
  } catch (err) {
    console.error('Failed to copy SQL:', err)
  }
}

const formatTableValue = (key: string | number, value: unknown) =>
  formatFieldValue(props.message.fieldFormats, key, value)

const renderedText = computed(() => renderMarkdown(props.message.text || ''))

const handleMarkdownClick = (event: MouseEvent) => {
  const target = event.target as HTMLElement | null
  const link = target?.closest<HTMLAnchorElement>('a[data-external-url]')
  const url = link?.dataset.externalUrl
  if (!url) return
  event.preventDefault()
  void openExternalUrl(url, link)
}

const caveats = computed(() =>
  (props.message.caveats || []).filter((item) => typeof item === 'string' && item.trim().length > 0),
)

const chartTypeIcons = {
  bar: BarChart2,
  horizontal_bar: BarChartHorizontal,
  line: TrendingUp,
  area: AreaChart,
  pie: PieChart
} as const

// Tipo escolhido pelo usuário. Até ele escolher, vale a sugestão do agente de painéis e, sem
// sugestão, o formato dos dados (as linhas de uma conversa antiga só chegam depois de abri-la).
const selectedChartType = ref<ChatChartType | null>(props.message.chartType ?? null)
const isPieAvailable = computed(() => canUsePie(props.message.chart?.series))
const pieUnavailableReason = 'Pizza só funciona com uma única série de valores, sem números negativos'

const chartType = computed<ChatChartType>(() => {
  const type = selectedChartType.value ?? initialChartType(props.message.suggestedChartType, props.message.table)
  return type === 'pie' && !isPieAvailable.value ? 'bar' : type
})

const selectChartType = (type: ChatChartType) => {
  if (type === 'pie' && !isPieAvailable.value) return
  selectedChartType.value = type
  // O relatório usa o tipo que está na tela (FR08).
  emit('chart-type', { id: props.message.id, type })
}

const chartTypeTitle = (type: ChatChartType, label: string) => {
  if (type === 'pie' && !isPieAvailable.value) return pieUnavailableReason
  return `Mostrar em ${label.toLowerCase()}`
}

const pinMessage = () => {
  emit('pin', { ...props.message, chartType: chartType.value })
}

onBeforeUnmount(() => {
  detachExportListeners()
})
</script>

<template>
  <div
    :class="[
      'bubble-enter flex w-full min-w-0',
      message.type === 'user' ? 'justify-end' : 'justify-start',
    ]"
  >
    <div :class="[
      'min-w-0',
      message.type === 'user' ? 'max-w-[88%] md:max-w-2xl' : 'w-full max-w-full'
    ]">
      <AditoReasoningTrace
        v-if="message.type === 'ai' && hasTrace && message.trace"
        :trace="message.trace"
        :is-loading="message.isLoading"
        :has-final-content="hasFinalResponseContent"
        :timestamp="message.timestamp"
      />

      <div v-else-if="message.type === 'ai'" class="flex items-center justify-between gap-2 mb-3 pr-1">
        <div class="flex items-center gap-2">
          <div class="w-10 h-10 flex items-center justify-center relative">
            <div v-if="message.isLoading" class="loading-brand-wrapper">
              <BrandIcon alt="" class="relative z-10 h-8 w-8" />
              <div class="loading-brand-ring" />
            </div>
            <BrandIcon v-else alt="" class="h-9 w-9" />
          </div>
          <span class="font-semibold tracking-[-0.03em] text-primary dark:text-white">Adito</span>
        </div>
      </div>

      <div
        v-if="message.type === 'user' || hasFinalResponseContent || (message.isLoading && !hasTrace)"
        :class="[
          'relative group min-w-0 max-w-full rounded-2xl p-4 transition-all',
          message.type === 'user'
            ? 'rounded-tr-sm bg-[var(--brand-dark)] text-white border border-transparent shadow-xs dark:bg-[#1E5E3A] dark:border-[rgba(54,146,81,0.35)]'
            : message.isFallback
              ? 'bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-500/30'
              : 'border border-border-subtle bg-surface shadow-premium'
        ]"
      >
        <template v-if="message.isFallback">
          <div class="flex min-w-0 items-start gap-2">
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2 mb-1.5">
                <BrandIcon alt="" class="h-4 w-4" />
                <span class="text-sm font-semibold text-amber-800 dark:text-amber-500">Adito · Exploração</span>
              </div>
              <p class="text-sm text-amber-700 dark:text-amber-400/90 mb-3 leading-relaxed">
                {{ message.fallbackMessage || 'Não encontrei os dados exatos para esta pergunta. Que tal tentar uma das opções abaixo?' }}
              </p>

              <div v-if="message.suggestions?.length" class="space-y-1.5">
                <div class="grid grid-cols-1 gap-1.5">
                  <button
                    v-for="(suggestion, index) in message.suggestions"
                    :key="`fallback-${index}`"
                    class="text-left w-full p-2.5 text-sm bg-white dark:bg-slate-900 border border-amber-200/50 dark:border-amber-900/40 rounded-lg hover:border-amber-400 hover:shadow-sm hover:bg-amber-50/50 transition-all text-slate-700 dark:text-slate-300"
                    @click="emit('suggest', suggestion.question)"
                  >
                    <div class="flex justify-between items-center text-xs">
                      <span class="line-clamp-2 pr-2">"{{ suggestion.question }}"</span>
                      <span class="shrink-0 text-xs font-medium text-amber-800 dark:text-amber-300">Sugerido</span>
                    </div>
                  </button>
                </div>
              </div>

              <div
                v-if="message.related_attributes?.length"
                class="mt-4 pt-4 border-t border-amber-200/50 dark:border-amber-900/40"
              >
                <div class="flex items-center gap-1.5 mb-2.5">
                  <Database class="w-3.5 h-3.5 text-amber-600 dark:text-amber-500" />
                  <span class="text-xs font-semibold text-amber-800 dark:text-amber-400">
                    Atributos de banco disponíveis neste domínio:
                  </span>
                </div>
                <div class="flex flex-wrap gap-2">
                  <div
                    v-for="(attribute, index) in message.related_attributes"
                    :key="`attr-fallback-${index}`"
                    class="group relative"
                  >
                    <span class="inline-flex items-center px-2 py-1 bg-amber-100/50 dark:bg-amber-900/30 border border-amber-200/60 dark:border-amber-700/50 text-amber-800 dark:text-amber-300 text-xs font-medium rounded-md cursor-help transition-colors hover:bg-amber-200/50">
                      {{ attribute.coluna }}
                    </span>
                    <div class="absolute bottom-full left-0 mb-1 hidden group-hover:block w-48 p-2 bg-slate-800 text-white text-xs rounded shadow-lg z-10">
                      {{ attribute.descricao }}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <p v-if="message.type === 'user'" class="text-white break-words [overflow-wrap:anywhere] whitespace-pre-wrap">
          {{ message.text }}
        </p>

        <template v-else-if="!message.isFallback">
          <div class="min-w-0 max-w-full">
            <div
              v-if="message.text"
              class="chat-markdown min-w-0 max-w-full text-text-primary"
              v-html="renderedText"
              @click="handleMarkdownClick"
            />

            <div v-if="message.isLoading && !hasTrace" :class="['chat-loading-container', message.text ? 'mt-4' : '']" aria-live="polite">
              <div class="chat-loading-status">
                <div class="status-indicator">
                  <span class="status-dot" />
                  <span class="status-dot delay-100" />
                  <span class="status-dot delay-200" />
                </div>
                <span class="status-text">{{ message.loadingStatus || 'Consultando base de dados' }}</span>
              </div>
              <div v-if="!message.text" class="skeleton-group">
                <div class="skeleton-line w-full" />
                <div class="skeleton-line w-[92%] [animation-delay:0.1s]" />
                <div class="skeleton-line w-[68%] [animation-delay:0.2s]" />
              </div>
            </div>

            <div
              v-else-if="message.interrupted"
              :class="[
                'flex items-center gap-1.5 text-xs text-text-muted italic',
                message.text ? 'mt-3 pt-2 border-t border-border-subtle/60 dark:border-white/[0.08]' : ''
              ]"
              role="status"
            >
              <Square class="h-2.5 w-2.5 shrink-0 opacity-70" />
              <span>Resposta interrompida</span>
            </div>
          </div>
        </template>

        <div
          v-if="message.explanation && !message.isFallback"
          class="mt-3 rounded-lg border border-border-subtle bg-surface-elevated/50 px-3 py-2 text-xs leading-relaxed text-text-secondary break-words [overflow-wrap:anywhere] dark:border-white/[0.06]"
        >
          <span class="font-semibold text-primary dark:text-slate-100">Interpretação:</span>
          {{ message.explanation }}
        </div>

        <div
          v-if="message.isScalarResult && hasRenderableTable && message.table?.[0]"
          class="mt-4 text-3xl font-semibold text-primary break-words dark:text-slate-100"
        >
          {{ formatTableValue(Object.keys(message.table[0])[0], Object.values(message.table[0])[0]) }}
        </div>

        <div
          v-if="message.chart?.series?.length && hasRenderableTable && tableRowCount > 1"
          class="mt-4 flex flex-wrap items-center justify-between gap-2 px-1"
        >
          <div
            v-if="chartItemCount > 5 && chartType !== 'pie'"
            class="flex flex-wrap items-center gap-1.5 text-xs text-text-secondary"
          >
            <span class="font-medium">Exibir</span>
            <button
              v-for="option in rowLimitOptions"
              :key="String(option)"
              type="button"
              :class="[
                'rounded-full border px-2.5 py-0.5 font-semibold transition-colors cursor-pointer',
                activeRowLimit === option
                  ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white'
                  : 'border-border-subtle bg-surface-elevated hover:border-accent/50'
              ]"
              @click="rowLimit = option"
            >
              {{ option === 'all' ? `Todos (${chartItemCount})` : option }}
            </button>
          </div>
          <button
            v-else-if="canTogglePieOthers"
            type="button"
            data-testid="chart-toggle-others"
            class="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface-elevated/70 px-2.5 py-1 text-xs font-medium text-text-secondary transition-colors hover:border-[var(--brand-primary)]/40 hover:text-[var(--brand-primary)] cursor-pointer dark:border-white/10 dark:hover:text-[#68d388]"
            @click="pieGroupOthers = !pieGroupOthers"
          >
            <Maximize2 v-if="pieGroupOthers" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <Minimize2 v-else class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{{ pieGroupOthers ? `Mostrar todas (${chartItemCount})` : 'Agrupar menores em "Outros"' }}</span>
          </button>
          <div v-else />

          <div
            class="flex items-center gap-1 rounded-lg border border-border-subtle bg-surface-elevated/45 p-1 dark:border-white/[0.06] dark:bg-white/5"
            role="group"
            aria-label="Tipo de gráfico"
          >
            <button
              v-for="option in CHAT_CHART_TYPES"
              :key="option.value"
              type="button"
              :class="[
                'rounded-md p-1.5 transition-all',
                chartType === option.value
                  ? 'border border-border-subtle bg-surface text-primary shadow-premium dark:bg-slate-700 dark:text-white'
                  : 'border border-transparent text-text-secondary hover:bg-surface/60 hover:text-primary dark:hover:text-white',
                option.value === 'pie' && !isPieAvailable ? 'cursor-not-allowed opacity-40 hover:bg-transparent hover:text-text-secondary' : 'cursor-pointer'
              ]"
              :title="chartTypeTitle(option.value, option.label)"
              :aria-label="option.label"
              :aria-pressed="chartType === option.value"
              :aria-disabled="option.value === 'pie' && !isPieAvailable ? 'true' : undefined"
              :data-chart-type="option.value"
              @click="selectChartType(option.value)"
            >
              <component :is="chartTypeIcons[option.value]" class="w-4 h-4" />
            </button>
          </div>
        </div>

        <ChatResultChart
          v-if="message.chart?.series?.length && hasRenderableTable && tableRowCount > 1"
          :chart="message.chart"
          :type="chartType"
          :row-limit="chartType === 'pie' ? 'all' : activeRowLimit"
          :group-others="pieGroupOthers"
          hide-others-toggle
          @update:group-others="pieGroupOthers = $event"
        />

        <div
          v-if="isSingleRecord && message.table?.[0]"
          class="mt-4"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-xs text-text-muted">
              1 registro detalhado
            </span>
            <div
              class="inline-flex items-center rounded-lg border border-border-subtle bg-surface-elevated/50 p-0.5 text-xs dark:border-white/[0.08]"
              role="group"
              aria-label="Modo de visualização do registro"
            >
              <button
                type="button"
                data-testid="single-record-view-card"
                :aria-pressed="singleRecordView === 'card'"
                :class="[
                  'rounded-md px-2.5 py-1 font-medium transition-colors cursor-pointer',
                  singleRecordView === 'card'
                    ? 'bg-[var(--brand-primary)] text-white'
                    : 'text-text-secondary hover:text-text-primary',
                ]"
                @click="singleRecordView = 'card'"
              >
                Ficha
              </button>
              <button
                type="button"
                data-testid="single-record-view-table"
                :aria-pressed="singleRecordView === 'table'"
                :class="[
                  'rounded-md px-2.5 py-1 font-medium transition-colors cursor-pointer',
                  singleRecordView === 'table'
                    ? 'bg-[var(--brand-primary)] text-white'
                    : 'text-text-secondary hover:text-text-primary',
                ]"
                @click="singleRecordView = 'table'"
              >
                Tabela
              </button>
            </div>
          </div>

          <ChatSingleRecordCard
            v-if="singleRecordView === 'card'"
            :row="message.table[0]"
            :field-formats="message.fieldFormats"
          />
          <ChatResultTable
            v-else
            :rows="message.table"
            :field-formats="message.fieldFormats"
          />
        </div>

        <ChatResultTable
          v-else-if="hasRenderableTable && !message.isScalarResult && message.table"
          :rows="message.table"
          :field-formats="message.fieldFormats"
          :enable-search="tableRowCount > 10"
          show-counter
        />

        <div
          v-if="caveats.length && !message.isFallback"
          data-testid="chat-caveats-callout"
          class="mt-3 flex items-start gap-2 rounded-lg border border-border-subtle bg-surface-elevated/45 px-3.5 py-2.5 text-xs leading-relaxed text-text-secondary dark:border-white/[0.06]"
        >
          <Info class="mt-0.5 h-3.5 w-3.5 shrink-0 text-text-muted" aria-hidden="true" />
          <div class="min-w-0 space-y-1">
            <span :class="['font-semibold text-text-primary', caveats.length === 1 ? 'mr-1.5' : '']">
              {{ caveats.length === 1 ? 'Nota da base:' : 'Notas da base:' }}
            </span>
            <p v-if="caveats.length === 1" class="inline">{{ caveats[0] }}</p>
            <ul v-else class="list-disc space-y-0.5 pl-4">
              <li v-for="(note, idx) in caveats" :key="idx">{{ note }}</li>
            </ul>
          </div>
        </div>

        <div v-if="message.sql || canExportTable" class="mt-4 flex flex-wrap gap-2">
          <button
            v-if="message.sql"
            class="flex items-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-3 py-2 text-xs font-semibold text-primary transition-colors hover:border-accent/30 hover:text-accent dark:text-slate-200"
            @click="emit('toggle-sql', message.id)"
          >
            <Code class="w-4 h-4" />
            {{ message.showSQL ? 'Ocultar SQL' : 'Ver SQL Gerado' }}
          </button>

          <button
            v-if="message.sql && hasRenderableTable"
            class="flex items-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-3 py-2 text-xs font-semibold text-primary transition-colors hover:border-accent/30 hover:text-accent dark:text-slate-200"
            @click="pinMessage"
          >
            <Pin class="w-4 h-4" />
            Fixar no Dashboard
          </button>

          <div v-if="canExportTable" ref="exportMenuRef" class="relative">
            <button
              ref="exportButtonRef"
              type="button"
              data-testid="chat-export-btn"
              aria-haspopup="menu"
              :aria-expanded="exportMenuOpen"
              class="flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface-elevated px-3 py-2 text-xs font-semibold text-primary transition-colors hover:border-accent/30 hover:text-accent dark:text-slate-200"
              @click="toggleExportMenu"
            >
              <Download class="w-4 h-4" aria-hidden="true" />
              <span>Exportar</span>
              <ChevronDown
                class="w-3.5 h-3.5 transition-transform duration-150"
                :class="{ 'rotate-180': exportMenuOpen }"
                aria-hidden="true"
              />
            </button>

            <Teleport to="body">
              <div
                v-if="exportMenuOpen"
                ref="exportDropdownRef"
                role="menu"
                aria-label="Opções de exportação"
                data-testid="chat-export-menu"
                :style="exportMenuStyle"
                class="fixed z-[75] rounded-xl border border-border-subtle bg-surface p-1.5 shadow-premium dark:border-white/10"
              >
                <button
                  type="button"
                  role="menuitem"
                  class="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium text-text-primary transition-colors hover:bg-surface-elevated hover:text-accent"
                  @click="triggerExport('csv')"
                >
                  <FileText class="h-4 w-4 shrink-0 text-text-secondary" aria-hidden="true" />
                  <span>Exportar CSV (.csv)</span>
                </button>
                <button
                  type="button"
                  role="menuitem"
                  class="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium text-text-primary transition-colors hover:bg-surface-elevated hover:text-accent"
                  @click="triggerExport('xlsx')"
                >
                  <FileSpreadsheet class="h-4 w-4 shrink-0 text-emerald-600 dark:text-[#68d388]" aria-hidden="true" />
                  <span>Exportar Excel (.xlsx)</span>
                </button>
              </div>
            </Teleport>
          </div>
        </div>

        <div v-if="message.sql && message.showSQL" class="mt-3 min-w-0 max-w-full rounded-lg border border-border-subtle bg-surface-elevated overflow-hidden dark:border-white/[0.06] dark:bg-black/20">
          <div class="flex items-center justify-between px-3 py-2 border-b border-border-subtle/50 bg-surface/30">
            <span class="text-xs font-bold uppercase tracking-wider text-text-muted">Query SQL</span>
            <button
              type="button"
              @click="copySqlToClipboard"
              class="flex items-center gap-1 px-2 py-1 rounded text-xs font-bold uppercase transition-all text-primary dark:text-slate-300 hover:text-accent dark:hover:text-white hover:bg-surface/50"
            >
              <transition mode="out-in">
                <Check v-if="isSqlCopied" class="w-3 h-3 text-emerald-500" />
                <Copy v-else class="w-3 h-3" />
              </transition>
              {{ isSqlCopied ? 'Copiado' : 'Copiar' }}
            </button>
          </div>
          <div class="p-4 max-w-full">
            <pre class="text-sm text-accent font-mono whitespace-pre-wrap break-words leading-relaxed">{{ message.sql }}</pre>
          </div>
        </div>

        <div
          v-if="!message.isFallback && message.suggestions?.length"
          class="mt-4 pt-4 border-t border-border-subtle dark:border-white/[0.06]"
        >
          <div class="flex items-center gap-2 mb-3">
            <Lightbulb class="w-4 h-4 text-text-muted" />
            <p class="text-sm font-medium text-text-secondary">
              Sugestão: envie uma nova pergunta ou explore as opções abaixo.
            </p>
          </div>
          <div class="grid grid-cols-1 gap-1.5">
            <button
              v-for="(suggestion, index) in message.suggestions"
              :key="`normal-${index}`"
              class="group w-full rounded-lg border border-border-subtle bg-surface-elevated/40 px-3 py-2.5 text-left text-sm text-text-secondary transition-all hover:border-border-standard hover:bg-surface dark:border-white/[0.05] dark:hover:bg-surface-elevated"
              @click="emit('suggest', suggestion.question)"
            >
              <div class="flex justify-between items-center text-xs">
                <span class="line-clamp-2 pr-2 font-medium">"{{ suggestion.question }}"</span>
                <span class="shrink-0 text-xs text-text-muted transition-colors group-hover:text-accent">Executar →</span>
              </div>
            </button>
          </div>

          <div
            v-if="message.related_attributes?.length"
            class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800/50"
          >
            <div class="flex items-center gap-1.5 mb-2">
              <Database class="w-3.5 h-3.5 text-slate-500" />
              <span class="text-xs font-semibold text-slate-600 dark:text-slate-400">
                Atributos relacionados disponíveis:
              </span>
            </div>
            <div class="flex flex-wrap gap-2">
              <div
                v-for="(attribute, index) in message.related_attributes"
                :key="`attr-normal-${index}`"
                class="group relative"
              >
                <span class="inline-flex items-center px-2 py-1 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-white/5 text-slate-600 dark:text-slate-300 text-xs font-medium rounded-md cursor-help transition-colors hover:bg-slate-200 dark:hover:bg-slate-700">
                  {{ attribute.coluna }}
                </span>
                <div class="absolute bottom-full left-0 mb-1 hidden group-hover:block w-48 p-2 bg-slate-800 text-white text-xs rounded shadow-lg z-10">
                  {{ attribute.descricao }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Ações para mensagem da IA (abaixo da resposta) -->
      <div
        v-if="message.type === 'ai' && message.text && !message.isLoading"
        class="flex justify-start mt-1.5 pl-1"
      >
        <button
          type="button"
          data-testid="chat-copy-ai-btn"
          @click="copyToClipboard"
          class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all hover:bg-surface-elevated text-primary dark:text-slate-300 hover:text-accent dark:hover:text-white border border-transparent hover:border-border-subtle cursor-pointer"
          :title="isCopied ? 'Copiado!' : 'Copiar resposta completa'"
        >
          <transition mode="out-in">
            <Check v-if="isCopied" class="w-3.5 h-3.5 text-emerald-500" />
            <Copy v-else class="w-3.5 h-3.5" />
          </transition>
          <span>{{ isCopied ? 'Copiado' : 'Copiar' }}</span>
        </button>
      </div>

      <!-- Ações para mensagem do usuário (mesma tipografia do botão de copiar resposta) -->
      <div v-if="message.type === 'user'" class="flex justify-end mt-1.5 pr-1">
        <button
          type="button"
          data-testid="chat-copy-user-btn"
          @click="copyToClipboard"
          class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all hover:bg-surface-elevated text-primary dark:text-slate-300 hover:text-accent dark:hover:text-white border border-transparent hover:border-border-subtle cursor-pointer"
          :title="isCopied ? 'Copiado!' : 'Copiar pergunta'"
        >
          <transition mode="out-in">
            <Check v-if="isCopied" class="w-3.5 h-3.5 text-emerald-500" />
            <Copy v-else class="w-3.5 h-3.5" />
          </transition>
          <span>{{ isCopied ? 'Copiado' : 'Copiar' }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bubble-enter {
  animation: bubble-enter 180ms ease-out both;
}

@keyframes bubble-enter {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.chat-markdown {
  min-width: 0;
  max-width: 100%;
  overflow-wrap: anywhere;
  word-break: break-word;
}

.chat-markdown :deep(pre) {
  max-width: 100%;
  overflow-x: auto;
}

.chat-markdown :deep(p) {
  margin: 0 0 0.875rem;
  font-size: calc(0.9375rem * var(--font-scale, 1));
  line-height: 1.7;
}

.chat-markdown :deep(p:last-child) {
  margin-bottom: 0;
}

.chat-markdown :deep(ul) {
  margin: 0.5rem 0 0.75rem 1.25rem;
  list-style: disc;
}

.chat-markdown :deep(ol) {
  margin: 0.5rem 0 0.75rem 1.25rem;
  list-style: decimal;
}

.chat-markdown :deep(li) {
  margin: 0.3rem 0;
  font-size: calc(0.9375rem * var(--font-scale, 1));
  line-height: 1.65;
}

.chat-markdown :deep(strong) {
  font-weight: 600;
  color: var(--text-primary);
}

.chat-markdown :deep(em) {
  font-style: italic;
}

.chat-markdown :deep(a) {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.chat-markdown :deep(a:hover) {
  opacity: 0.85;
}

.chat-markdown :deep(code) {
  border-radius: 0.375rem;
  background: var(--bg-surface-elevated);
  padding: 0.1rem 0.35rem;
  font-size: 0.9em;
}

.chat-markdown :deep(hr) {
  margin: 1rem 0;
  border: 0;
  border-top: 1px solid var(--border-subtle);
}

.chat-markdown :deep(h1),
.chat-markdown :deep(h2),
.chat-markdown :deep(h3) {
  margin: 0.75rem 0 0.5rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.chat-markdown :deep(h1) {
  font-size: calc(1.125rem * var(--font-scale, 1));
}

.chat-markdown :deep(h2) {
  font-size: calc(1rem * var(--font-scale, 1));
}

.chat-markdown :deep(h3) {
  font-size: calc(0.9375rem * var(--font-scale, 1));
}

/* Loading state */
/* Nova animação de carregamento — Estilo Profissional/Marca */
.loading-brand-wrapper {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.loading-brand-ring {
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--accent);
  border-top-color: transparent;
  border-right-color: transparent;
  animation: brand-spin 0.8s cubic-bezier(0.4, 0, 0.2, 1) infinite;
  opacity: 0.8;
}

@keyframes brand-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.chat-loading-container {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.chat-loading-status {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-indicator {
  display: flex;
  gap: 3px;
}

.status-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background-color: var(--accent);
  opacity: 0.4;
  animation: pulse-dot 1.2s ease-in-out infinite;
}

.delay-100 { animation-delay: 0.2s; }
.delay-200 { animation-delay: 0.4s; }

@keyframes pulse-dot {
  0%, 100% { opacity: 0.4; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.2); }
}

.status-text {
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 0.01em;
  text-transform: uppercase;
  font-family: var(--font-mono);
}

.skeleton-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.skeleton-line {
  height: 11px;
  border-radius: 4px;
  background: var(--bg-surface-elevated);
  position: relative;
  overflow: hidden;
}

.skeleton-line::after {
  content: "";
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.15),
    transparent
  );
  animation: shimmer 1.8s infinite;
}

.dark .skeleton-line::after {
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.04),
    transparent
  );
}

@keyframes shimmer {
  100% { transform: translateX(100%); }
}

@media (prefers-reduced-motion: reduce) {
  .bubble-enter,
  .loading-brand-ring,
  .status-dot,
  .skeleton-line::after {
    animation: none;
  }
}
</style>

<style scoped>
.custom-scrollbar::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}

.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: rgba(155, 155, 155, 0.2);
  border-radius: 10px;
}

.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: rgba(155, 155, 155, 0.4);
}

.dark .custom-scrollbar::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
}

.dark .custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.2);
}

.custom-scrollbar::-webkit-scrollbar-corner {
  background: transparent;
}
</style>
