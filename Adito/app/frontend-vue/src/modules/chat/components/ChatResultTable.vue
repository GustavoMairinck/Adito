<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ExternalLink,
  Maximize2,
  Minimize2,
  Search,
  X,
} from 'lucide-vue-next'
import type { FieldFormat } from '@/modules/chat/types'
import { formatFieldValue } from '@/modules/chat/utils/format'
import { isTimeKey } from '@/common/utils/chartKeys'
import { columnLabel } from '@/common/utils/friendlyNames'
import { openExternalUrl } from '@/common/utils/externalUrl'
import { useFontScale } from '@/common/composables/useFontScale'

/** Tabela completa com rolagem, ordenação por coluna, expansão de células truncadas e busca local. */
const props = withDefaults(defineProps<{
  rows: Array<Record<string, any>>
  fieldFormats?: Record<string, FieldFormat | string>
  /** Página de impressão: sem rolagem, sem botões interativos e com cabeçalho repetido (ChatReportPrint). */
  print?: boolean
  /** Habilita campo de busca local quando a tabela tem mais de 10 registros. */
  enableSearch?: boolean
  /** Exibe rodapé com contagem de registros ("111 registros" ou "4 de 111 registros"). */
  showCounter?: boolean
}>(), {
  fieldFormats: () => ({}),
  print: false,
  enableSearch: false,
  showCounter: false,
})

const EXPANDABLE_MIN_CHARS = 36

const { fontScale } = useFontScale()
const sortKey = ref<string | null>(null)
const sortDirection = ref<'asc' | 'desc' | null>(null)
const searchQuery = ref('')
const expandedCells = ref<Set<string>>(new Set())
const overflowingCells = ref<Set<string>>(new Set())
const tableScrollRef = ref<HTMLElement | null>(null)
const theadRef = ref<HTMLElement | null>(null)
const theadHeight = ref(0)
let resizeObserver: ResizeObserver | null = null
let overflowRaf: number | null = null

// Identidade estável por referência de objeto de linha (não muda ao ordenar ou filtrar).
let rowIdSeq = 0
const rowIds = new WeakMap<object, number>()
function getRowId(row: Record<string, any>, fallbackIndex: number): number {
  if (!row || typeof row !== 'object') return fallbackIndex
  let id = rowIds.get(row)
  if (id === undefined) {
    id = ++rowIdSeq
    rowIds.set(row, id)
  }
  return id
}

watch(
  () => props.rows,
  () => {
    sortKey.value = null
    sortDirection.value = null
    searchQuery.value = ''
    expandedCells.value = new Set()
  },
)

const columns = computed(() => Object.keys(props.rows[0] || {}))
const isNumeric = (value: unknown) => value !== '' && value !== null && value !== undefined && Number.isFinite(Number(value))
const isEmptyValue = (value: unknown) => value === null || value === undefined || value === ''
const isUrl = (value: unknown) => typeof value === 'string' && /^https?:\/\/\S+$/i.test(value.trim())
const format = (key: string | number, value: unknown) => formatFieldValue(props.fieldFormats, key, value)
const headerLabel = (key: string) => columnLabel(key)

const isExpandableByText = (key: string, rawValue: unknown): boolean => {
  if (props.print || isEmptyValue(rawValue) || isUrl(rawValue)) return false
  const formatted = format(key, rawValue)
  return formatted.length > EXPANDABLE_MIN_CHARS || formatted.includes('\n') || (formatted.includes('; ') && formatted.length > 24)
}

const isExpandable = (row: Record<string, any>, rowIndex: number, key: string): boolean => {
  const rawValue = row[key]
  if (props.print || isEmptyValue(rawValue) || isUrl(rawValue)) return false
  const id = cellId(row, rowIndex, key)
  return expandedCells.value.has(id) || overflowingCells.value.has(id) || isExpandableByText(key, rawValue)
}

