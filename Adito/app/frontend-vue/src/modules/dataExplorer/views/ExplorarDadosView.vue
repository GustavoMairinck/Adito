<script setup lang="ts">
import { computed, nextTick, onActivated, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { AlertCircle, BarChart2, Check, Eye, ChevronLeft, ChevronRight, Code2, Database, Loader2, Pencil, Plus, RefreshCw, Search, Table2, X } from 'lucide-vue-next'
import { CoreError, call } from '@/common/api/core'
import { isIdKey } from '@/common/utils/chartKeys'
import { useContextos } from '@/common/composables/useContextos'
import ChartBuilder from '../components/ChartBuilder.vue'
import DataTable from '../components/DataTable.vue'
import ExplorerSelect from '../components/ExplorerSelect.vue'
import SqlConsole from '../components/SqlConsole.vue'
import type { DataRelation, ExplorerResult } from '../types'
import { columnLabel, viewLabel } from '../utils/friendlyNames'
import { consumePendingExplorerChartConfig, consumePendingExplorerSql } from '../utils/chartBuilderStorage'

// Nome usado pelo KeepAlive do MainLayout.
defineOptions({ name: 'ExplorarDadosView' })

const { contextos, selectedId, loadContextos, select } = useContextos()
const ready = ref(false)
const catalog = ref<DataRelation[]>([])
const links = ref<string[][]>([])
const catalogLoading = ref(true)
const catalogError = ref('')
const rowsError = ref('')
const loading = ref(false)
const tableName = ref('')
const search = ref('')
const sort = ref('')
const direction = ref<'asc' | 'desc'>('asc')
const page = ref(1)
const pageSize = ref('25')
const mode = ref<'table' | 'chart' | 'sql'>('table')
const shownColumns = ref<string[]>([])
const result = ref<ExplorerResult | null>(null)
// Abas como num navegador, dentro da tela Consulta SQL: abrem e fecham.
const sqlTabs = ref<Array<{ id: string; label: string; initialSql?: string; autoRun?: boolean }>>([])
const chartBuilderRef = ref<InstanceType<typeof ChartBuilder> | null>(null)
const activeTab = ref('')
const editingTab = ref('')
const editingName = ref('')
const vFocus = { mounted: (el: HTMLInputElement) => { el.focus(); el.select() } }
let catalogController: AbortController | undefined
let rowsController: AbortController | undefined
let timer: ReturnType<typeof setTimeout> | undefined
let disposed = false
// Quando o backend ajusta a página pedida, a mudança de `page` não deve refazer a mesma consulta.
let pageSyncedFromServer = false

const kindLabels = { fact: 'Fato', dimension: 'Dimensão', entity: 'Entidade' }
const tableLabel = (table: DataRelation) => viewLabel(table.name, table.label)
const currentTable = computed(() => catalog.value.find(table => table.name === tableName.value))
// IDs internos não aparecem na Tabela; uma tabela só de IDs mostra tudo.
const tableColumns = computed(() => {
  const columns = currentTable.value?.columns ?? []
  return columns.some(column => !isIdKey(column.name)) ? columns.filter(column => !isIdKey(column.name)) : columns
})
const visibleColumns = computed(() => tableColumns.value
  .filter(column => shownColumns.value.includes(column.name))
  .map(column => ({ ...column, label: columnLabel(column.name) })))
const pages = computed(() => Math.max(1, Math.ceil((result.value?.total ?? 0) / Number(pageSize.value))))
const firstRecord = computed(() => result.value?.total ? (result.value.page - 1) * result.value.page_size + 1 : 0)
const lastRecord = computed(() => firstRecord.value + (result.value?.rows.length ?? 0) - (firstRecord.value ? 1 : 0))
const contextOptions = computed(() => contextos.value.map(context => ({ value: context.id, label: context.name })))
const tableOptions = computed(() => catalog.value.map(table => ({
  value: table.name,
  label: tableLabel(table),
  description: table.available ? `${kindLabels[table.kind]} · ${table.columns.filter(column => !isIdKey(column.name)).length || table.columns.length} colunas` : 'Indisponível',
  disabled: !table.available
})))
const pageSizeOptions = ['25', '50', '100'].map(value => ({ value, label: value }))
const tabClass = (active: boolean) => [
  'group flex shrink-0 items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors',
  active ? 'bg-surface font-medium text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary'
]

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof CoreError && typeof error.data?.detail === 'string') return error.data.detail
  return fallback
}

