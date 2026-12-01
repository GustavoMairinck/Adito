<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { AlertCircle, BarChart2, Check, ChevronLeft, ChevronRight, Code2, Database, Loader2, Pencil, Plus, RefreshCw, Search, Table2, X } from 'lucide-vue-next'
import { CoreError, call } from '@/common/api/core'
import { useContextos } from '@/common/composables/useContextos'
import { isIdKey, isTimeKey } from '@/common/utils/chartKeys'
import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'
import { CHAT_CHART_TYPES, type ChatChartType } from '@/modules/chat/utils/chartType'
import DataTable from '../components/DataTable.vue'
import ExplorerSelect from '../components/ExplorerSelect.vue'
import SqlConsole from '../components/SqlConsole.vue'
import type { DataRelation, ExplorerResult } from '../types'

const { contextos, selectedId, loadContextos, select } = useContextos()
const ready = ref(false)
const catalog = ref<DataRelation[]>([])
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
const mode = ref<'table' | 'chart'>('table')
const groupBy = ref('')
const groupChartType = ref<ChatChartType>('bar')
const shownColumns = ref<string[]>([])
const result = ref<ExplorerResult | null>(null)
// Abas como num navegador: a da tabela é fixa; as de SQL abrem e fecham.
const sqlTabs = ref<Array<{ id: string; label: string }>>([])
const activeTab = ref('table')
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
// Nomes para quem não lê o nome técnico da view; sem entrada aqui, vale o `label` do núcleo.
const friendlyNames: Record<string, string> = {
  vfact_extensao_acao_resolved: 'Ações de Extensão',
  vfact_extensao_participacao_resolved: 'Participações em Extensão',
  vfact_extensao_equipe_execucao_resolved: 'Equipe de Execução da Extensão',
  vfact_projeto_pesquisa_resolved: 'Projetos de Pesquisa',
  vfact_orientacao_bolsa_resolved: 'Bolsas e Orientações',
  vfact_producao_cientifica_resolved: 'Produção Científica',
  vfact_pesquisador_curriculo_resolved: 'Currículo de Pesquisadores',
  vfact_grupo_pesquisa_membro_resolved: 'Grupos de Pesquisa'
}
const tableLabel = (table: DataRelation) => friendlyNames[table.name] ?? table.label ?? table.name
const currentTable = computed(() => catalog.value.find(table => table.name === tableName.value))
const visibleColumns = computed(() => currentTable.value?.columns.filter(column => shownColumns.value.includes(column.name)) ?? [])
const pages = computed(() => Math.max(1, Math.ceil((result.value?.total ?? 0) / Number(pageSize.value))))
const firstRecord = computed(() => result.value?.total ? (result.value.page - 1) * result.value.page_size + 1 : 0)
const lastRecord = computed(() => firstRecord.value + (result.value?.rows.length ?? 0) - (firstRecord.value ? 1 : 0))
const contextOptions = computed(() => contextos.value.map(context => ({ value: context.id, label: context.name })))
const tableOptions = computed(() => catalog.value.map(table => ({
  value: table.name,
  label: tableLabel(table),
  description: table.available ? `${kindLabels[table.kind]} · ${table.columns.length} colunas` : 'Indisponível',
  disabled: !table.available
})))
// Agrupar por identificador ou link dá uma barra por registro, sem nada a comparar.
const groupColumns = computed(() => currentTable.value?.columns.filter(column => !isIdKey(column.name) && !/url|link/i.test(column.name)) ?? [])
const groupOptions = computed(() => groupColumns.value.map(column => ({ value: column.name, label: column.name })))
const pageSizeOptions = ['25', '50', '100'].map(value => ({ value, label: value }))
const chartTypeOptions = CHAT_CHART_TYPES.map(type => ({ value: type.value, label: type.label }))
const groupChart = computed(() => {
  if (!result.value?.distribution.length) return null
  // Tempo fica em ordem cronológica; categorias seguem do maior para o menor.
  const items = isTimeKey(groupBy.value)
    ? [...result.value.distribution].sort((a, b) => String(a.value).localeCompare(String(b.value), 'pt-BR', { numeric: true }))
    : result.value.distribution
  return {
    categories: items.map(item => String(item.value ?? 'Sem valor')),
    series: [{ name: 'Registros', data: items.map(item => item.count) }]
  }
})
const tabClass = (active: boolean) => [
  'group flex shrink-0 items-center gap-2 rounded-t-lg border border-b-0 px-3.5 py-2 text-sm transition-colors',
  active
    ? 'relative -mb-px border-border-subtle bg-surface font-medium text-text-primary'
    : 'border-transparent text-text-secondary hover:bg-[var(--conv-hover)] hover:text-text-primary'
]

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof CoreError && typeof error.data?.detail === 'string') return error.data.detail
  return fallback
}

function addSqlTab() {
  // Menor número livre: fechar a Consulta 1 e abrir outra traz a Consulta 1 de volta.
  let number = 1
  while (sqlTabs.value.some(tab => tab.id === `sql-${number}`)) number++
  const id = `sql-${number}`
  sqlTabs.value = [...sqlTabs.value, { id, label: `Consulta ${number}` }]
  activeTab.value = id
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
  if (activeTab.value === id) activeTab.value = sqlTabs.value[Math.max(0, index - 1)]?.id ?? 'table'
}

