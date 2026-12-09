<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Download,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Loader2,
  Search,
  X,
} from 'lucide-vue-next'
import { call } from '@/common/api/core'
import { exportarTabela } from '@/common/api/export'
import { isTimeKey } from '@/common/utils/chartKeys'
import type { ExportFormat } from '@/common/utils/exportData'
import AppSelect, { type AppSelectOption } from '@/common/components/AppSelect.vue'
import { useToast } from '@/common/composables/useToast'
import type { InicioListaData, InicioListaEntidade } from '../types'
import { formatBrl, formatDomainLabel, formatInt } from '../utils/chartOptions'

export interface EntityOption {
  key: InicioListaEntidade
  label: string
  searchPlaceholder: string
}

const props = defineProps<{
  title: string
  subtitle?: string
  entities: EntityOption[]
  filterParams: Record<string, string | number | null | undefined>
  reloadSeq?: number
}>()

const { toast, showToast } = useToast()

const selectedEntity = ref<InicioListaEntidade>(props.entities[0]?.key ?? 'projetos')
const searchInput = ref('')
const debouncedSearch = ref('')
const page = ref(1)
const pageSize = ref<10 | 20 | 50>(10)

const data = ref<InicioListaData | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const exporting = ref(false)
const exportMenuOpen = ref(false)

let abortController: AbortController | null = null
let debounceTimer: ReturnType<typeof setTimeout> | null = null

const currentEntityMeta = computed(
  () => props.entities.find((e) => e.key === selectedEntity.value) ?? props.entities[0],
)

const totalPages = computed(() => {
  const total = data.value?.total ?? 0
  return Math.max(1, Math.ceil(total / pageSize.value))
})

const pageSizeOptions: AppSelectOption[] = [
  { value: 10, label: '10 por página' },
  { value: 20, label: '20 por página' },
  { value: 50, label: '50 por página' },
]

function buildParams(extra: Record<string, unknown> = {}) {
  return {
    entidade: selectedEntity.value,
    ...props.filterParams,
    busca: debouncedSearch.value,
    page: page.value,
    page_size: pageSize.value,
    ...extra,
  }
}

async function fetchLista() {
  abortController?.abort()
  abortController = new AbortController()
  const signal = abortController.signal
  loading.value = true
  error.value = null
  try {
    data.value = await call<InicioListaData>('inicio.lista', buildParams(), { signal })
  } catch (err) {
    const e = err as { name?: string; code?: string; message?: string } | null
    if (
      signal.aborted ||
      e?.name === 'AbortError' ||
      e?.name === 'CanceledError' ||
      e?.code === 'ERR_CANCELED' ||
      e?.message === 'canceled'
    ) {
      return
    }
    error.value = err instanceof Error ? err.message : 'Não foi possível carregar os registros.'
  } finally {
    if (!signal.aborted) {
      loading.value = false
    }
  }
}

watch(searchInput, (val) => {
  if (debounceTimer) clearTimeout(debounceTimer)
  if (val.trim() === debouncedSearch.value) return
  debounceTimer = setTimeout(() => {
    debouncedSearch.value = val.trim()
    page.value = 1
  }, 280)
})

watch(
  () => [
    selectedEntity.value,
    JSON.stringify(props.filterParams),
    props.reloadSeq ?? 0,
    debouncedSearch.value,
    page.value,
    pageSize.value,
  ] as const,
  (next, prev) => {
    const scopeChanged =
      prev !== undefined &&
      (next[0] !== prev[0] || next[1] !== prev[1] || next[2] !== prev[2])
    if (scopeChanged && page.value !== 1) {
      page.value = 1
      return
    }
    void fetchLista()
  },
  { immediate: true },
)

function selectEntity(key: InicioListaEntidade) {
  if (selectedEntity.value === key) return
  if (debounceTimer) clearTimeout(debounceTimer)
  selectedEntity.value = key
  searchInput.value = ''
  debouncedSearch.value = ''
  page.value = 1
}

function clearSearch() {
  if (debounceTimer) clearTimeout(debounceTimer)
  searchInput.value = ''
  debouncedSearch.value = ''
  page.value = 1
}