function syncTheadHeight() {
  if (props.print || !theadRef.value) return
  const rectHeight = theadRef.value.getBoundingClientRect().height
  const measured = Math.floor(rectHeight > 0 ? rectHeight : theadRef.value.offsetHeight)
  if (measured !== theadHeight.value) {
    theadHeight.value = measured
  }
}

function measureOverflow(resetFirst = false) {
  if (props.print) return
  if (resetFirst && overflowingCells.value.size > 0) {
    overflowingCells.value = new Set()
  }
  const run = () => {
    syncTheadHeight()
    const container = tableScrollRef.value
    if (!container) return
    const next = new Set(overflowingCells.value)
    let changed = false
    container.querySelectorAll<HTMLElement>('[data-cell-measure-id]').forEach((el) => {
      const id = el.dataset.cellMeasureId
      if (!id) return
      if (el.scrollWidth > el.clientWidth + 1 && !next.has(id)) {
        next.add(id)
        changed = true
      }
    })
    if (changed) {
      overflowingCells.value = next
    }
  }
  nextTick(() => {
    run()
    if (typeof window !== 'undefined' && typeof window.requestAnimationFrame === 'function') {
      if (overflowRaf !== null) window.cancelAnimationFrame(overflowRaf)
      overflowRaf = window.requestAnimationFrame(() => {
        overflowRaf = null
        run()
      })
    }
  })
}

onMounted(() => {
  measureOverflow()
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => measureOverflow(true))
    if (tableScrollRef.value) resizeObserver.observe(tableScrollRef.value)
    if (theadRef.value) resizeObserver.observe(theadRef.value)
  }
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
  if (overflowRaf !== null && typeof window !== 'undefined') {
    window.cancelAnimationFrame(overflowRaf)
    overflowRaf = null
  }
})

/**
 * Alinhamento por coluna, igual no cabeçalho e nas linhas: à direita só quantidades. Texto, data e
 * colunas de tempo (ano, mês…) ficam à esquerda, como o formatFieldValue as trata. O tipo vem do
 * primeiro valor não nulo da coluna, não só da primeira linha.
 */
const numericColumns = computed(() => {
  const result: Record<string, boolean> = {}
  for (const key of columns.value) {
    const fieldFormat = String(props.fieldFormats?.[key] || '').replace(/^FieldFormat\./, '').toLowerCase()
    const sample = props.rows.find((row) => row[key] !== null && row[key] !== undefined && row[key] !== '')?.[key]
    const quantity = ['currency', 'decimal', 'percent', 'integer'].includes(fieldFormat)
    result[key] = fieldFormat !== 'text' && fieldFormat !== 'date' && (quantity || !isTimeKey(key)) && isNumeric(sample)
  }
  return result
})

const isSortable = computed(() => !props.print && props.rows.length > 1)
const showSearchBar = computed(() => !props.print && props.enableSearch && props.rows.length > 10)

function toggleSort(column: string) {
  if (!isSortable.value) return
  if (sortKey.value !== column) {
    sortKey.value = column
    sortDirection.value = 'asc'
  } else if (sortDirection.value === 'asc') {
    sortDirection.value = 'desc'
  } else {
    sortKey.value = null
    sortDirection.value = null
  }
  expandedCells.value = new Set()
}

function clearSort() {
  sortKey.value = null
  sortDirection.value = null
  expandedCells.value = new Set()
}

function ariaSortFor(column: string): 'ascending' | 'descending' | 'none' | undefined {
  if (!isSortable.value) return undefined
  if (sortKey.value !== column || !sortDirection.value) return 'none'
  return sortDirection.value === 'asc' ? 'ascending' : 'descending'
}

function sortTooltipFor(column: string): string {
  const label = headerLabel(column)
  if (sortKey.value !== column) return `Ordenar por ${label} (crescente)`
  if (sortDirection.value === 'asc') return `Ordenado crescente · clique para decrescente`
  return `Ordenado decrescente · clique para voltar à ordem original`
}

const filteredRows = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q || !showSearchBar.value) return props.rows
  return props.rows.filter((row) =>
    columns.value.some((col) => {
      const val = row[col]
      if (isEmptyValue(val)) return false
      return String(val).toLowerCase().includes(q) || format(col, val).toLowerCase().includes(q)
    }),
  )
})