async function fetchCatalog() {
  catalogController?.abort()
  rowsController?.abort()
  const controller = new AbortController()
  catalogController = controller
  catalog.value = []
  tableName.value = ''
  catalogError.value = ''
  catalogLoading.value = true
  try {
    if (!selectedId.value) return
    const data = await call<{ tables: DataRelation[] }>('explorer.tables', {
      contexto_id: selectedId.value
    }, { signal: controller.signal })
    if (controller.signal.aborted) return
    catalog.value = data.tables
    tableName.value = data.tables.find(table => table.available)?.name ?? ''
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
      sort: sort.value, direction: direction.value, page: page.value, page_size: Number(pageSize.value),
      group_by: mode.value === 'chart' ? groupBy.value : ''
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
  if (shownColumns.value.includes(name)) {
    if (shownColumns.value.length > 1) shownColumns.value = shownColumns.value.filter(column => column !== name)
  } else shownColumns.value = [...shownColumns.value, name]
}

function changeSort(column: string) {
  direction.value = sort.value === column && direction.value === 'asc' ? 'desc' : 'asc'
  sort.value = column
}

watch(selectedId, () => { if (ready.value) void fetchCatalog() }, { flush: 'sync' })
watch(currentTable, table => {
  result.value = null
  search.value = ''
  sort.value = table?.columns[0]?.name ?? ''
  direction.value = 'asc'
  // Começa por uma coluna que agrupa de verdade: tempo; senão, texto que não seja título, nome ou descrição.
  groupBy.value = groupColumns.value.find(column => isTimeKey(column.name))?.name
    ?? groupColumns.value.find(column => /TEXT|CHAR/i.test(column.type) && !/titulo|nome|descri|resumo|processo/i.test(column.name))?.name
    ?? groupColumns.value[0]?.name ?? ''
  shownColumns.value = table?.columns.map(column => column.name) ?? []
  page.value = 1
})
watch(mode, () => { result.value = null })
watch(groupBy, column => { groupChartType.value = isTimeKey(column) ? 'line' : 'horizontal_bar' })
watch([search, sort, direction, pageSize], () => { page.value = 1 })
watch([tableName, search, sort, direction, page, pageSize, mode, groupBy], (now, before) => {
  if (pageSyncedFromServer) {
    pageSyncedFromServer = false
    return
  }
  // Só a digitação espera; clique em página, ordenação ou coluna consulta na hora.
  scheduleRows(now[1] !== before[1] ? 250 : 0)
}, { flush: 'post' })

onMounted(initialize)
onBeforeUnmount(() => {
  disposed = true
  clearTimeout(timer)
  catalogController?.abort()
  rowsController?.abort()
})
</script>

<template>
  <div class="min-h-full bg-primary p-4 md:p-8 lg:p-10">
    <div class="mx-auto max-w-[1600px] space-y-6">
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
          <div v-if="catalog.length" class="min-w-0 flex-1 sm:w-72">
            <label id="explorer-table-label" class="eyebrow mb-1.5 block px-0.5">Tabela</label>
            <ExplorerSelect
              id="explorer-table"
              v-model="tableName"
              labelled-by="explorer-table-label"
              :options="tableOptions"
              placeholder="Selecione uma tabela"
            />
          </div>
          <button
            class="btn-secondary flex h-[42px] w-[42px] shrink-0 items-center justify-center p-0 disabled:opacity-50"
            aria-label="Recarregar tabelas"
            title="Recarregar tabelas"
            :disabled="catalogLoading"
            @click="initialize"
          >
            <RefreshCw :size="18" :class="{ 'animate-spin': catalogLoading }" aria-hidden="true" />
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
        <div class="flex items-end gap-1 overflow-x-auto border-b border-border-subtle">
          <div class="flex items-end gap-1" role="tablist" aria-label="Abas de consulta">
          <button
            id="tab-table"
            type="button"
            role="tab"
            aria-controls="panel-table"
            :aria-selected="activeTab === 'table'"
            :class="tabClass(activeTab === 'table')"
            @click="activeTab = 'table'"
          >
            <Table2 :size="15" aria-hidden="true" />
            {{ currentTable ? tableLabel(currentTable) : 'Tabela' }}
          </button>
          <div v-for="tab in sqlTabs" :key="tab.id" role="presentation" :class="tabClass(activeTab === tab.id)">
            <input
              v-if="editingTab === tab.id"
              v-model="editingName"
              v-focus
              maxlength="40"
              :aria-label="`Nome de ${tab.label}`"
              class="w-36 rounded border border-[var(--brand-primary)] bg-surface px-1.5 py-0.5 text-sm text-text-primary focus:outline-none"
              @keydown.enter.prevent="saveRename"
              @keydown.esc.prevent="editingTab = ''"
              @blur="saveRename"
            />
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
              type="button"
              class="rounded p-0.5 text-text-muted opacity-60 transition hover:bg-surface-elevated hover:text-text-primary group-hover:opacity-100"
              :aria-label="`Fechar ${tab.label}`"
              @click="closeSqlTab(tab.id)"
            >
              <X :size="13" aria-hidden="true" />
            </button>
          </div>
          </div>
          <button
            type="button"
            class="mb-1 ml-1 flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs text-text-secondary transition-colors hover:bg-[var(--conv-hover)] hover:text-text-primary"
            @click="addSqlTab"
          >
            <Plus :size="14" aria-hidden="true" />
            Nova consulta SQL
          </button>
        </div>

        <div
          v-for="tab in sqlTabs"
          v-show="activeTab === tab.id"
          :id="`panel-${tab.id}`"
          :key="tab.id"
          role="tabpanel"
          :aria-labelledby="`tab-${tab.id}`"
        >
          <SqlConsole
            :id="tab.id"
            :contexto-id="selectedId"
            :tables="catalog.filter(table => table.available).map(table => table.name)"
          />
        </div>

        <div
          v-if="currentTable"
          v-show="activeTab === 'table'"
          id="panel-table"
          role="tabpanel"
          aria-labelledby="tab-table"
          class="grid grid-cols-1 items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)]"
        >
          <aside class="space-y-5 rounded-xl border border-border-subtle bg-surface p-4 shadow-card lg:sticky lg:top-4" aria-label="Busca e colunas">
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
              <p class="mt-1.5 px-0.5 text-[11px] text-text-muted">Procura o termo em todas as colunas.</p>
            </div>
            <fieldset>
              <legend class="eyebrow mb-2 flex w-full items-center justify-between px-0.5">
                Colunas visíveis
                <span class="font-normal normal-case tracking-normal">{{ shownColumns.length }}/{{ currentTable.columns.length }}</span>
              </legend>
              <div class="max-h-[50vh] space-y-0.5 overflow-y-auto pr-1">
                <label
                  v-for="column in currentTable.columns"
                  :key="column.name"
                  class="flex cursor-pointer items-center gap-2.5 rounded-md px-2 py-1.5 text-sm transition-colors hover:bg-[var(--conv-hover)]"
                >
                  <input
                    type="checkbox"
                    class="peer sr-only"
                    :checked="shownColumns.includes(column.name)"
                    :disabled="shownColumns.length === 1 && shownColumns.includes(column.name)"
                    @change="toggleColumn(column.name)"
                  />
                  <span
                    class="flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-[5px] border border-border-subtle bg-surface-elevated transition-colors peer-checked:border-[var(--brand-primary)] peer-checked:bg-[var(--brand-primary)] peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--brand-primary)]/40 peer-disabled:opacity-60"
                    aria-hidden="true"
                  >
                    <Check v-if="shownColumns.includes(column.name)" :size="13" :stroke-width="3" class="text-white" />
                  </span>
                  <span :class="['truncate', shownColumns.includes(column.name) ? 'text-text-primary' : 'text-text-muted']" :title="column.name">{{ column.name }}</span>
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
              <div class="flex flex-wrap items-center gap-2">
                <template v-if="mode === 'chart'">
                  <label id="explorer-group-label" class="text-xs text-text-secondary">Agrupar por</label>
                  <ExplorerSelect
                    id="explorer-group"
                    v-model="groupBy"
                    labelled-by="explorer-group-label"
                    :options="groupOptions"
                    size="sm"
                    class="w-48"
                  />
                  <ExplorerSelect
                    id="explorer-group-chart"
                    :model-value="groupChartType"
                    :options="chartTypeOptions"
                    size="sm"
                    class="w-44"
                    @update:model-value="groupChartType = $event as ChatChartType"
                  />
                </template>
                <div class="flex gap-1 rounded-lg bg-surface-elevated p-1" role="group" aria-label="Visualização dos dados">
                  <button
                    :aria-pressed="mode === 'table'"
                    :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', mode === 'table' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
                    @click="mode = 'table'"
                  >
                    <Table2 :size="15" aria-hidden="true" />
                    Tabela
                  </button>
                  <button
                    :aria-pressed="mode === 'chart'"
                    :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', mode === 'chart' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
                    @click="mode = 'chart'"
                  >
                    <BarChart2 :size="15" aria-hidden="true" />
                    Gráfico
                  </button>
                </div>
              </div>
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
              <template v-if="mode === 'table'">
                <DataTable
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
              </template>
              <div v-else class="p-4">
                <p class="mb-3 text-xs text-text-muted">
                  Os 12 valores mais frequentes de <strong class="font-medium text-text-secondary">{{ groupBy }}</strong>
                  entre os {{ result.total.toLocaleString('pt-BR') }} registros{{ search ? ' da busca' : '' }}.
                </p>
                <ChatResultChart v-if="groupChart" :chart="groupChart" :type="groupChartType" row-limit="all" />
                <p v-else class="py-12 text-center text-sm text-text-muted">Nenhum registro para este agrupamento.</p>
              </div>
            </div>
          </section>
        </div>
        <div
          v-else
          v-show="activeTab === 'table'"
          id="panel-table"
          role="tabpanel"
          aria-labelledby="tab-table"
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
      </template>
    </div>
  </div>
</template>
