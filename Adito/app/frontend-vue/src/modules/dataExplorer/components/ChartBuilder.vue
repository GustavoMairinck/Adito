<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { BarChart2, Calendar, Check, ChevronRight, Folder, FolderOpen, Hash, Loader2, Pin, Sigma, Type, X } from 'lucide-vue-next'
import { CoreError, call } from '@/common/api/core'
import { isIdKey, isTimeKey } from '@/common/utils/chartKeys'
import ChatPinModal from '@/modules/chat/components/ChatPinModal.vue'
import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'
import { canUsePie, defaultChartType, type ChatChartType } from '@/modules/chat/utils/chartType'
import { usePersonalDashboard } from '@/modules/dashboard/composables/usePersonalDashboard'
import DataTable from './DataTable.vue'
import ExplorerSelect from './ExplorerSelect.vue'
import { COUNT_FIELDS, columnLabel, friendlyMessage, viewLabel } from '../utils/friendlyNames'
import type { DataRelation, DataValue } from '../types'

/**
 * Construtor de gráficos do Explorar (issue #153): as views viram pastas, e cada coluna vai, por
 * clique ou arrastando, para "Agrupar por", "Contar/Somar", "Separar por cor" ou "Filtros".
 * O núcleo monta o SQL (`explorer.chart`), cruzando views quando os campos vêm de pastas diferentes.
 */
const props = defineProps<{ contextoId: string; tables: DataRelation[] }>()

type Area = 'x' | 'values' | 'legend' | 'filters'
type Agg = 'count' | 'count_distinct' | 'sum' | 'avg' | 'min' | 'max' | 'median' | 'stddev'
type Op = 'eq' | 'contains' | 'between' | 'empty'
type Kind = ChatChartType | 'bar_stacked' | 'horizontal_bar_stacked' | 'matrix' | 'card'
interface Field { view: string; column: string; label: string; numeric: boolean; time: boolean; count?: boolean }
interface ValueField extends Field { agg: Agg }
interface FilterField extends Field { op: Op; value: string; value2: string }
interface ChartResult { columns: string[]; rows: Record<string, DataValue>[]; truncated: boolean; sql: string }

const AGGS: Record<Agg, string> = {
  count: 'Contagem', count_distinct: 'Contagem sem repetir', sum: 'Soma', avg: 'Média',
  min: 'Mínimo', max: 'Máximo', median: 'Mediana', stddev: 'Desvio padrão'
}
const OPS: Record<Op, string> = { eq: 'é igual a', contains: 'contém', between: 'está entre', empty: 'está vazio' }
const KINDS: Array<{ value: Kind; label: string }> = [
  { value: 'bar', label: 'Barras verticais' },
  { value: 'bar_stacked', label: 'Barras verticais empilhadas' },
  { value: 'horizontal_bar', label: 'Barras horizontais' },
  { value: 'horizontal_bar_stacked', label: 'Barras horizontais empilhadas' },
  { value: 'line', label: 'Linhas' },
  { value: 'area', label: 'Área' },
  { value: 'pie', label: 'Pizza' },
  { value: 'matrix', label: 'Matriz' },
  { value: 'card', label: 'Cartão de número' }
]
const AREAS: Array<{ id: Area; label: string; hint: string }> = [
  { id: 'x', label: 'Agrupar por', hint: 'Uma coluna: cada valor vira uma barra.' },
  { id: 'values', label: 'Contar/Somar', hint: 'O que medir em cada grupo.' },
  { id: 'legend', label: 'Separar por cor', hint: 'Divide cada barra por outra coluna.' },
  { id: 'filters', label: 'Filtros', hint: 'Só entram as linhas que atendem a todos.' }
]
const NUMERIC_TYPE = /INT|REAL|NUM|DEC|FLOAT|DOUBLE/i
const NUMERIC_NAME = /^(qtd|valor|duracao|investimento|carga|tempo)_/