function addSqlTab(options?: { label?: string; initialSql?: string; autoRun?: boolean }) {
  // Menor número livre: fechar a Consulta 1 e abrir outra traz a Consulta 1 de volta.
  let number = 1
  while (sqlTabs.value.some(tab => tab.id === `sql-${number}`)) number++
  const id = `sql-${number}`
  sqlTabs.value = [
    ...sqlTabs.value,
    {
      id,
      label: options?.label?.trim() || `Consulta ${number}`,
      initialSql: options?.initialSql,
      autoRun: options?.autoRun
    }
  ]
  mode.value = 'sql'
  activeTab.value = id
}

function consumeIncomingNavigation() {
  const pendingChart = consumePendingExplorerChartConfig()
  if (pendingChart) {
    mode.value = 'chart'
    void nextTick(() => {
      chartBuilderRef.value?.loadSavedConfig(pendingChart.config, {
        widgetId: pendingChart.widgetId,
        title: pendingChart.title,
      })
    })
    return
  }

  const pendingSql = consumePendingExplorerSql()
  if (pendingSql?.sql?.trim()) {
    const label = pendingSql.title?.trim() ? pendingSql.title.trim().slice(0, 40) : undefined
    addSqlTab({ label, initialSql: pendingSql.sql.trim(), autoRun: true })
    return
  }

  const state = window.history.state as { initialSql?: unknown; initialTitle?: unknown } | null
  const initialSql = typeof state?.initialSql === 'string' ? state.initialSql.trim() : ''
  if (!initialSql) return
  const initialTitle = typeof state?.initialTitle === 'string' && state.initialTitle.trim()
    ? state.initialTitle.trim().slice(0, 40)
    : undefined
  addSqlTab({ label: initialTitle, initialSql, autoRun: true })
  const { initialSql: _s, initialTitle: _t, ...rest } = state ?? {}
  window.history.replaceState(rest, '')
}

// A tela Consulta SQL nunca abre vazia: sem aba, já abre a primeira.
function openSql() {
  mode.value = 'sql'
  if (!sqlTabs.value.length) addSqlTab()
}

function startRename(tab: { id: string; label: string }) {
  editingName.value = tab.label
  editingTab.value = tab.id
}

function saveRename() {
  const tab = sqlTabs.value.find(item => item.id === editingTab.value)
  const name = editingName.value.trim()
  if (tab && name) tab.label = name
  editingTab.value = ''
}

function closeSqlTab(id: string) {
  const index = sqlTabs.value.findIndex(tab => tab.id === id)
  sqlTabs.value = sqlTabs.value.filter(tab => tab.id !== id)
  if (activeTab.value === id) activeTab.value = sqlTabs.value[Math.max(0, index - 1)]?.id ?? ''
  // Fechar a última consulta volta para a tabela.
  if (!sqlTabs.value.length) mode.value = 'table'
}

async function fetchCatalog() {
  catalogController?.abort()
  rowsController?.abort()
  const controller = new AbortController()
  catalogController = controller
  // Recarregar não troca a tabela escolhida; só cai na primeira se ela sumiu.
  const previous = tableName.value
  catalog.value = []
  tableName.value = ''
  catalogError.value = ''
  catalogLoading.value = true
  try {
    if (!selectedId.value) return
    const data = await call<{ tables: DataRelation[]; links?: string[][] }>('explorer.tables', {
      contexto_id: selectedId.value
    }, { signal: controller.signal })
    if (controller.signal.aborted) return
    catalog.value = data.tables
    links.value = data.links ?? []
    tableName.value = (data.tables.find(table => table.available && table.name === previous) ?? data.tables.find(table => table.available))?.name ?? ''
  } catch (error) {
    if (!controller.signal.aborted) catalogError.value = errorMessage(error, 'Não foi possível carregar as tabelas. Verifique o núcleo local do Adito.')
  } finally {
    if (!controller.signal.aborted) catalogLoading.value = false
  }
}