const sortedRows = computed(() => {
  const key = sortKey.value
  const dir = sortDirection.value
  if (!key || !dir) return filteredRows.value

  const factor = dir === 'asc' ? 1 : -1
  const fieldFormat = String(props.fieldFormats?.[key] || '').replace(/^FieldFormat\./, '').toLowerCase()
  const compareAsNumber = numericColumns.value[key] || ['currency', 'decimal', 'percent', 'integer'].includes(fieldFormat)

  return [...filteredRows.value].sort((a, b) => {
    const va = a[key]
    const vb = b[key]
    const aEmpty = isEmptyValue(va)
    const bEmpty = isEmptyValue(vb)
    if (aEmpty && bEmpty) return 0
    if (aEmpty) return 1
    if (bEmpty) return -1

    if (compareAsNumber || (isNumeric(va) && isNumeric(vb) && fieldFormat !== 'text' && fieldFormat !== 'date')) {
      const diff = Number(va) - Number(vb)
      if (diff !== 0) return diff * factor
    }
    return String(va).localeCompare(String(vb), 'pt-BR', { numeric: true, sensitivity: 'base' }) * factor
  })
})

const counterText = computed(() => {
  const total = props.rows.length
  const filteredTotal = sortedRows.value.length
  const isFiltered = showSearchBar.value && searchQuery.value.trim().length > 0
  if (isFiltered) {
    return `${filteredTotal} de ${total} registros`
  }
  return total === 1 ? '1 registro' : `${total} registros`
})

function cellId(row: Record<string, any>, rowIndex: number, key: string): string {
  return `${getRowId(row, rowIndex)}:${key}`
}

function isCellExpanded(row: Record<string, any>, rowIndex: number, key: string): boolean {
  return expandedCells.value.has(cellId(row, rowIndex, key))
}

function toggleCell(row: Record<string, any>, rowIndex: number, key: string) {
  if (!isExpandable(row, rowIndex, key)) return
  const id = cellId(row, rowIndex, key)
  const next = new Set(expandedCells.value)
  if (!next.delete(id)) next.add(id)
  expandedCells.value = next
}

watch(
  [sortedRows, columns, fontScale],
  () => {
    measureOverflow(true)
  },
)
</script>