const x = ref<Field | null>(null)
const legend = ref<Field | null>(null)
const values = ref<ValueField[]>([])
const filters = ref<FilterField[]>([])
const expanded = ref<string[]>(props.tables[0] ? [props.tables[0].name] : [])
const menuFor = ref('')
const dragged = ref<Field | null>(null)
const dropTarget = ref<Area | ''>('')
const chosenKind = ref<Kind | ''>('')
const limit = ref('12')
const sort = ref<'value' | 'label'>('value')
const result = ref<ChartResult | null>(null)
const loading = ref(false)
const error = ref('')
const pinOpen = ref(false)
const pinTitle = ref('')
const pinning = ref(false)
const pinned = ref(false)
const { createWidget } = usePersonalDashboard()
let timer: ReturnType<typeof setTimeout> | undefined
let sequence = 0

// Identificador e link não agrupam nem medem nada sozinhos; a contagem de cada pasta já cobre o ID.
const folders = computed(() => props.tables.map(table => {
  const count = COUNT_FIELDS[table.name] ?? { column: table.columns[0]?.name ?? '', label: `registros de ${viewLabel(table.name, table.label).toLowerCase()}` }
  return {
    name: table.name,
    label: viewLabel(table.name, table.label),
    fields: [
      { view: table.name, column: count.column, label: `Quantidade de ${count.label}`, numeric: true, time: false, count: true },
      ...table.columns
        .filter(column => !isIdKey(column.name) && !/url|link/i.test(column.name))
        .map(column => ({
          view: table.name,
          column: column.name,
          label: columnLabel(column.name),
          numeric: !isTimeKey(column.name) && !column.name.startsWith('flag_') && (NUMERIC_TYPE.test(column.type) || NUMERIC_NAME.test(column.name)),
          time: isTimeKey(column.name)
        }))
    ] as Field[]
  }
}))
const folderLabel = (view: string) => folders.value.find(folder => folder.name === view)?.label ?? view
const fieldKey = (field: Field) => `${field.view}.${field.column}.${field.count ? 'n' : 'c'}`
const valueLabel = (value: ValueField) => (value.count ? value.label : `${AGGS[value.agg]} de ${value.label.toLowerCase()}`)
const aggOptions = (value: ValueField) => (Object.keys(AGGS) as Agg[])
  .filter(agg => value.numeric || ['count', 'count_distinct', 'min', 'max'].includes(agg))
  .map(agg => ({ value: agg, label: AGGS[agg] }))
const opOptions = (Object.keys(OPS) as Op[]).map(op => ({ value: op, label: OPS[op] }))

function canAdd(field: Field, area: Area): boolean {
  if (field.count) return area === 'values'
  if (area === 'legend') return values.value.length <= 1 && !!x.value
  if (area === 'values') return !legend.value || values.value.length === 0
  return true
}

function add(field: Field, area: Area) {
  menuFor.value = ''
  if (!canAdd(field, area)) return
  const { view, column, label, numeric, time, count } = field
  const base = { view, column, label, numeric, time, count }
  if (area === 'x') x.value = base
  else if (area === 'legend') legend.value = base
  else if (area === 'values') values.value = [...values.value, { ...base, agg: count ? 'count_distinct' : numeric ? 'sum' : 'count_distinct' }]
  else filters.value = [...filters.value, { ...base, op: 'eq', value: '', value2: '' }]
  if (area === 'x') sort.value = time ? 'label' : 'value'
}

function onPick(field: Field) {
  if (field.count) add(field, 'values')
  else menuFor.value = menuFor.value === fieldKey(field) ? '' : fieldKey(field)
}

function onDrop(area: Area) {
  if (dragged.value) add(dragged.value, area)
  dragged.value = null
  dropTarget.value = ''
}

function removeX() {
  x.value = null
  legend.value = null
}

function toggleFolder(name: string) {
  expanded.value = expanded.value.includes(name) ? expanded.value.filter(item => item !== name) : [...expanded.value, name]
}

const filterReady = (filter: FilterField) => filter.op === 'empty' || (filter.op === 'between' ? !!filter.value.trim() && !!filter.value2.trim() : !!filter.value.trim())
const request = computed(() => (values.value.length ? {
  contexto_id: props.contextoId,
  x: x.value && { view: x.value.view, column: x.value.column, label: x.value.label },
  legend: legend.value && { view: legend.value.view, column: legend.value.column },
  values: values.value.map(value => ({ view: value.view, column: value.column, agg: value.agg, label: valueLabel(value) })),
  filters: filters.value.filter(filterReady).map(({ view, column, op, value, value2 }) => ({ view, column, op, value, value2 })),
  sort: sort.value
} : null))