function formatCell(key: string, value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  const fmt = data.value?.field_formats?.[key]
  if (fmt === 'text' || isTimeKey(key)) return String(value)
  if (fmt === 'currency') return formatBrl(Number(value))
  if (fmt === 'integer') return formatInt(Number(value))
  return formatDomainLabel(value)
}

async function handleExport(format: ExportFormat) {
  exportMenuOpen.value = false
  if (exporting.value || !data.value || data.value.total === 0) return
  exporting.value = true
  try {
    const exported = await call<InicioListaData>('inicio.lista', buildParams({ export: true }))
    if (!exported.rows.length) {
      showToast('Não há registros para exportar neste filtro.', 'error')
      return
    }
    const colLabelByKey = new Map(exported.columns.map((c) => [c.key, c.label]))
    const labeledRows = exported.rows.map((row) => {
      const out: Record<string, unknown> = {}
      for (const col of exported.columns) {
        const label = colLabelByKey.get(col.key) || col.key
        const raw = row[col.key]
        out[label] =
          col.key === 'link_lattes' || exported.field_formats?.[col.key] || isTimeKey(col.key)
            ? raw
            : formatDomainLabel(raw)
      }
      return out
    })
    const labeledFormats: Record<string, string> = {}
    for (const [key, fmt] of Object.entries(exported.field_formats || {})) {
      const label = colLabelByKey.get(key)
      if (label) labeledFormats[label] = isTimeKey(key) ? 'text' : fmt
    }
    for (const col of exported.columns) {
      if (isTimeKey(col.key) && !labeledFormats[col.label]) {
        labeledFormats[col.label] = 'text'
      }
    }

    const res = await exportarTabela(labeledRows, format, {
      fieldFormats: labeledFormats,
      label: `inicio_${selectedEntity.value}`,
      sheetName: currentEntityMeta.value?.label.slice(0, 31) || 'Dados',
    })
    if (res.cancelado) return

    const avisoTrunc = exported.truncated
      ? ` (limitado às primeiras ${formatInt(exported.export_limit)} linhas)`
      : ''
    showToast(`Arquivo ${res.nome} exportado com sucesso${avisoTrunc}.`, 'success')
  } catch (err) {
    showToast(err instanceof Error ? err.message : 'Falha ao exportar tabela.', 'error')
  } finally {
    exporting.value = false
  }
}

function handleDocumentClick(ev: MouseEvent) {
  const target = ev.target as HTMLElement | null
  if (!target?.closest('[data-export-dropdown]')) {
    exportMenuOpen.value = false
  }
}

onMounted(() => {
  if (typeof document !== 'undefined') {
    document.addEventListener('click', handleDocumentClick)
  }
})

onBeforeUnmount(() => {
  abortController?.abort()
  if (debounceTimer) clearTimeout(debounceTimer)
  if (typeof document !== 'undefined') {
    document.removeEventListener('click', handleDocumentClick)
  }
})
</script>