<template>
  <div :class="print ? '' : 'mt-3 space-y-2'">
    <!-- Barra minimalista de busca local (apenas em tabelas com mais de 10 linhas) -->
    <div
      v-if="showSearchBar"
      class="flex flex-wrap items-center justify-between gap-2"
    >
      <div class="relative flex-1 min-w-[180px] max-w-xs">
        <Search
          class="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted"
          aria-hidden="true"
        />
        <input
          v-model="searchQuery"
          type="text"
          data-testid="chat-table-search"
          :aria-label="`Buscar nos ${rows.length} registros da tabela`"
          placeholder="Buscar na tabela..."
          class="chat-table-search-input w-full rounded-lg border border-border-subtle bg-surface/80 py-1.5 pl-8 pr-7 text-xs text-text-primary placeholder:text-text-muted dark:border-white/10"
        />
        <button
          v-if="searchQuery"
          type="button"
          aria-label="Limpar filtro da tabela"
          class="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-text-muted transition-colors hover:text-text-primary cursor-pointer"
          @click="searchQuery = ''"
        >
          <X class="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>
    </div>

    <!-- Container da tabela: altura responsiva (~10 linhas visíveis, limitada à viewport) -->
    <div
      ref="tableScrollRef"
      :style="!print && theadHeight > 0 ? { '--thead-height': `${theadHeight}px` } : undefined"
      :class="print
        ? 'report-print-table'
        : 'chat-table-scroll overflow-auto max-h-[min(70vh,27.5rem)] w-full max-w-full border border-border-subtle rounded-lg dark:border-white/[0.06]'"
    >
      <table :class="print ? 'w-full border-collapse text-[9.5pt]' : 'w-full text-sm min-w-[600px] border-collapse'">
        <thead
          ref="theadRef"
          :class="print ? '' : 'sticky top-0 z-10 bg-surface-elevated dark:bg-surface-elevated shadow-[0_1px_0_rgba(0,0,0,0.06)] dark:shadow-[0_1px_0_rgba(255,255,255,0.06)]'"
        >
          <tr :class="print ? '' : 'border-b border-border-subtle dark:border-white/[0.04]'">
            <th
              v-for="key in columns"
              :key="key"
              scope="col"
              :aria-sort="ariaSortFor(key)"
              :class="[
                print
                  ? 'report-print-th'
                  : 'text-[0.6875rem] font-semibold tracking-[0.04em] text-text-muted select-none whitespace-nowrap',
                !print && isSortable ? 'p-0' : (!print ? 'py-2.5 px-4' : ''),
                numericColumns[key] ? 'text-right' : 'text-left',
              ]"
            >
              <button
                v-if="isSortable"
                type="button"
                :data-sort-column="key"
                :class="[
                  'group flex w-full items-center gap-1.5 py-2.5 px-4 transition-colors cursor-pointer hover:bg-surface/60 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--brand-primary)]/40',
                  numericColumns[key] ? 'justify-end' : 'justify-between',
                  sortKey === key ? 'text-[var(--brand-primary)] dark:text-[#68d388]' : '',
                ]"
                :title="sortTooltipFor(key)"
                @click="toggleSort(key)"
              >
                <span>{{ headerLabel(key) }}</span>
                <ArrowUp
                  v-if="sortKey === key && sortDirection === 'asc'"
                  class="h-3.5 w-3.5 shrink-0"
                  aria-hidden="true"
                />
                <ArrowDown
                  v-else-if="sortKey === key && sortDirection === 'desc'"
                  class="h-3.5 w-3.5 shrink-0"
                  aria-hidden="true"
                />
                <ArrowUpDown
                  v-else
                  class="h-3.5 w-3.5 shrink-0 opacity-35 transition-opacity group-hover:opacity-80"
                  aria-hidden="true"
                />
              </button>
              <template v-else>{{ headerLabel(key) }}</template>
            </th>
          </tr>
        </thead>

        <tbody :class="print ? '' : 'divide-y divide-border-subtle/40 dark:divide-white/[0.04]'">
          <tr v-if="sortedRows.length === 0">
            <td :colspan="Math.max(1, columns.length)" class="px-4 py-8 text-center text-xs text-text-muted">
              Nenhum registro corresponde ao filtro "{{ searchQuery }}".
            </td>
          </tr>

          <tr
            v-for="(row, i) in sortedRows"
            :key="getRowId(row, i)"
            :class="print ? 'report-print-tr' : 'transition-colors hover:bg-accent/[0.06] dark:hover:bg-accent/[0.08]'"
          >
            <td
              v-for="key in columns"
              :key="key"
              :class="[
                print
                  ? 'report-print-td'
                  : 'py-2.5 px-4 text-sm transition-colors align-top',
                !print && isCellExpanded(row, i, key)
                  ? 'whitespace-normal break-words max-w-[30rem] min-w-[16rem] bg-[var(--brand-primary)]/[0.04]'
                  : (!print ? 'whitespace-nowrap overflow-hidden text-ellipsis max-w-[20rem]' : ''),
                numericColumns[key]
                  ? (print ? 'text-right tabular-nums' : 'text-right tabular-nums text-text-primary font-medium')
                  : (print ? 'text-left' : (isEmptyValue(row[key]) ? 'text-left text-text-muted' : 'text-left text-text-secondary')),
              ]"
              :title="print ? undefined : format(key, row[key])"
            >
              <!-- Link clicável para URLs -->
              <a
                v-if="!print && isUrl(row[key])"
                :href="String(row[key]).trim()"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-1 font-medium text-[var(--brand-primary)] hover:underline dark:text-[#68d388]"
                @click.prevent="openExternalUrl(String(row[key]), $event.currentTarget as HTMLElement)"
              >
                <span>{{ /lattes\.cnpq\.br/i.test(String(row[key])) ? 'Link do Lattes' : 'Abrir link' }}</span>
                <ExternalLink class="h-3 w-3 shrink-0" aria-hidden="true" />
              </a>

              <!-- Célula longa/truncada expansível e recolhível por clique ou teclado -->
              <button
                v-else-if="isExpandable(row, i, key)"
                type="button"
                :data-expand-cell="`${i}:${key}`"
                :aria-expanded="isCellExpanded(row, i, key)"
                :title="isCellExpanded(row, i, key) ? 'Clique para recolher' : 'Clique para ler o valor completo'"
                class="group/cell flex w-full min-w-0 items-start gap-1.5 text-left cursor-pointer transition-colors hover:text-[var(--brand-primary)] focus-visible:outline-none focus-visible:underline dark:hover:text-[#68d388]"
                @click="toggleCell(row, i, key)"
              >
                <span
                  :class="[
                    'min-w-0 flex-1',
                    isCellExpanded(row, i, key) ? 'whitespace-normal break-words leading-relaxed' : 'truncate',
                  ]"
                >
                  {{ format(key, row[key]) }}
                </span>
                <Minimize2
                  v-if="isCellExpanded(row, i, key)"
                  class="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] opacity-80 transition-opacity group-hover/cell:opacity-100 dark:text-[#68d388]"
                  aria-hidden="true"
                />
                <Maximize2
                  v-else
                  class="mt-0.5 h-3 w-3 shrink-0 text-text-muted/60 transition-colors group-hover/cell:text-[var(--brand-primary)] dark:group-hover/cell:text-[#68d388]"
                  aria-hidden="true"
                />
              </button>

              <!-- Célula padrão (mede overflow real no DOM caso a escala de fonte ou largura trunque o texto) -->
              <span
                v-else-if="!print"
                :data-cell-measure-id="cellId(row, i, key)"
                class="block truncate"
              >{{ format(key, row[key]) }}</span>
              <template v-else>{{ format(key, row[key]) }}</template>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Rodapé limpo com contador de registros e link discreto para redefinir ordenação -->
    <div
      v-if="!print && ((showCounter && rows.length > 1) || sortKey)"
      class="flex flex-wrap items-center justify-between gap-2 px-1"
    >
      <p
        v-if="showCounter && rows.length > 1"
        class="text-[0.6875rem] font-medium text-text-muted"
      >
        {{ counterText }}
      </p>
      <span v-else />

      <div
        v-if="sortKey"
        class="inline-flex items-center gap-1.5 text-[0.6875rem] text-text-muted"
      >
        <span>
          Ordenado por
          <strong class="font-medium text-text-secondary">{{ headerLabel(sortKey) }}</strong>
          {{ sortDirection === 'asc' ? '↑' : '↓' }}
        </span>
        <span aria-hidden="true">·</span>
        <button
          type="button"
          data-testid="chat-table-clear-sort"
          class="font-medium text-[var(--brand-primary)] hover:underline cursor-pointer dark:text-[#68d388]"
          @click="clearSort"
        >
          Redefinir
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Mantém a faixa do topo (incluindo o espaço lateral da scrollbar vertical) na altura real medida do thead */
.chat-table-scroll {
  background: linear-gradient(
    to bottom,
    var(--bg-surface-elevated) 0,
    var(--bg-surface-elevated) var(--thead-height, 0px),
    color-mix(in srgb, var(--bg-surface) 30%, transparent) var(--thead-height, 0px)
  );
}

.chat-table-search-input {
  outline: none;
  transition: border-color 140ms ease, background-color 140ms ease, box-shadow 140ms ease;
}

.chat-table-search-input:focus,
.chat-table-search-input:focus-visible {
  outline: none;
  border-color: color-mix(in srgb, var(--brand-primary) 55%, var(--border-subtle));
  background-color: var(--bg-surface);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--brand-primary) 12%, transparent);
}
</style>