async function run(params: NonNullable<typeof request.value>) {
  const current = ++sequence
  try {
    const data = await call<ChartResult>('explorer.chart', params)
    if (current !== sequence) return
    result.value = data
    pinned.value = false
  } catch (err) {
    if (current !== sequence) return
    error.value = err instanceof CoreError && typeof err.data?.detail === 'string'
      ? friendlyMessage(err.data.detail)
      : 'Não foi possível montar o gráfico.'
  } finally {
    if (current === sequence) loading.value = false
  }
}

watch(() => JSON.stringify(request.value), () => {
  clearTimeout(timer)
  sequence++
  error.value = ''
  const params = request.value
  if (!params) {
    result.value = null
    loading.value = false
    return
  }
  loading.value = true
  // Digitar no filtro espera um pouco; o resto também passa por aqui, sem custo perceptível.
  timer = setTimeout(() => run(params), 300)
})
// Trocar de base invalida o gráfico: as colunas podem não existir na outra.
watch(() => props.contextoId, () => {
  x.value = null
  legend.value = null
  values.value = []
  filters.value = []
})
onBeforeUnmount(() => clearTimeout(timer))

const chart = computed(() => {
  const data = result.value
  if (!data?.rows.length || !x.value) return null
  const [first, ...rest] = data.columns
  return {
    categories: data.rows.map(row => String(row[first] ?? 'Sem valor')),
    series: rest.map(name => ({ name, data: data.rows.map(row => Number(row[name]) || 0) }))
  }
})
const kindOptions = computed(() => KINDS.filter(kind => {
  if (!x.value) return kind.value === 'card' || kind.value === 'matrix'
  if (kind.value === 'card') return false
  if (kind.value.endsWith('_stacked')) return (chart.value?.series.length ?? 0) > 1
  if (kind.value === 'pie') return canUsePie(chart.value?.series)
  return true
}))
const kind = computed<Kind>(() => {
  if (kindOptions.value.some(option => option.value === chosenKind.value)) return chosenKind.value as Kind
  if (!x.value) return 'card'
  return defaultChartType(result.value?.rows as Record<string, any>[])
})
const apexType = computed(() => kind.value.replace('_stacked', '') as ChatChartType)
const tableColumns = computed(() => result.value?.columns.map(name => ({ name, type: '' })) ?? [])
const limitOptions = [{ value: '12', label: '12 primeiros' }, { value: '25', label: '25 primeiros' }, { value: 'all', label: 'Todos' }]
const sortOptions = [{ value: 'value', label: 'Maior valor' }, { value: 'label', label: 'Ordem do grupo' }]
const formatCard = (value: DataValue) => (typeof value === 'number' ? value.toLocaleString('pt-BR', { maximumFractionDigits: 2 }) : String(value ?? '—'))

function openPin() {
  const measured = values.value.map(valueLabel).join(' e ')
  pinTitle.value = (x.value ? `${measured} por ${x.value.label.toLowerCase()}` : measured).slice(0, 80)
  pinOpen.value = true
}

async function savePin() {
  if (!result.value) return
  pinning.value = true
  // O painel não tem barras empilhadas: fixa como barras; a matriz é a tabela do resultado.
  const type = kind.value === 'card' ? 'metric_card' : kind.value === 'matrix' ? 'table' : apexType.value
  try {
    await createWidget({
      title: pinTitle.value,
      question_original: pinTitle.value,
      sql_validated: result.value.sql,
      contexto: props.contextoId,
      chart_type: type,
      limit_rows: limit.value === 'all' ? 0 : Number(limit.value),
      grid_w: type === 'metric_card' ? 4 : 6,
      grid_h: type === 'metric_card' ? 6 : type === 'table' ? 8 : 12,
      grid_x: 0,
      grid_y: 0,
      size: 'medium'
    })
    pinned.value = true
    pinOpen.value = false
  } catch {
    error.value = 'Não foi possível fixar no painel.'
  } finally {
    pinning.value = false
  }
}