<template>
  <section
    aria-label="Diretório pesquisável de registros"
    class="rounded-xl border border-border-subtle bg-surface p-5 shadow-premium"
  >
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h3 class="text-base font-semibold text-text-primary">{{ title }}</h3>
        <p v-if="subtitle" class="mt-0.5 text-xs text-text-secondary">{{ subtitle }}</p>
      </div>

      <!-- Botão Exportar CSV / Excel -->
      <div class="relative" data-export-dropdown>
        <button
          type="button"
          data-testid="inicio-exportar-btn"
          :disabled="exporting || loading || !data || data.total === 0"
          :aria-expanded="exportMenuOpen"
          aria-haspopup="menu"
          class="inline-flex items-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-3 py-1.5 text-xs font-semibold text-text-primary transition-colors hover:border-[var(--brand-primary)]/40 disabled:cursor-not-allowed disabled:opacity-50"
          @click.stop="exportMenuOpen = !exportMenuOpen"
        >
          <Loader2 v-if="exporting" class="h-3.5 w-3.5 animate-spin" />
          <Download v-else class="h-3.5 w-3.5 text-accent" />
          <span>Exportar</span>
          <ChevronDown class="h-3.5 w-3.5 opacity-70" />
        </button>

        <div
          v-if="exportMenuOpen"
          role="menu"
          class="absolute right-0 z-30 mt-1.5 w-48 rounded-lg border border-border-subtle bg-surface p-1 shadow-lg"
        >
          <button
            type="button"
            role="menuitem"
            data-testid="inicio-exportar-csv"
            class="flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-xs font-medium text-text-primary transition-colors hover:bg-surface-elevated"
            @click="handleExport('csv')"
          >
            <FileText class="h-4 w-4 text-text-secondary" />
            Exportar CSV (.csv)
          </button>
          <button
            type="button"
            role="menuitem"
            data-testid="inicio-exportar-xlsx"
            class="flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-xs font-medium text-text-primary transition-colors hover:bg-surface-elevated"
            @click="handleExport('xlsx')"
          >
            <FileSpreadsheet class="h-4 w-4 text-accent" />
            Exportar Excel (.xlsx)
          </button>
        </div>
      </div>
    </div>

    <!-- Seletor de entidade -->
    <div
      role="tablist"
      aria-label="Recortes da tabela"
      class="mt-4 flex flex-wrap gap-1.5"
    >
      <button
        v-for="ent in entities"
        :key="ent.key"
        type="button"
        role="tab"
        :aria-selected="selectedEntity === ent.key"
        :data-testid="`inicio-entidade-${ent.key}`"
        :class="[
          'rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors',
          selectedEntity === ent.key
            ? 'border-accent bg-accent-light text-accent'
            : 'border-border-subtle bg-surface-elevated/50 text-text-secondary hover:bg-surface-elevated hover:text-text-primary',
        ]"
        @click="selectEntity(ent.key)"
      >
        {{ ent.label }}
      </button>
    </div>

    <!-- Busca local + contagem + tamanho da página -->
    <div class="mt-4 flex flex-wrap items-center gap-3">
      <div class="relative min-w-[240px] flex-1">
        <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary" />
        <input
          v-model="searchInput"
          type="text"
          data-testid="inicio-busca-tabela"
          :aria-label="currentEntityMeta?.searchPlaceholder || 'Buscar registros'"
          :placeholder="currentEntityMeta?.searchPlaceholder || 'Buscar…'"
          class="w-full rounded-lg border border-border-subtle bg-surface-elevated/50 py-2 pl-9 pr-8 text-sm text-text-primary placeholder:text-text-secondary/70 focus:border-[var(--brand-primary)] focus:outline-none"
        />
        <button
          v-if="searchInput"
          type="button"
          aria-label="Limpar busca"
          class="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-text-secondary hover:text-text-primary"
          @click="clearSearch"
        >
          <X class="h-3.5 w-3.5" />
        </button>
      </div>

      <div class="w-[155px]">
        <AppSelect
          id="inicio-page-size"
          aria-label="Registros por página"
          size="compact"
          :model-value="pageSize"
          :options="pageSizeOptions"
          @update:model-value="(v) => { pageSize = (Number(v) as 10 | 20 | 50) || 10; page = 1 }"
        />
      </div>

      <span class="text-xs font-medium text-text-secondary" data-testid="inicio-tabela-total">
        {{ formatInt(data?.total ?? 0) }} registro(s)
      </span>
    </div>

    <!-- Estado de erro -->
    <div
      v-if="error"
      role="alert"
      class="mt-4 flex items-center justify-between gap-3 rounded-lg border border-red-300/70 bg-red-50/70 px-4 py-3 text-xs text-red-900 dark:border-red-500/40 dark:bg-red-950/35 dark:text-red-200"
    >
      <span>{{ error }}</span>
      <button
        type="button"
        class="rounded-md border border-current/25 px-2.5 py-1 font-semibold hover:bg-black/5 dark:hover:bg-white/10"
        @click="fetchLista"
      >
        Tentar novamente
      </button>
    </div>

    <!-- Tabela -->
    <div v-else class="mt-4 overflow-x-auto rounded-lg border border-border-subtle">
      <table class="min-w-full divide-y divide-border-subtle text-left text-xs">
        <thead class="bg-surface-elevated/70 text-[11px] font-semibold uppercase tracking-[0.04em] text-text-secondary">
          <tr>
            <th
              v-for="col in data?.columns ?? []"
              :key="col.key"
              scope="col"
              class="whitespace-nowrap px-3.5 py-2.5"
            >
              {{ col.label }}
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-border-subtle bg-surface">
          <tr v-if="loading && !(data?.rows?.length)">
            <td :colspan="Math.max(1, data?.columns?.length ?? 1)" class="px-4 py-8 text-center text-text-secondary">
              Carregando registros…
            </td>
          </tr>
          <tr v-else-if="!(data?.rows?.length)">
            <td :colspan="Math.max(1, data?.columns?.length ?? 1)" class="px-4 py-8 text-center text-text-secondary">
              Nenhum registro encontrado para os filtros atuais.
            </td>
          </tr>
          <tr
            v-for="(row, rowIdx) in data?.rows ?? []"
            :key="rowIdx"
            class="transition-colors hover:bg-surface-elevated/40"
          >
            <td
              v-for="col in data?.columns ?? []"
              :key="col.key"
              class="max-w-[280px] px-3.5 py-2.5 align-top text-text-primary"
            >
              <template v-if="col.key === 'link_lattes'">
                <a
                  v-if="row[col.key]"
                  :href="String(row[col.key])"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 font-medium text-accent underline-offset-2 hover:underline"
                >
                  Abrir Lattes
                  <ExternalLink class="h-3 w-3" />
                </a>
                <span v-else class="text-text-secondary">—</span>
              </template>
              <template v-else-if="col.key === 'status_relatorio'">
                <span
                  :class="[
                    'inline-flex rounded-full border px-2 py-0.5 text-[11px] font-semibold',
                    row[col.key] === 'Aprovado'
                      ? 'border-accent/30 bg-accent-light text-accent'
                      : 'border-border-standard bg-surface-elevated text-text-secondary',
                  ]"
                >
                  {{ row[col.key] }}
                </span>
              </template>
              <span v-else class="block break-words">
                {{ formatCell(col.key, row[col.key]) }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Paginação -->
    <div
      v-if="(data?.total ?? 0) > 0"
      class="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-text-secondary"
    >
      <span>
        Página <strong class="text-text-primary">{{ page }}</strong> de
        <strong class="text-text-primary">{{ totalPages }}</strong>
      </span>
      <div class="flex items-center gap-2">
        <button
          type="button"
          :disabled="page <= 1 || loading"
          class="inline-flex items-center gap-1 rounded-lg border border-border-subtle px-2.5 py-1.5 font-medium text-text-primary transition-colors hover:bg-surface-elevated disabled:cursor-not-allowed disabled:opacity-45"
          @click="page = Math.max(1, page - 1)"
        >
          <ChevronLeft class="h-3.5 w-3.5" />
          Anterior
        </button>
        <button
          type="button"
          :disabled="page >= totalPages || loading"
          class="inline-flex items-center gap-1 rounded-lg border border-border-subtle px-2.5 py-1.5 font-medium text-text-primary transition-colors hover:bg-surface-elevated disabled:cursor-not-allowed disabled:opacity-45"
          @click="page = Math.min(totalPages, page + 1)"
        >
          Próxima
          <ChevronRight class="h-3.5 w-3.5" />
        </button>
      </div>
    </div>

    <!-- Toast de feedback (exportação) -->
    <div
      v-if="toast"
      role="status"
      aria-live="polite"
      :class="[
        'fixed bottom-5 right-5 z-50 rounded-lg border px-4 py-2.5 text-xs font-medium shadow-lg',
        toast.type === 'error'
          ? 'border-red-300 bg-red-50 text-red-900 dark:border-red-500/40 dark:bg-red-950 dark:text-red-100'
          : 'border-accent/30 bg-surface text-text-primary shadow-elevated',
      ]"
    >
      {{ toast.message }}
    </div>
  </section>
</template>