async function initialize() {
  catalogLoading.value = true
  catalogError.value = ''
  try {
    const wasReady = ready.value
    const previousId = selectedId.value
    await loadContextos()
    if (disposed) return
    // Se o contexto mudou com a tela pronta, o watch de `selectedId` já recarregou o catálogo.
    if (wasReady && selectedId.value !== previousId) return
    ready.value = true
    await fetchCatalog()
  } catch (error) {
    catalogError.value = errorMessage(error, 'Não foi possível carregar os dados. Verifique o núcleo local do Adito.')
    catalogLoading.value = false
  }
}

async function fetchRows() {
  if (!selectedId.value || !currentTable.value?.available) return
  const controller = new AbortController()
  rowsController = controller
  loading.value = true
  rowsError.value = ''
  try {
    const data = await call<ExplorerResult>('explorer.rows', {
      contexto_id: selectedId.value, table: tableName.value, search: search.value,
      sort: sort.value, direction: direction.value, page: page.value, page_size: Number(pageSize.value)
    }, { signal: controller.signal })
    if (!controller.signal.aborted) {
      result.value = data
      if (data.page !== page.value) {
        pageSyncedFromServer = true
        page.value = data.page
      }
    }
  } catch (error) {
    if (!controller.signal.aborted) rowsError.value = errorMessage(error, 'Não foi possível consultar os registros. Tente novamente.')
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}

// Mantém o resultado anterior na tela enquanto a nova consulta roda, para a tabela não piscar.
function scheduleRows(delay = 0) {
  clearTimeout(timer)
  rowsController?.abort()
  rowsError.value = ''
  loading.value = !!currentTable.value?.available
  if (loading.value) timer = setTimeout(fetchRows, delay)
}

function toggleColumn(name: string) {
  shownColumns.value = shownColumns.value.includes(name)
    ? shownColumns.value.filter(column => column !== name)
    : [...shownColumns.value, name]
}

// Crescente, decrescente e de volta à ordem padrão (a de quando a tabela abre, sem seta).
function changeSort(column: string) {
  if (sort.value === column && direction.value === 'desc') {
    sort.value = ''
    direction.value = 'asc'
    return
  }
  direction.value = sort.value === column ? 'desc' : 'asc'
  sort.value = column
}

watch(selectedId, () => { if (ready.value) void fetchCatalog() }, { flush: 'sync' })
watch(currentTable, () => {
  result.value = null
  search.value = ''
  sort.value = ''
  direction.value = 'asc'
  shownColumns.value = tableColumns.value.map(column => column.name)
  page.value = 1
})
watch([search, sort, direction, pageSize], () => { page.value = 1 })
watch([tableName, search, sort, direction, page, pageSize], (now, before) => {
  if (pageSyncedFromServer) {
    pageSyncedFromServer = false
    return
  }
  // Só a digitação espera; clique em página, ordenação ou coluna consulta na hora.
  scheduleRows(now[1] !== before[1] ? 250 : 0)
}, { flush: 'post' })

onMounted(async () => {
  await initialize()
  consumeIncomingNavigation()
})
onActivated(() => {
  if (ready.value) consumeIncomingNavigation()
})
onBeforeUnmount(() => {
  disposed = true
  clearTimeout(timer)
  catalogController?.abort()
  rowsController?.abort()
})
</script>

<template>
  <!-- A página não rola: só o conteúdo da aba (ver `lockMainScroll` no MainLayout). -->
  <div class="flex h-full flex-col bg-primary p-4 md:p-8">
    <div class="mx-auto flex min-h-0 w-full max-w-[1600px] flex-1 flex-col gap-6">
      <header class="flex flex-wrap items-end justify-between gap-5">
        <div>
          <h1 class="text-3xl font-semibold text-primary">
            Explorar dados
          </h1>
          <p class="mt-2 max-w-2xl text-sm text-text-secondary">
            Consulte as tabelas de pesquisa e extensão do Ifes ou escreva sua própria consulta SQL.
          </p>
        </div>
        <div class="flex w-full flex-wrap items-end gap-2 sm:w-auto">
          <div v-if="contextos.length > 1" class="min-w-0 flex-1 sm:w-56">
            <label id="explorer-context-label" class="eyebrow mb-1.5 block px-0.5">Base de dados</label>
            <ExplorerSelect
              id="explorer-context"
              labelled-by="explorer-context-label"
              :model-value="selectedId ?? ''"
              :options="contextOptions"
              placeholder="Selecione uma base"
              @update:model-value="select($event || null)"
            />
          </div>
          <button
            type="button"
            class="inline-flex h-9 shrink-0 cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3.5 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] disabled:opacity-50"
            title="Recarregar tabelas e registros da base"
            :disabled="catalogLoading"
            @click="initialize"
          >
            <RefreshCw :size="15" :class="{ 'animate-spin': catalogLoading }" aria-hidden="true" />
            Atualizar dados
          </button>
        </div>
      </header>

      <div v-if="catalogError" role="alert" class="rounded-xl border border-red-300 bg-surface p-5 text-sm text-error">
        <AlertCircle :size="18" class="mb-2" aria-hidden="true" />
        <p>
          {{ catalogError }}
        </p>
        <button class="btn-secondary mt-3" @click="initialize">
          Tentar novamente
        </button>
      </div>
      <div
        v-else-if="catalogLoading"
        role="status"
        class="flex items-center gap-3 rounded-xl border border-border-subtle bg-surface p-8 text-sm text-text-secondary"
      >
        <Loader2 :size="20" class="animate-spin" aria-hidden="true" />
        Carregando tabelas…
      </div>
      <div v-else-if="!selectedId" class="rounded-xl border border-border-subtle bg-surface p-8">
        <Database :size="32" class="mb-4 text-accent" aria-hidden="true" />
        <h2 class="text-lg">
          {{ contextos.length ? 'Selecione uma base para consultar os dados' : 'Nenhuma base de dados carregada' }}
        </h2>
        <p class="mt-2 text-sm text-text-secondary">
          {{ contextos.length ? 'Escolha a base no seletor acima.' : 'Carregue os dados em Configurações para disponibilizar as tabelas.' }}
        </p>
        <RouterLink v-if="!contextos.length" to="/configuracoes?aba=contextos" class="btn-primary mt-5 inline-block">
          Abrir Configurações
        </RouterLink>
      </div>

      <template v-else>
        <!-- Tabela, Gráfico e Consulta SQL numa barra só; seletor de tabela ao lado quando aplicável. -->
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex shrink-0 gap-1 rounded-lg bg-surface-elevated p-1" role="group" aria-label="Visualização dos dados">
            <button :aria-pressed="mode === 'table'" :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', mode === 'table' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']" @click="mode = 'table'">
              <Table2 :size="15" aria-hidden="true" />
              Tabela
            </button>
            <button :aria-pressed="mode === 'chart'" :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', mode === 'chart' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']" @click="mode = 'chart'">
              <BarChart2 :size="15" aria-hidden="true" />
              Gráfico
            </button>
            <button :aria-pressed="mode === 'sql'" :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', mode === 'sql' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']" title="Escreva sua própria consulta SQL" @click="openSql">
              <Code2 :size="15" aria-hidden="true" />
              Consulta SQL
            </button>
          </div>
          <div v-if="catalog.length && mode !== 'chart'" class="flex min-w-0 flex-1 items-center justify-end gap-2 sm:flex-initial">
            <label id="explorer-table-label" class="eyebrow shrink-0">Tabela</label>
            <div class="min-w-0 flex-1 sm:w-72">
              <ExplorerSelect
                id="explorer-table"
                v-model="tableName"
                labelled-by="explorer-table-label"
                :options="tableOptions"
                placeholder="Selecione uma tabela"
              />
            </div>
          </div>
        </div>

        <div class="min-h-0 flex-1 overflow-y-auto overscroll-contain">
        <div v-show="mode === 'sql'" class="mb-3 flex flex-wrap items-center gap-2">
          <div class="flex min-w-0 max-w-full gap-1 overflow-x-auto rounded-lg bg-surface-elevated p-1" role="tablist" aria-label="Abas de consulta">
            <div v-for="tab in sqlTabs" :key="tab.id" role="presentation" :class="tabClass(activeTab === tab.id)">
              <div
                v-if="editingTab === tab.id"
                class="flex items-center gap-0.5 rounded-md border border-[var(--brand-primary)] bg-surface py-0.5 pl-2 pr-0.5 shadow-sm"
                @click.stop
              >
                <input
                  v-model="editingName"
                  v-focus
                  maxlength="40"
                  :aria-label="`Nome de ${tab.label}`"
                  class="w-32 bg-transparent text-sm text-text-primary focus:outline-none focus:shadow-none focus-visible:shadow-none"
                  @keydown.enter.prevent="saveRename"
                  @keydown.esc.prevent="editingTab = ''"
                  @blur="saveRename"
                />
                <button
                  type="button"
                  class="flex h-5 w-5 shrink-0 cursor-pointer items-center justify-center rounded text-[var(--brand-primary)] transition-colors hover:bg-[var(--accent-light)] dark:text-[#68d388] dark:hover:bg-[#2B7A42]/20"
                  aria-label="Confirmar nome da consulta"
                  title="Confirmar (Enter)"
                  @mousedown.prevent
                  @click="saveRename"
                >
                  <Check :size="13" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  class="flex h-5 w-5 shrink-0 cursor-pointer items-center justify-center rounded text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
                  aria-label="Cancelar edição do nome"
                  title="Cancelar (Esc)"
                  @mousedown.prevent
                  @click="editingTab = ''"
                >
                  <X :size="13" aria-hidden="true" />
                </button>
              </div>
              <button
                v-else
                :id="`tab-${tab.id}`"
                type="button"
                role="tab"
                :aria-controls="`panel-${tab.id}`"
                :aria-selected="activeTab === tab.id"
                class="flex items-center gap-2"
                title="Clique duas vezes para renomear"
                @click="activeTab = tab.id"
                @dblclick="startRename(tab)"
              >
                <Code2 :size="15" aria-hidden="true" />
                {{ tab.label }}
              </button>
              <button
                v-if="editingTab !== tab.id"
                type="button"
                class="rounded p-0.5 text-text-muted opacity-0 transition hover:bg-surface-elevated hover:text-text-primary focus-visible:opacity-100 group-hover:opacity-100"
                :aria-label="`Renomear ${tab.label}`"
                @click="startRename(tab)"
              >
                <Pencil :size="12" aria-hidden="true" />
              </button>
              <button
                v-if="editingTab !== tab.id"
                type="button"
                class="rounded p-0.5 text-text-muted opacity-60 transition hover:bg-surface-elevated hover:text-text-primary group-hover:opacity-100"
                :aria-label="`Fechar ${tab.label}`"
                @click="closeSqlTab(tab.id)"
              >
                <X :size="13" aria-hidden="true" />
              </button>
            </div>
          </div>
          <button type="button" class="btn-secondary flex shrink-0 items-center gap-1.5 px-3 py-2 text-xs" @click="addSqlTab()">
            <Plus :size="14" aria-hidden="true" />
            Nova consulta
          </button>
        </div>
        <div
          v-for="tab in sqlTabs"
          v-show="mode === 'sql' && activeTab === tab.id"
          :id="`panel-${tab.id}`"
          :key="tab.id"
          role="tabpanel"
          :aria-labelledby="`tab-${tab.id}`"
        >
          <SqlConsole
            :id="tab.id"
            :contexto-id="selectedId"
            :tables="catalog.filter(table => table.available).map(table => table.name)"
            :initial-sql="tab.initialSql"
            :auto-run="tab.autoRun"
          />
        </div>

        <div
          v-if="currentTable"
          v-show="mode !== 'sql'"
        >
          <ChartBuilder
            ref="chartBuilderRef"
            v-show="mode === 'chart'"
            :contexto-id="selectedId"
            :tables="catalog.filter(table => table.available)"
            :links="links"
          />
          <div v-show="mode === 'table'" class="grid grid-cols-1 items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
            <aside class="min-w-0 space-y-5 rounded-xl border border-border-subtle bg-surface p-4 shadow-card lg:sticky lg:top-4" aria-label="Busca e colunas">
              <div>
                <label for="explorer-search" class="eyebrow mb-1.5 block px-0.5">Buscar nos registros</label>
                <div class="relative">
                  <Search :size="16" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-text-muted" aria-hidden="true" />
                  <input
                    id="explorer-search"
                    v-model="search"
                    type="search"
                    maxlength="200"
                    placeholder="Digite um termo…"
                    class="min-h-[42px] w-full rounded-lg border border-border-subtle bg-surface py-2 pl-9 pr-3 text-sm text-text-primary shadow-card placeholder:text-text-muted transition-colors hover:border-[var(--brand-primary)]/50 focus:border-[var(--brand-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--brand-primary)]/20 dark:hover:border-[#68d388]/50 dark:focus:border-[#68d388]"
                  />
                </div>
                <p class="mt-1.5 px-0.5 text-xs text-text-muted">Procura o termo em todas as colunas.</p>
              </div>
              <!-- min-w-0: o fieldset cresce até o nome de coluna mais longo e vaza da lateral. -->
              <fieldset class="min-w-0">
                <legend class="mb-2 block w-full px-0.5">
                  <span class="eyebrow flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5">
                    <span>Colunas visíveis</span>
                    <span class="shrink-0 font-normal normal-case tracking-normal tabular-nums">{{ shownColumns.length }}/{{ tableColumns.length }}</span>
                  </span>
                </legend>
                <!-- A lista rola: sem este atalho, as marcadas lá embaixo passam despercebidas. -->
                <button
                  type="button"
                  :class="[
                    'mb-2 flex items-center gap-1 rounded-md px-2 py-1 text-xs transition-colors',
                    shownColumns.length
                      ? 'text-red-600 hover:bg-red-500/10 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300'
                      : 'text-accent hover:bg-[var(--brand-primary)]/10'
                  ]"
                  @click="shownColumns = shownColumns.length ? [] : tableColumns.map(column => column.name)"
                >
                  <component :is="shownColumns.length ? X : Eye" :size="13" aria-hidden="true" />
                  {{ shownColumns.length ? 'Desmarcar todas' : 'Marcar todas' }}
                </button>
                <div class="max-h-[50vh] space-y-0.5 overflow-y-auto overscroll-contain pr-1">
                  <label
                    v-for="column in tableColumns"
                    :key="column.name"
                    class="flex cursor-pointer items-center gap-2.5 rounded-md px-2 py-1.5 text-sm transition-colors hover:bg-[var(--conv-hover)]"
                  >
                    <input
                      type="checkbox"
                      class="peer sr-only"
                      :checked="shownColumns.includes(column.name)"
                      @change="toggleColumn(column.name)"
                    />
                    <span
                      class="flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-[5px] border border-border-subtle bg-surface-elevated transition-colors peer-checked:border-[var(--brand-primary)] peer-checked:bg-[var(--brand-primary)] peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--brand-primary)]/40 peer-disabled:opacity-60"
                      aria-hidden="true"
                    >
                      <Check v-if="shownColumns.includes(column.name)" :size="13" :stroke-width="3" class="text-white" />
                    </span>
                    <span :class="['truncate', shownColumns.includes(column.name) ? 'text-text-primary' : 'text-text-muted']" :title="`Nome no SQL: ${column.name}`">{{ columnLabel(column.name) }}</span>
                  </label>
                </div>
              </fieldset>
            </aside>

            <section class="min-w-0 overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-sm" aria-label="Consulta da tabela">
              <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle p-4">
                <p class="flex items-center gap-2 text-sm text-text-secondary" role="status" aria-live="polite">
                  <Loader2 v-if="loading" :size="14" class="animate-spin" aria-hidden="true" />
                  {{ result ? `${result.total.toLocaleString('pt-BR')} registros encontrados` : 'Consultando registros…' }}
                </p>
              </div>
              <div v-if="rowsError" role="alert" class="p-6 text-sm text-error">
                <p>
                  {{ rowsError }}
                </p>
                <button class="btn-secondary mt-3" @click="scheduleRows()">
                  Tentar novamente
                </button>
              </div>
              <div v-else-if="loading && !result" class="flex min-h-56 items-center justify-center gap-2 text-sm text-text-muted" role="status">
                <Loader2 :size="20" class="animate-spin" aria-hidden="true" />
                Carregando dados…
              </div>
              <div v-else-if="result" :aria-busy="loading" :class="['transition-opacity', loading ? 'opacity-60' : '']">
                <p v-if="!visibleColumns.length" class="py-12 text-center text-sm text-text-muted">
                  Marque ao menos uma coluna em "Colunas visíveis" para ver os registros.
                </p>
                <DataTable
                  v-else
                  :rows="result.rows"
                  :columns="visibleColumns"
                  :sort="sort"
                  :direction="direction"
                  @sort="changeSort"
                />
                <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle p-4 text-xs text-text-secondary">
                  <span>
                    {{ firstRecord.toLocaleString('pt-BR') }}
                    –
                    {{ lastRecord.toLocaleString('pt-BR') }}
                    de
                    {{ result.total.toLocaleString('pt-BR') }}
                  </span>
                  <div class="flex flex-wrap items-center gap-3">
                    <label id="explorer-page-size-label">Por página</label>
                    <ExplorerSelect
                      id="explorer-page-size"
                      v-model="pageSize"
                      labelled-by="explorer-page-size-label"
                      :options="pageSizeOptions"
                      size="sm"
                      class="w-20"
                    />
                    <span>
                      Página
                      {{ result.page }}
                      de
                      {{ pages }}
                    </span>
                    <button
                      class="rounded-md border border-border-subtle p-1.5 transition-colors hover:bg-surface-elevated disabled:opacity-35"
                      aria-label="Página anterior"
                      :disabled="page <= 1"
                      @click="page--"
                    >
                      <ChevronLeft :size="16" aria-hidden="true" />
                    </button>
                    <button
                      class="rounded-md border border-border-subtle p-1.5 transition-colors hover:bg-surface-elevated disabled:opacity-35"
                      aria-label="Próxima página"
                      :disabled="page >= pages"
                      @click="page++"
                    >
                      <ChevronRight :size="16" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </div>
            </section>
          </div>
        </div>
        <div
          v-else
          v-show="mode !== 'sql'"
          class="rounded-xl border border-border-subtle bg-surface p-8"
        >
          <Database :size="32" class="mb-4 text-accent" aria-hidden="true" />
          <h2 class="text-lg">
            Nenhuma tabela disponível nesta base
          </h2>
          <p class="mt-2 text-sm text-text-secondary">
            Esta base não tem tabela disponível para consulta. Recarregue os dados em Configurações.
          </p>
          <RouterLink to="/configuracoes?aba=contextos" class="btn-primary mt-5 inline-block">
            Abrir Configurações
          </RouterLink>
        </div>
        </div>
      </template>
    </div>
  </div>
</template>