const chipClass = 'flex min-w-0 items-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-2.5 py-1.5 text-sm text-text-primary'
const inputClass = 'min-h-[34px] w-full min-w-0 rounded-lg border border-border-subtle bg-surface px-2.5 py-1.5 text-xs text-text-primary placeholder:text-text-muted focus:border-[var(--brand-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--brand-primary)]/20 dark:focus:border-[#68d388]'
</script>

<template>
  <div class="grid grid-cols-1 items-start gap-5 xl:grid-cols-[260px_minmax(0,1fr)_300px]">
    <aside class="rounded-xl border border-border-subtle bg-surface p-3 shadow-card xl:sticky xl:top-4" aria-label="Tabelas e colunas">
      <p class="eyebrow mb-1 px-1.5">Tabelas e colunas</p>
      <p class="mb-2 px-1.5 text-[11px] text-text-muted">Clique numa coluna ou arraste para a direita.</p>
      <ul class="max-h-[70vh] space-y-0.5 overflow-y-auto pr-1" role="tree" aria-label="Tabelas">
        <li v-for="folder in folders" :key="folder.name" role="treeitem" :aria-expanded="expanded.includes(folder.name)">
          <button
            type="button"
            class="flex w-full items-center gap-1.5 rounded-md px-1.5 py-1.5 text-left text-sm font-medium text-text-primary transition-colors hover:bg-[var(--conv-hover)]"
            @click="toggleFolder(folder.name)"
          >
            <ChevronRight :size="14" :class="['shrink-0 text-text-muted transition-transform', expanded.includes(folder.name) ? 'rotate-90' : '']" aria-hidden="true" />
            <component :is="expanded.includes(folder.name) ? FolderOpen : Folder" :size="15" class="shrink-0 text-accent" aria-hidden="true" />
            <span class="truncate">{{ folder.label }}</span>
          </button>
          <ul v-if="expanded.includes(folder.name)" role="group" class="ml-4 border-l border-border-subtle pl-1.5">
            <li v-for="field in folder.fields" :key="fieldKey(field)" role="none">
              <button
                type="button"
                draggable="true"
                :aria-expanded="field.count ? undefined : menuFor === fieldKey(field)"
                :class="['flex w-full cursor-grab items-center gap-1.5 rounded-md px-1.5 py-1 text-left text-[13px] transition-colors hover:bg-[var(--conv-hover)] active:cursor-grabbing', field.count ? 'font-medium text-text-primary' : 'text-text-secondary']"
                :title="field.count ? 'Clique para contar' : field.column"
                @click="onPick(field)"
                @dragstart="dragged = field"
                @dragend="dragged = null; dropTarget = ''"
              >
                <component :is="field.count ? Sigma : field.time ? Calendar : field.numeric ? Hash : Type" :size="13" class="shrink-0 text-text-muted" aria-hidden="true" />
                <span class="truncate">{{ field.label }}</span>
              </button>
              <div v-if="menuFor === fieldKey(field)" class="my-1 ml-5 grid gap-0.5 rounded-lg border border-border-subtle bg-surface-elevated p-1" role="group" :aria-label="`Usar ${field.label} em`">
                <button
                  v-for="area in AREAS"
                  :key="area.id"
                  type="button"
                  :disabled="!canAdd(field, area.id)"
                  class="rounded-md px-2 py-1 text-left text-xs text-text-secondary transition-colors hover:bg-surface hover:text-text-primary disabled:cursor-not-allowed disabled:opacity-40"
                  @click="add(field, area.id)"
                >
                  {{ area.label }}
                </button>
              </div>
            </li>
          </ul>
        </li>
      </ul>
    </aside>

    <section class="min-w-0 overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-sm" aria-label="Gráfico montado">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle p-4">
        <p class="flex items-center gap-2 text-sm text-text-secondary" role="status" aria-live="polite">
          <Loader2 v-if="loading" :size="14" class="animate-spin" aria-hidden="true" />
          <template v-if="result && values.length">
            {{ x ? `${result.rows.length.toLocaleString('pt-BR')} ${result.rows.length === 1 ? 'grupo' : 'grupos'}` : 'Resultado' }}
            <span v-if="result.truncated" class="text-text-muted">· mostrando os primeiros 1.000</span>
          </template>
          <template v-else-if="!values.length">Monte o gráfico escolhendo as colunas</template>
        </p>
        <div v-if="result && values.length" class="flex flex-wrap items-center gap-2">
          <ExplorerSelect
            id="builder-kind"
            :model-value="kind"
            :options="kindOptions"
            size="sm"
            class="w-56"
            @update:model-value="chosenKind = $event as Kind"
          />
          <template v-if="x && kind !== 'card'">
            <ExplorerSelect id="builder-sort" :model-value="sort" :options="sortOptions" size="sm" class="w-40" @update:model-value="sort = $event as 'value' | 'label'" />
            <ExplorerSelect v-if="kind !== 'matrix'" id="builder-limit" v-model="limit" :options="limitOptions" size="sm" class="w-36" />
          </template>
          <button type="button" class="btn-secondary flex items-center gap-1.5 text-xs" :disabled="pinned || !result.rows.length" @click="openPin">
            <Check v-if="pinned" :size="14" aria-hidden="true" />
            <Pin v-else :size="14" aria-hidden="true" />
            {{ pinned ? 'Fixado no painel' : 'Fixar no painel' }}
          </button>
        </div>
      </div>

      <p v-if="error" role="alert" class="m-4 rounded-xl bg-red-600 p-4 text-sm font-medium text-white">{{ error }}</p>
      <div v-else-if="!values.length" class="flex flex-col items-center gap-3 px-6 py-20 text-center text-text-muted">
        <BarChart2 :size="36" :stroke-width="1.5" aria-hidden="true" />
        <p class="font-medium text-primary">Escolha o que contar ou somar</p>
        <p class="max-w-md text-sm">
          Abra uma tabela à esquerda, clique em "Quantidade de …" e depois escolha uma coluna para agrupar.
          Colunas de tabelas diferentes podem entrar no mesmo gráfico.
        </p>
      </div>
      <div v-else-if="loading && !result" class="flex min-h-56 items-center justify-center gap-2 text-sm text-text-muted" role="status">
        <Loader2 :size="20" class="animate-spin" aria-hidden="true" />
        Montando o gráfico…
      </div>
      <div v-else-if="result" :aria-busy="loading" :class="['transition-opacity', loading ? 'opacity-60' : '']">
        <p v-if="!result.rows.length" class="py-16 text-center text-sm text-text-muted">Nenhum registro para esses filtros.</p>
        <div v-else-if="kind === 'card'" class="flex flex-wrap justify-center gap-4 px-6 py-10">
          <div v-for="column in result.columns" :key="column" class="min-w-48 text-center">
            <p class="eyebrow">{{ column }}</p>
            <p class="mt-2 font-mono text-4xl font-semibold tabular-nums text-text-primary">{{ formatCard(result.rows[0][column]) }}</p>
          </div>
        </div>
        <DataTable v-else-if="kind === 'matrix'" :rows="result.rows" :columns="tableColumns" />
        <div v-else-if="chart" class="p-4">
          <ChatResultChart
            :chart="chart"
            :type="apexType"
            :stacked="kind.endsWith('_stacked')"
            :row-limit="limit === 'all' ? 'all' : Number(limit)"
          />
        </div>
      </div>
    </section>

    <aside class="space-y-4 rounded-xl border border-border-subtle bg-surface p-4 shadow-card xl:sticky xl:top-4" aria-label="Montagem do gráfico">
      <div
        v-for="area in AREAS"
        :key="area.id"
        :class="['rounded-lg border border-dashed p-2.5 transition-colors', dropTarget === area.id ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)]/5' : 'border-border-subtle']"
        role="group"
        :aria-label="area.label"
        @dragover.prevent="dropTarget = dragged && canAdd(dragged, area.id) ? area.id : ''"
        @dragleave="dropTarget = ''"
        @drop.prevent="onDrop(area.id)"
      >
        <p class="eyebrow px-0.5">{{ area.label }}</p>
        <p class="mb-2 px-0.5 text-[11px] text-text-muted">{{ area.hint }}</p>

        <template v-if="area.id === 'x'">
          <div v-if="x" :class="chipClass">
            <span class="min-w-0 flex-1 truncate" :title="`${folderLabel(x.view)} · ${x.label}`">{{ x.label }}</span>
            <button type="button" class="rounded p-0.5 text-text-muted hover:text-text-primary" :aria-label="`Remover ${x.label}`" @click="removeX"><X :size="13" aria-hidden="true" /></button>
          </div>
        </template>

        <template v-else-if="area.id === 'legend'">
          <div v-if="legend" :class="chipClass">
            <span class="min-w-0 flex-1 truncate" :title="`${folderLabel(legend.view)} · ${legend.label}`">{{ legend.label }}</span>
            <button type="button" class="rounded p-0.5 text-text-muted hover:text-text-primary" :aria-label="`Remover ${legend.label}`" @click="legend = null"><X :size="13" aria-hidden="true" /></button>
          </div>
          <p v-else-if="values.length > 1" class="px-0.5 text-[11px] text-text-muted">Com mais de um valor, cada valor já tem sua cor.</p>
          <p v-else-if="!x" class="px-0.5 text-[11px] text-text-muted">Escolha antes como agrupar.</p>
        </template>

        <div v-else-if="area.id === 'values'" class="space-y-1.5">
          <div v-for="(value, index) in values" :key="index" :class="[chipClass, 'flex-wrap']">
            <span class="min-w-0 flex-1 truncate" :title="`${folderLabel(value.view)} · ${valueLabel(value)}`">
              {{ value.label }}
              <span class="block truncate text-[11px] text-text-muted">{{ folderLabel(value.view) }}</span>
            </span>
            <ExplorerSelect
              v-if="!value.count"
              :id="`builder-agg-${index}`"
              :model-value="value.agg"
              :options="aggOptions(value)"
              size="sm"
              class="w-40"
              @update:model-value="value.agg = $event as Agg"
            />
            <button type="button" class="rounded p-0.5 text-text-muted hover:text-text-primary" :aria-label="`Remover ${valueLabel(value)}`" @click="values.splice(index, 1)"><X :size="13" aria-hidden="true" /></button>
          </div>
        </div>

        <div v-else class="space-y-2">
          <div v-for="(filter, index) in filters" :key="index" class="space-y-1.5 rounded-lg border border-border-subtle bg-surface-elevated p-2">
            <div class="flex items-center gap-2 text-sm text-text-primary">
              <span class="min-w-0 flex-1 truncate" :title="`${folderLabel(filter.view)} · ${filter.label}`">{{ filter.label }}</span>
              <button type="button" class="rounded p-0.5 text-text-muted hover:text-text-primary" :aria-label="`Remover filtro de ${filter.label}`" @click="filters.splice(index, 1)"><X :size="13" aria-hidden="true" /></button>
            </div>
            <ExplorerSelect :id="`builder-op-${index}`" :model-value="filter.op" :options="opOptions" size="sm" @update:model-value="filter.op = $event as Op" />
            <div v-if="filter.op !== 'empty'" class="flex items-center gap-1.5">
              <input v-model="filter.value" :class="inputClass" maxlength="200" :aria-label="`Valor do filtro de ${filter.label}`" :placeholder="filter.op === 'between' ? 'De' : 'Valor'" />
              <template v-if="filter.op === 'between'">
                <span class="text-xs text-text-muted">e</span>
                <input v-model="filter.value2" :class="inputClass" maxlength="200" :aria-label="`Valor final do filtro de ${filter.label}`" placeholder="Até" />
              </template>
            </div>
          </div>
        </div>
      </div>
    </aside>

    <ChatPinModal
      :is-open="pinOpen"
      :title="pinTitle"
      :loading="pinning"
      @update:title="pinTitle = $event"
      @close="pinOpen = false"
      @save="savePin"
    />
  </div>
</template>
