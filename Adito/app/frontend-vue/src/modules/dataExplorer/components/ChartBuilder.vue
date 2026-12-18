<script setup lang="ts">
import { computed, nextTick, onActivated, onBeforeUnmount, ref, watch, type Component } from 'vue'
import { AreaChart, BarChart2, BarChartHorizontal, Calendar, Check, ChevronRight, Copy, Folder, FolderOpen, Hash, Info, Link2, Loader2, PieChart, Pin, Sigma, Sparkles, Table2, TrendingUp, Type, X } from 'lucide-vue-next'
import { CoreError, call } from '@/common/api/core'
import { isIdKey, isTimeKey } from '@/common/utils/chartKeys'
import ChatPinModal from '@/modules/chat/components/ChatPinModal.vue'
import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'
import { canUsePie, defaultChartType, type ChatChartType } from '@/modules/chat/utils/chartType'
import { usePersonalDashboard } from '@/modules/dashboard/composables/usePersonalDashboard'
import DataTable from './DataTable.vue'
import ExplorerSelect from './ExplorerSelect.vue'
import { COUNT_FIELDS, columnLabel, friendlyMessage, viewLabel } from '../utils/friendlyNames'
import { saveExplorerChartConfig, type SavedChartBuilderConfig } from '../utils/chartBuilderStorage'
import type { DataRelation, DataValue } from '../types'

/**
 * Construtor de gráficos do Explorar (issue #153): as views viram pastas, e o gráfico se monta em
 * quatro passos (Eixo Y, Eixo X, Comparar com e Filtros), por clique, arrastando ou pelos seletores de cada passo.
 * O núcleo monta o SQL (`explorer.chart`), cruzando views quando os campos vêm de pastas diferentes.
 */
const props = withDefaults(defineProps<{ contextoId: string; tables: DataRelation[]; links?: string[][] }>(), { links: () => [] })

type Area = 'values' | 'x' | 'legend' | 'filters'
type Agg = 'count' | 'count_distinct' | 'sum' | 'avg' | 'min' | 'max' | 'median' | 'stddev'
type Op = 'eq' | 'not_in' | 'contains' | 'not_contains' | 'between' | 'gt' | 'lt' | 'empty' | 'not_empty' | 'includes' | 'period'
type Period = 'this_year' | 'last_year' | 'last' | 'years' | 'range'
type Unit = 'day' | 'month' | 'year'
type Kind = ChatChartType | 'bar_stacked' | 'horizontal_bar_stacked' | 'matrix' | 'card'
interface Field { view: string; column: string; label: string; numeric: boolean; time: boolean; count?: boolean }
interface ValueField extends Field { agg: Agg }
// `own`: filtro padrão de uma tabela, que o núcleo aplica só na medida dessa tabela.
// `open`: o filtro aparece aberto (editando) ou numa linha só, com o resumo. `shortcut`: o atalho Período, que vale para cada tabela medida na data dela.
interface FilterField extends Field {
  op: Op; value: string; value2: string; values: string[]; search: string; own?: boolean; open?: boolean; shortcut?: boolean
  period?: Period; n?: number; unit?: Unit; rangeKind?: 'month' | 'date'; active?: boolean
}
interface ChartResult { columns: string[]; rows: Record<string, DataValue>[]; truncated: boolean; legend_truncated?: boolean; sql: string }
interface Example { title: string; values: Array<{ view: string; column?: string; agg?: Agg }>; x: [string, string]; legend?: [string, string] }

const AGGS: Record<Agg, string> = {
  count: 'Contagem', count_distinct: 'Contagem sem repetir', sum: 'Soma', avg: 'Média',
  min: 'Mínimo', max: 'Máximo', median: 'Mediana', stddev: 'Desvio padrão'
}
const OPS: Record<Op, string> = {
  eq: 'é um destes', not_in: 'não é nenhum destes', contains: 'contém', not_contains: 'não contém', between: 'está entre',
  gt: 'maior que', lt: 'menor que', empty: 'está vazio', not_empty: 'não está vazio', includes: 'inclui algum destes', period: 'no período'
}
// Os operadores mudam com o tipo da coluna; o primeiro é o que o filtro novo usa.
const KIND_OPS: Record<string, Op[]> = {
  date: ['period', 'gt', 'lt', 'empty', 'not_empty'],
  year: ['period', 'eq', 'between', 'empty'],
  number: ['gt', 'lt', 'between', 'eq', 'empty'],
  flag: ['eq'],
  list: ['includes', 'contains', 'empty'],
  category: ['eq', 'not_in', 'contains', 'not_contains', 'empty', 'not_empty']
}
const PERIODS: Array<{ label: string; period: Period; n?: number; unit?: Unit; rangeKind?: 'month' | 'date' }> = [
  { label: 'Este ano', period: 'this_year' },
  { label: 'Ano passado', period: 'last_year' },
  { label: 'Últimos 12 meses', period: 'last', n: 12, unit: 'month' },
  { label: 'Últimos 5 anos', period: 'last', n: 5, unit: 'year' },
  { label: 'Escolher anos', period: 'years' },
  { label: 'De mês a mês', period: 'range', rangeKind: 'month' },
  { label: 'Entre datas', period: 'range', rangeKind: 'date' }
]
const UNITS: Record<Unit, [string, string]> = { day: ['dia', 'dias'], month: ['mês', 'meses'], year: ['ano', 'anos'] }
const unitOptions = (Object.keys(UNITS) as Unit[]).map(unit => ({ value: unit, label: UNITS[unit][1] }))
const YEARS = Array.from({ length: 15 }, (_, index) => String(new Date().getFullYear() - index))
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
const STEPS: Array<{ id: Area; label: string; hint: string }> = [
  { id: 'values', label: 'Eixo Y', hint: 'O que medir: uma quantidade, ou uma coluna para somar, tirar média…' },
  { id: 'x', label: 'Eixo X', hint: 'A coluna que separa os grupos, como campus ou ano.' },
  { id: 'legend', label: 'Comparar com (opcional)', hint: 'Ponha outra medida ao lado, ou separe cada barra pelos valores de uma coluna.' },
  { id: 'filters', label: 'Filtros (opcional)', hint: 'Entram só as linhas que atendem a todos.' }
]
const P = 'vfact_projeto_pesquisa_resolved'
const B = 'vfact_orientacao_bolsa_resolved'
// Sem campus: o foco é o Serra, e comparar com os outros campi distorce (a diferença de registros é enorme).
// Os quatro primeiros vêm das perguntas de contexts/pesquisa-extensao-ifes/examples.json.
const A = 'vfact_extensao_acao_resolved'
const EQ = 'vfact_extensao_equipe_execucao_resolved'
const EXAMPLES: Example[] = [
  { title: 'Projetos e bolsas por ano', values: [{ view: P }, { view: B }], x: [P, 'ano_inicio'] },
  { title: 'Ações de extensão por tipo de ação', values: [{ view: A }], x: [A, 'tipo_acao'] },
  { title: 'Equipe de execução por vínculo e papel', values: [{ view: EQ }], x: [EQ, 'vinculo'], legend: [EQ, 'papel_membro'] },
  { title: 'Produções por titulação do pesquisador', values: [{ view: 'vfact_producao_cientifica_resolved' }], x: ['vfact_pesquisador_curriculo_resolved', 'titulacao'] },
  { title: 'Projetos por grande área e natureza', values: [{ view: P }], x: [P, 'grande_area'], legend: [P, 'natureza_projeto'] },
  { title: 'Pesquisa e extensão por grande área', values: [{ view: P }, { view: A }], x: [P, 'grande_area'] }
]
const NUMERIC_TYPE = /INT|REAL|NUM|DEC|FLOAT|DOUBLE/i
const NUMERIC_NAME = /^(qtd|valor|duracao|investimento|carga|tempo)_/

const x = ref<Field | null>(null)
const legend = ref<Field | null>(null)
const values = ref<ValueField[]>([])
const filters = ref<FilterField[]>([])
const expanded = ref<string[]>([])
const menuFor = ref('')
const dragged = ref<Field | null>(null)
const dropTarget = ref<Area | ''>('')
const pressedField = ref<Field | null>(null)
const highlighted = ref<Area | ''>('')
const chosenKind = ref<Kind | ''>('')
const limit = ref(10)
const sort = ref<'value' | 'label'>('value')
const result = ref<ChartResult | null>(null)
const loading = ref(false)
const error = ref('')
const pinOpen = ref(false)
const pinTitle = ref('')
const pinning = ref(false)
const pinned = ref(false)
const editingWidgetId = ref<string | null>(null)
const editingWidgetTitle = ref('')
const chartRenderKey = ref(0)
const samples = ref<Record<string, Array<{ value: DataValue; count: number }>>>({})
const multi = ref<Record<string, boolean>>({})
const { createWidget, updateWidget } = usePersonalDashboard()
let timer: ReturnType<typeof setTimeout> | undefined
let highlightTimer: ReturnType<typeof setTimeout> | undefined
let hoverTimer: ReturnType<typeof setTimeout> | undefined
let sequence = 0

// Identificador e link não agrupam nem medem nada sozinhos; a contagem de cada pasta já cobre o ID.
const folders = computed(() => props.tables.map(table => {
  const label = viewLabel(table.name, table.label)
  const count = COUNT_FIELDS[table.name] ?? { column: table.columns[0]?.name ?? '', label: `registros de ${label.toLowerCase()}`, row: 'um registro' }
  return {
    name: table.name,
    label,
    row: count.row,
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
const allFields = computed(() => folders.value.flatMap(folder => folder.fields))
const folderLabel = (view: string) => folders.value.find(folder => folder.name === view)?.label ?? view
const fieldKey = (field: Field) => `${field.view}.${field.column}.${field.count ? 'n' : 'c'}`
const valueLabel = (value: ValueField) => (value.count ? value.label : `${AGGS[value.agg]} de ${value.label.toLowerCase()}`)
const aggOptions = (value: ValueField) => (Object.keys(AGGS) as Agg[])
  .filter(agg => value.numeric || ['count', 'count_distinct', 'min', 'max'].includes(agg))
  .map(agg => ({ value: agg, label: AGGS[agg] }))
const kindOf = (field: Field) => field.column.startsWith('flag_') ? 'flag'
  : field.column.startsWith('data') ? 'date'
    : field.column.startsWith('ano') ? 'year'
      : multi.value[`${field.view}.${field.column}`] ? 'list' : field.numeric ? 'number' : 'category'
const opOptions = (filter: FilterField) => KIND_OPS[kindOf(filter)].map(op => ({
  value: op, label: kindOf(filter) === 'date' && (op === 'gt' || op === 'lt') ? (op === 'gt' ? 'depois de' : 'antes de') : OPS[op]
}))

// Mesmas regras do núcleo: mesma view, views ligadas por chave, ou coluna de mesmo nome nas duas.
const linked = (a: string, b: string) => a === b || props.links.some(([p, q]) => (p === a && q === b) || (p === b && q === a))
const hasColumn = (view: string, column: string) => !!props.tables.find(table => table.name === view)?.columns.some(item => item.name === column)
const reaches = (field: Field, view: string) => linked(field.view, view) || hasColumn(view, field.column)
const measureViews = computed(() => [...new Set(values.value.map(value => value.view))])
// O filtro padrão não limita o que mais dá para medir: vale só na própria tabela.
const dims = computed(() => [x.value, legend.value, ...filters.value.filter(filter => !filter.own)].filter(Boolean) as Field[])

function canAdd(field: Field, area: Area): boolean {
  if (area === 'values') {
    if ((field.count || !field.numeric) && values.value.some(value => value.view === field.view && value.column === field.column)) return false
    return (!legend.value || values.value.length === 0) && dims.value.every(dim => reaches(dim, field.view))
  }
  if (field.count) return false
  if (area === 'legend' && (values.value.length > 1 || !x.value)) return false
  if (area !== 'filters' && !values.value.length) return area === 'x'
  return measureViews.value.every(view => reaches(field, view))
}

/** Como a pasta se liga ao que está sendo medido, para a etiqueta ao lado do nome. */
function folderLink(view: string): string {
  if (!values.value.length || measureViews.value.includes(view)) return ''
  if (measureViews.value.every(measured => linked(view, measured))) return 'Liga com o que você mede'
  return 'Só pelas colunas em comum'
}

function add(field: Field, area: Area) {
  menuFor.value = ''
  if (!canAdd(field, area)) return
  const { view, column, label, numeric, time, count } = field
  const base = { view, column, label, numeric, time, count }
  if (area === 'x') {
    x.value = base
    sort.value = time ? 'label' : 'value'
    void loadSamples(base)
  } else if (area === 'legend') {
    legend.value = base
    void loadSamples(base)
  }
  else if (area === 'values') {
    values.value = [...values.value, { ...base, agg: count ? 'count_distinct' : numeric ? 'sum' : 'count_distinct' }]
    void addDefaultFilter(view)
  }
  else {
    filters.value = [...filters.value, { ...base, op: KIND_OPS[kindOf(base)][0], value: '', value2: '', values: [], search: '', open: true }]
    const filter = filters.value[filters.value.length - 1]
    // Só a resposta dos valores diz que a coluna é multivalor; aí o filtro passa a "inclui".
    void loadSamples(base).then(() => { if (kindOf(filter) === 'list' && filter.op === 'eq') filter.op = 'includes' })
  }
}

// Data de cada tabela que o atalho Período usa; sem entrada aqui, vale `data_inicio`.
const PERIOD_COLUMNS: Record<string, string> = {
  vfact_extensao_acao_resolved: 'data_cadastro',
  vfact_producao_cientifica_resolved: 'ano',
  vfact_pesquisador_curriculo_resolved: 'data_atualizacao_cv'
}
// O filtro de categoria mais usado de cada tabela, como atalho no passo 4.
const SHORTCUTS: Record<string, string[]> = {
  vfact_projeto_pesquisa_resolved: ['natureza_projeto'],
  vfact_orientacao_bolsa_resolved: ['modalidade', 'programa_fomento'],
  vfact_extensao_acao_resolved: ['natureza', 'tipo_acao'],
  vfact_extensao_participacao_resolved: ['natureza'],
  vfact_extensao_equipe_execucao_resolved: ['natureza'],
  vfact_producao_cientifica_resolved: ['tipo_macro_producao']
}
function periodColumn(view: string) {
  const column = PERIOD_COLUMNS[view] ?? 'data_inicio'
  return hasColumn(view, column) ? column : undefined
}
// Com a data de fim na mesma tabela, dá para contar quem estava ativo no período, e não só quem começou nele.
const endColumn = (view: string, column: string) => (column === 'data_inicio' ? ['data_fim', 'data_termino'].find(end => hasColumn(view, end)) ?? '' : '')
const periodViews = computed(() => measureViews.value.filter(view => periodColumn(view)))
const hasEnd = (filter: FilterField) => (filter.shortcut ? periodViews.value.some(view => endColumn(view, periodColumn(view)!)) : !!endColumn(filter.view, filter.column))
// Coluna de ano só filtra o ano inteiro: os presets de mês e de dia dariam outro resultado do que a frase diz.
const yearsOnly = (filter: FilterField) => (filter.shortcut ? periodViews.value.every(view => periodColumn(view)!.startsWith('ano')) : kindOf(filter) === 'year')
const periodsFor = (filter: FilterField) => (yearsOnly(filter) ? PERIODS.filter(preset => preset.period !== 'range' && (preset.unit ?? 'year') === 'year') : PERIODS)
const unitsFor = (filter: FilterField) => (yearsOnly(filter) ? unitOptions.filter(option => option.value === 'year') : unitOptions)
const shortcutFields = computed(() => measureViews.value
  .flatMap(view => (SHORTCUTS[view] ?? []).map(column => allFields.value.find(field => field.view === view && field.column === column && !field.count)))
  .filter((field): field is Field => !!field && !filters.value.some(filter => filter.view === field.view && filter.column === field.column)))

function addPeriod() {
  const view = periodViews.value[0]
  if (!view || filters.value.some(filter => filter.shortcut)) return
  const column = periodColumn(view)!
  filters.value = [...filters.value, {
    view, column, label: 'Período', numeric: false, time: true, op: 'period', value: '', value2: '', values: [], search: '', own: true, shortcut: true, open: true
  }]
}

function pickPeriod(filter: FilterField, preset: typeof PERIODS[number]) {
  Object.assign(filter, { period: preset.period, n: preset.n ?? filter.n ?? 3, unit: preset.unit ?? filter.unit ?? (yearsOnly(filter) ? 'year' : 'month'), rangeKind: preset.rangeKind, value: '', value2: '' })
  if (preset.period !== 'years') filter.values = []
}
const presetOn = (filter: FilterField, preset: typeof PERIODS[number]) => filter.period === preset.period
  && (preset.period !== 'last' || (filter.n === preset.n && filter.unit === preset.unit))
  && (preset.period !== 'range' || filter.rangeKind === preset.rangeKind)
const yearChoices = (filter: FilterField) => (kindOf(filter) === 'year' && samplesOf(filter).length
  ? samplesOf(filter).map(item => String(item.value)).sort().reverse()
  : YEARS)

// Filtro com que cada tabela abre, conforme as rules do contexto; fica visível no passo 4 e sai com um clique.
const DEFAULT_FILTERS: { [view: string]: { column: string; keep: (value: string) => boolean } } = {
  vfact_projeto_pesquisa_resolved: { column: 'parecer_diretoria', keep: value => value === 'APROVADO' },
  vfact_orientacao_bolsa_resolved: { column: 'flag_cancelado', keep: value => value === '0' },
  vfact_grupo_pesquisa_membro_resolved: { column: 'situacao_grupo', keep: value => value !== 'EXCLUIDO' }
}

async function addDefaultFilter(view: string) {
  const preset = DEFAULT_FILTERS[view]
  const field = preset && allFields.value.find(item => item.view === view && item.column === preset.column && !item.count)
  if (!field || filters.value.some(item => item.view === view && item.column === preset.column)) return
  const filter: FilterField = { ...field, op: 'eq', value: '', value2: '', values: [], search: '', own: true, open: false }
  filters.value = [...filters.value, filter]
  await loadSamples(field)
  const current = filters.value.find(item => item.view === view && item.column === preset.column)
  if (current) current.values = samplesOf(field).map(item => String(item.value)).filter(preset.keep)
}

function addFromSelect(key: string, area: Area) {
  const field = allFields.value.find(item => fieldKey(item) === key)
  if (field) add(field, area)
}

function onPick(field: Field) {
  if (field.count) add(field, 'values')
  else {
    menuFor.value = menuFor.value === fieldKey(field) ? '' : fieldKey(field)
    void loadSamples(field)
  }
}

// Em "Comparar com", uma quantidade vira outra medida; uma coluna, as cores.
const dropArea = (field: Field, area: Area): Area => (area === 'legend' && field.count ? 'values' : area)

function onDrop(area: Area) {
  if (dragged.value) add(dragged.value, dropArea(dragged.value, area))
  dragged.value = null
  dropTarget.value = ''
}

function removeValue(index: number) {
  values.value = values.value.filter((_, item) => item !== index)
  // O filtro padrão sem a medida da tabela dele não vale mais em nada; sai junto, para a frase não mentir.
  filters.value = filters.value.filter(filter => (filter.shortcut ? periodViews.value.length > 0 : !filter.own || values.value.some(value => value.view === filter.view)))
}

function clearAll() {
  x.value = null
  legend.value = null
  values.value = []
  filters.value = []
  chosenKind.value = ''
  editingWidgetId.value = null
  editingWidgetTitle.value = ''
}

function toggleFolder(name: string) {
  expanded.value = expanded.value.includes(name) ? expanded.value.filter(item => item !== name) : [...expanded.value, name]
}

// Passar o mouse pela árvore não dispara uma consulta por campo; só quando o mouse para nele.
function hoverSamples(field: Field | null) {
  clearTimeout(hoverTimer)
  if (field) hoverTimer = setTimeout(() => void loadSamples(field), 300)
}

// Consulta em andamento por coluna: quem chega depois espera a mesma; falhou, a próxima tenta de novo.
const samplesLoading = new Map<string, Promise<void>>()
function loadSamples(field: Field): Promise<void> {
  const key = `${field.view}.${field.column}`
  if (field.count || samples.value[key]) return Promise.resolve()
  if (!samplesLoading.has(key)) {
    samplesLoading.set(key, call<{ values: Array<{ value: DataValue; count: number }>; multi?: boolean }>('explorer.values', {
      contexto_id: props.contextoId, view: field.view, column: field.column
    }).then(data => {
      samples.value = { ...samples.value, [key]: data.values }
      if (data.multi) multi.value = { ...multi.value, [key]: true }
    }).catch(() => {
      // Sem os exemplos, a coluna continua utilizável: o filtro aceita digitar o valor.
    }).finally(() => samplesLoading.delete(key)))
  }
  return samplesLoading.get(key)!
}
// Colunas flag_ guardam 0/1; na tela, Sim/Não.
const valueText = (field: Field, item: string) => (field.column.startsWith('flag_') ? ({ '1': 'Sim', '0': 'Não' }[item] ?? item) : item)
const samplesOf = (field: Field) => samples.value[`${field.view}.${field.column}`] ?? []
const exampleText = (field: Field) => samplesOf(field).slice(0, 3).map(item => valueText(field, String(item.value))).join(', ')
const fieldTitle = (field: Field) => (field.count ? 'Clique para contar' : exampleText(field) ? `${field.label}. Exemplos: ${exampleText(field)}` : field.label)
const filterChoices = (filter: FilterField) => samplesOf(filter)
  .map(item => String(item.value))
  .filter(item => item.toLocaleLowerCase('pt-BR').includes(filter.search.toLocaleLowerCase('pt-BR')))

/** "Só estes valores" da coluna comparada: é um filtro "é um destes" nessa coluna. */
const onlyFilter = (field: Field) => filters.value.find(item => item.view === field.view && item.column === field.column && item.op === 'eq')
function toggleOnly(field: Field, item: string) {
  const filter = onlyFilter(field)
  if (!filter) {
    filters.value = [...filters.value, { ...field, op: 'eq', value: '', value2: '', values: [item], search: '' }]
    return
  }
  toggleFilterValue(filter, item)
  if (!filter.values.length && !filter.value) filters.value = filters.value.filter(other => other !== filter)
}

// Filtro padrão editado passa a valer para todas as medidas, se todas alcançam a coluna; senão o núcleo daria 400 nas outras.
function unown(filter: FilterField) {
  if (filter.own && !filter.shortcut && measureViews.value.every(view => reaches(filter, view))) filter.own = false
}

function toggleFilterValue(filter: FilterField, item: string) {
  unown(filter)
  filter.values = filter.values.includes(item) ? filter.values.filter(value => value !== item) : [...filter.values, item]
}

function applyExample(example: Example) {
  const find = (view: string, column?: string) => allFields.value.find(field => field.view === view && (column ? field.column === column && !field.count : field.count))
  x.value = null
  legend.value = null
  filters.value = []
  values.value = []
  chosenKind.value = ''
  editingWidgetId.value = null
  editingWidgetTitle.value = ''
  for (const item of example.values) {
    const field = find(item.view, item.column)
    if (field) {
      values.value = [...values.value, { ...field, agg: item.agg ?? 'count_distinct' }]
      void addDefaultFilter(field.view)
    }
  }
  const xField = find(...example.x)
  if (xField) add(xField, 'x')
  const legendField = example.legend && find(...example.legend)
  if (legendField) add(legendField, 'legend')
}
const examples = computed(() => EXAMPLES.filter(example => [...example.values.map(item => item.view), example.x[0], example.legend?.[0]]
  .every(view => !view || props.tables.some(table => table.name === view))))

function focusStep(area: Area) {
  highlighted.value = area
  void nextTick(() => document.getElementById(`builder-step-${area}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
  clearTimeout(highlightTimer)
  highlightTimer = setTimeout(() => { highlighted.value = '' }, 1500)
}

const optionsFor = (area: Area) => folders.value.flatMap(folder => folder.fields
  .filter(field => !field.count && canAdd(field, area))
  .map(field => ({ value: fieldKey(field), label: `${field.label}`, description: folder.label })))

const filterReady = (filter: FilterField) => {
  if (filter.op === 'empty' || filter.op === 'not_empty') return true
  if (filter.op === 'period') {
    if (filter.period === 'last') return Number.isInteger(filter.n) && filter.n! >= 1 && filter.n! <= 120
    return filter.period === 'years' ? filter.values.length > 0 : filter.period === 'range' ? !!filter.value && !!filter.value2 : !!filter.period
  }
  if (['eq', 'not_in', 'includes'].includes(filter.op)) return filter.values.length > 0 || !!filter.value.trim()
  return filter.op === 'between' ? !!filter.value.trim() && !!filter.value2.trim() : !!filter.value.trim()
}
const filterParams = (filter: FilterField, view: string, column: string) => ({
  view, column, op: filter.op, value: filter.value, value2: filter.value2, values: filter.values, own: !!filter.own,
  period: filter.period ?? 'this_year', n: filter.n ?? 1, unit: filter.unit ?? 'month', end_column: filter.active ? endColumn(view, column) : ''
})
const request = computed(() => (values.value.length ? {
  contexto_id: props.contextoId,
  x: x.value && { view: x.value.view, column: x.value.column, label: x.value.label },
  legend: legend.value && { view: legend.value.view, column: legend.value.column },
  values: values.value.map(value => ({ view: value.view, column: value.column, agg: value.agg, label: valueLabel(value) })),
  // O atalho Período vira um filtro por tabela medida, cada um na data dela.
  filters: filters.value.filter(filterReady).flatMap(filter => (filter.shortcut
    ? periodViews.value.map(view => filterParams(filter, view, periodColumn(view)!))
    : [filterParams(filter, filter.view, filter.column)])),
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
// As tabelas chegam depois da montagem: a primeira pasta abre quando elas chegam.
watch(() => props.tables, tables => {
  if (!expanded.value.length && tables[0]) expanded.value = [tables[0].name]
}, { immediate: true })

watch(() => props.contextoId, () => {
  x.value = null
  legend.value = null
  values.value = []
  filters.value = []
  samples.value = {}
  multi.value = {}
})
onBeforeUnmount(() => {
  clearTimeout(timer)
  clearTimeout(highlightTimer)
  clearTimeout(hoverTimer)
})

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
const comparing = computed(() => (chart.value?.series.length ?? 0) > 1 && ['bar', 'horizontal_bar'].includes(apexType.value))
const compareField = computed(() => legend.value ?? (values.value.length > 1 ? x.value : null))
const tableColumns = computed(() => result.value?.columns.map(name => ({ name, type: '' })) ?? [])
// Pizza com muitas fatias fica ilegível: entram as maiores e o resto vira "Outros".
const PIE_MAX = 8
const shown = computed(() => Math.max(1, kind.value === 'pie' ? Math.min(limit.value || 1, PIE_MAX) : limit.value || 1))
// Tons bem diferentes entre si, para dar para comparar as séries lado a lado.
const COMPARE_COLORS = ['#2B7A42', '#d97706', '#0284c7', '#7c3aed', '#C50707', '#0d9488', '#db2777', '#65a30d']
// Mesmos ícones e limites do gráfico do chat (ChatMessageBubble).
const KIND_ICONS: Partial<Record<Kind, Component>> = { bar: BarChart2, horizontal_bar: BarChartHorizontal, line: TrendingUp, area: AreaChart, pie: PieChart, matrix: Table2, card: Hash }
const apexKind = computed(() => kind.value.replace('_stacked', '') as Kind)
// Trocar de tipo mantém o "Empilhado" do passo 3 quando o novo tipo também empilha.
const pickKind = (value: Kind) => {
  const stacked = `${value}_stacked` as Kind
  chosenKind.value = kind.value.endsWith('_stacked') && kindOptions.value.some(option => option.value === stacked) ? stacked : value
}
const limitOptions = computed<Array<number | 'all'>>(() => [...[5, 10, 15].filter(n => n < (result.value?.rows.length ?? 0)), 'all'])
const activeLimit = computed<number | 'all'>(() => (limit.value < (result.value?.rows.length ?? 0) ? limit.value : 'all'))
const sortOptions = [{ value: 'value', label: 'Maior valor' }, { value: 'label', label: 'Ordem do grupo' }]
const formatCard = (value: DataValue) => (typeof value === 'number' ? value.toLocaleString('pt-BR', { maximumFractionDigits: 2 }) : String(value ?? '—'))

const monthText = (value: string) => value.split('-').slice(0, 3).reverse().join('/')
function periodText(filter: FilterField): string {
  const text = filter.period === 'this_year' ? 'neste ano'
    : filter.period === 'last_year' ? 'no ano passado'
      : filter.period === 'last' ? `nos últimos ${filter.n} ${UNITS[filter.unit ?? 'month'][filter.n === 1 ? 0 : 1]}`
        : filter.period === 'years' ? `em ${filter.values.slice().sort().join(', ')}`
          : `de ${monthText(filter.value)} a ${monthText(filter.value2)}`
  return filter.active && hasEnd(filter) ? `${text} (ativos no período)` : text
}
/** O que o filtro pede, sem o nome da coluna: vai no resumo do filtro fechado e na frase. */
function filterValue(filter: FilterField): string {
  if (!filterReady(filter)) return 'escolha o valor'
  if (filter.op === 'period') return periodText(filter)
  if (filter.op === 'empty' || filter.op === 'not_empty' || filter.op === 'contains' || filter.op === 'not_contains') {
    return filter.op.endsWith('empty') ? OPS[filter.op] : `${OPS[filter.op]} "${filter.value}"`
  }
  if (filter.op === 'between') return `entre ${filter.value} e ${filter.value2}`
  if (filter.op === 'gt' || filter.op === 'lt') return `${opOptions(filter).find(option => option.value === filter.op)?.label} ${kindOf(filter) === 'date' ? monthText(filter.value) : filter.value}`
  const list = filter.values.length ? filter.values.map(item => valueText(filter, item)).join(', ') : filter.value
  return filter.op === 'eq' ? `é ${list}` : filter.op === 'includes' ? `inclui ${list}` : `não é ${list}`
}
const filterText = (filter: FilterField) => `${filter.label} ${filterValue(filter)}`
/** A frase que explica o gráfico, em pedaços que levam ao passo correspondente. */
const sentence = computed(() => {
  if (!values.value.length) return []
  const parts: Array<{ text: string; area?: Area }> = [{ text: values.value.map(valueLabel).join(' e '), area: 'values' }]
  if (x.value) parts.push({ text: ' por ' }, { text: x.value.label.toLowerCase(), area: 'x' })
  if (legend.value) parts.push({ text: ', comparando por ' }, { text: legend.value.label.toLowerCase(), area: 'legend' })
  const ready = filters.value.filter(filterReady)
  if (ready.length) parts.push({ text: ', só onde ' }, { text: ready.map(filterText).join(' e '), area: 'filters' })
  return parts
})
const crossesViews = computed(() => new Set([...measureViews.value, ...dims.value.map(dim => dim.view)]).size > 1)
const showsNoValue = computed(() => !!chart.value?.categories.includes('Sem valor'))

const sqlCopied = ref(false)
async function copySql() {
  const sql = result.value?.sql
  if (!sql) return
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(sql)
  } else {
    // mesmo truque de textarea escondida do copySqlToClipboard (ChatMessageBubble.vue), para contexto não seguro
    const textArea = document.createElement('textarea')
    textArea.value = sql
    textArea.style.position = 'absolute'
    textArea.style.left = '-999999px'
    document.body.appendChild(textArea)
    textArea.select()
    document.execCommand('copy')
    textArea.remove()
  }
  sqlCopied.value = true
  setTimeout(() => { sqlCopied.value = false }, 2000)
}

function openPin() {
  pinTitle.value = (editingWidgetId.value && editingWidgetTitle.value)
    ? editingWidgetTitle.value
    : sentence.value.map(part => part.text).join('').slice(0, 80)
  pinOpen.value = true
}

function loadSavedConfig(config: SavedChartBuilderConfig, editing?: { widgetId?: string; title?: string }) {
  editingWidgetId.value = editing?.widgetId ?? null
  editingWidgetTitle.value = editing?.title?.trim() ?? ''
  pinned.value = false
  chartRenderKey.value += 1
  const findField = (view: string, column: string, count?: boolean) =>
    allFields.value.find(field => field.view === view && field.column === column && Boolean(field.count) === Boolean(count))
    ?? allFields.value.find(field => field.view === view && (count ? field.count : field.column === column && !field.count))

  x.value = null
  legend.value = null
  values.value = []
  filters.value = []

  values.value = config.values
    .map(item => {
      const field = findField(item.view, item.column, item.count)
      return field ? ({ ...field, agg: item.agg as Agg } as ValueField) : null
    })
    .filter((item): item is ValueField => item !== null)

  if (config.x) {
    const xField = findField(config.x.view, config.x.column, false)
    if (xField) x.value = xField
  }
  if (config.legend) {
    const legendField = findField(config.legend.view, config.legend.column, false)
    if (legendField) legend.value = legendField
  }

  filters.value = config.filters
    .map(item => {
      const field = findField(item.view, item.column, false)
      if (!field) return null
      return {
        ...field,
        label: item.shortcut ? 'Período' : field.label,
        op: item.op as Op,
        value: item.value ?? '',
        value2: item.value2 ?? '',
        values: Array.isArray(item.values) ? [...item.values] : [],
        search: '',
        own: item.own,
        shortcut: item.shortcut,
        open: false,
        period: item.period as Period | undefined,
        n: item.n,
        unit: item.unit as Unit | undefined,
        rangeKind: item.rangeKind
      } as FilterField
    })
    .filter((item): item is FilterField => item !== null)

  chosenKind.value = (config.chosenKind || '') as Kind | ''
  limit.value = Number.isFinite(config.limit) ? config.limit : 10
  sort.value = config.sort === 'label' ? 'label' : 'value'

  // Carrega amostras em segundo plano para os filtros restaurados ficarem prontos para edição.
  filters.value.forEach(filter => { void loadSamples(filter) })
  if (legend.value) void loadSamples(legend.value)
}

onActivated(() => {
  // Remonta o ApexCharts ao retornar de <KeepAlive> para evitar updateOptions em SVG desconectado.
  chartRenderKey.value += 1
})

defineExpose({ loadSavedConfig })

async function savePin() {
  if (!result.value) return
  pinning.value = true
  // O painel não tem barras empilhadas: fixa como barras; a matriz é a tabela do resultado.
  const type = kind.value === 'card' ? 'metric_card' : kind.value === 'matrix' ? 'table' : apexType.value
  const savedConfig: SavedChartBuilderConfig = {
    values: values.value.map(item => ({ view: item.view, column: item.column, agg: item.agg, count: item.count })),
    x: x.value ? { view: x.value.view, column: x.value.column } : null,
    legend: legend.value ? { view: legend.value.view, column: legend.value.column } : null,
    filters: filters.value.map(item => ({
      view: item.view,
      column: item.column,
      op: item.op,
      value: item.value,
      value2: item.value2,
      values: [...item.values],
      own: item.own,
      shortcut: item.shortcut,
      period: item.period,
      n: item.n,
      unit: item.unit,
      rangeKind: item.rangeKind
    })),
    chosenKind: chosenKind.value || kind.value,
    limit: limit.value,
    sort: sort.value
  }
  try {
    if (editingWidgetId.value) {
      await updateWidget(editingWidgetId.value, {
        title: pinTitle.value,
        sql_validated: result.value.sql,
        chart_type: type,
        limit_rows: shown.value,
      })
      saveExplorerChartConfig(editingWidgetId.value, savedConfig)
      editingWidgetTitle.value = pinTitle.value
    } else {
      const created = await createWidget({
        title: pinTitle.value,
        question_original: pinTitle.value,
        sql_validated: result.value.sql,
        contexto: props.contextoId,
        chart_type: type,
        limit_rows: shown.value,
        grid_w: type === 'metric_card' ? 4 : 6,
        grid_h: type === 'metric_card' ? 6 : type === 'table' ? 8 : 12,
        grid_x: 0,
        grid_y: 0,
        size: 'medium'
      })
      if (created?.id) {
        saveExplorerChartConfig(created.id, savedConfig)
      }
    }
    pinned.value = true
    pinOpen.value = false
  } catch {
    error.value = editingWidgetId.value
      ? 'Não foi possível atualizar o card no painel.'
      : 'Não foi possível fixar no painel.'
  } finally {
    pinning.value = false
  }
}

const chipClass = 'flex min-w-0 items-start gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-2.5 py-1.5 text-sm text-text-primary'
const inputClass = 'min-h-[34px] w-full min-w-0 rounded-lg border border-border-subtle bg-surface px-2.5 py-1.5 text-xs text-text-primary placeholder:text-text-muted focus:border-[var(--brand-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--brand-primary)]/20 dark:focus:border-[#68d388]'
const pillClass = 'rounded-full border border-border-subtle px-2.5 py-1 text-xs text-text-secondary transition-colors hover:border-[var(--brand-primary)]/50 hover:text-text-primary'
const pillOnClass = 'rounded-full border border-[var(--brand-primary)] bg-[var(--brand-primary)]/10 px-2.5 py-1 text-xs font-semibold text-accent'
const removeClass = 'mt-0.5 shrink-0 rounded p-0.5 text-text-muted hover:text-text-primary'
</script>

<template>
  <!-- Mede a largura da área, não da janela: com a barra lateral aberta, 3 colunas espremiam o gráfico. Médio: gráfico à esquerda, tabelas e passos empilhados à direita. -->
  <div class="@container">
  <div class="grid grid-cols-1 items-start gap-5 @3xl:grid-cols-[minmax(0,1fr)_300px] @6xl:grid-cols-[260px_minmax(0,1fr)_320px]">
    <aside class="rounded-xl border border-border-subtle bg-surface p-3 shadow-card @3xl:col-start-2 @3xl:row-start-1 @6xl:sticky @6xl:top-4 @6xl:col-start-1" aria-label="Tabelas e colunas">
      <p class="eyebrow mb-1 px-1.5">Tabelas e colunas</p>
      <p class="mb-2 px-1.5 text-xs text-text-muted">Clique numa coluna ou arraste para os passos à direita. As colunas apagadas não cruzam com o que você mede.</p>
      <ul class="max-h-[40vh] space-y-0.5 overflow-y-auto overscroll-contain pr-1 @6xl:max-h-[70vh]" role="tree" aria-label="Tabelas">
        <li v-for="folder in folders" :key="folder.name" role="treeitem" :aria-expanded="expanded.includes(folder.name)">
          <button
            type="button"
            class="flex w-full items-start gap-1.5 rounded-md px-1.5 py-1.5 text-left text-sm font-medium text-text-primary transition-colors hover:bg-[var(--conv-hover)]"
            @click="toggleFolder(folder.name)"
          >
            <ChevronRight :size="14" :class="['mt-0.5 shrink-0 text-text-muted transition-transform', expanded.includes(folder.name) ? 'rotate-90' : '']" aria-hidden="true" />
            <component :is="expanded.includes(folder.name) ? FolderOpen : Folder" :size="15" class="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
            <span class="min-w-0">
              {{ folder.label }}
              <span v-if="folderLink(folder.name)" class="mt-0.5 flex items-center gap-1 text-xs font-normal text-accent">
                <Link2 :size="11" aria-hidden="true" />{{ folderLink(folder.name) }}
              </span>
            </span>
          </button>
          <div v-if="expanded.includes(folder.name)" class="ml-4 border-l border-border-subtle pl-1.5">
            <p class="px-1.5 pb-1 text-xs text-text-muted">Cada linha é {{ folder.row }}.</p>
            <ul role="group">
              <li v-for="field in folder.fields" :key="fieldKey(field)" role="none">
                <button
                  type="button"
                  draggable="true"
                  :aria-expanded="field.count ? undefined : menuFor === fieldKey(field)"
                  :class="[
                    'flex w-full cursor-grab items-start gap-1.5 rounded-md px-1.5 py-1 text-left text-xs transition-colors hover:bg-[var(--conv-hover)] active:cursor-grabbing',
                    field.count ? 'font-medium text-text-primary' : 'text-text-secondary',
                    values.length && !field.count && !canAdd(field, 'x') && !canAdd(field, 'filters') ? 'opacity-40' : ''
                  ]"
                  :title="fieldTitle(field)"
                  @mousedown="pressedField = field"
                  @mouseup="pressedField = null"
                  @click="pressedField = null; onPick(field)"
                  @mouseenter="hoverSamples(field)"
                  @mouseleave="hoverSamples(null)"
                  @dragstart="dragged = pressedField ?? field; pressedField = null"
                  @dragend="dragged = null; pressedField = null; dropTarget = ''"
                >
                  <component :is="field.count ? Sigma : field.time ? Calendar : field.numeric ? Hash : Type" :size="13" class="mt-0.5 shrink-0 text-text-muted" aria-hidden="true" />
                  <span class="min-w-0 break-words">{{ field.label }}</span>
                </button>
                <div v-if="menuFor === fieldKey(field)" class="my-1 ml-5 grid gap-0.5 rounded-lg border border-border-subtle bg-surface-elevated p-1" role="group" :aria-label="`Usar ${field.label} em`">
                  <p v-if="exampleText(field)" class="px-2 pb-1 pt-0.5 text-xs text-text-muted">Exemplos: {{ exampleText(field) }}</p>
                  <button
                    v-for="step in STEPS"
                    :key="step.id"
                    type="button"
                    :disabled="!canAdd(field, step.id)"
                    class="rounded-md px-2 py-1 text-left text-xs text-text-secondary transition-colors hover:bg-surface hover:text-text-primary disabled:cursor-not-allowed disabled:opacity-40"
                    @click="add(field, step.id)"
                  >
                    {{ step.label.replace(' (opcional)', '') }}
                  </button>
                </div>
              </li>
            </ul>
          </div>
        </li>
      </ul>
    </aside>

    <section class="min-w-0 overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-sm @3xl:col-start-1 @3xl:row-span-2 @3xl:row-start-1 @6xl:col-start-2" aria-label="Gráfico montado">
      <div class="space-y-3 border-b border-border-subtle p-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div v-if="sentence.length" class="min-w-0 flex-1">
            <p class="text-base text-text-primary" aria-label="O que o gráfico mostra">
              <template v-for="(part, index) in sentence" :key="index">
                <button
                  v-if="part.area"
                  type="button"
                  class="rounded font-semibold text-accent underline decoration-dotted underline-offset-4 hover:decoration-solid"
                  :title="`Trocar em “${STEPS.find(step => step.id === part.area)?.label}”`"
                  @click="focusStep(part.area)"
                >{{ part.text }}</button>
                <span v-else>{{ part.text }}</span>
              </template>
            </p>
          </div>
          <div class="flex shrink-0 flex-wrap items-center gap-3">
            <p class="flex items-center gap-2 text-sm text-text-secondary" role="status" aria-live="polite">
              <Loader2 v-if="loading" :size="14" class="animate-spin" aria-hidden="true" />
              <template v-if="result && values.length">
                {{ x ? `${result.rows.length.toLocaleString('pt-BR')} ${result.rows.length === 1 ? 'grupo' : 'grupos'}` : 'Resultado' }}
                <span v-if="result.truncated" class="text-text-muted">· mostrando os primeiros 1.000</span>
                <span v-if="result.legend_truncated" class="text-text-muted">· só as 12 cores maiores</span>
              </template>
              <template v-else-if="!values.length">Comece por um exemplo ou pelo passo 1 à direita</template>
            </p>
            <button v-if="result && values.length" type="button" class="btn-secondary flex items-center gap-1.5 text-xs" :disabled="pinned || !result.rows.length" @click="openPin">
              <Check v-if="pinned" :size="14" aria-hidden="true" />
              <Pin v-else :size="14" aria-hidden="true" />
              {{ editingWidgetId ? (pinned ? 'Card atualizado' : 'Atualizar card') : (pinned ? 'Fixado no Meu Painel' : 'Fixar no Meu Painel') }}
            </button>
          </div>
        </div>
        <!-- Mesma barra do gráfico do chat: quantos mostrar à esquerda, tipo de gráfico à direita. -->
        <div v-if="result && values.length" class="flex flex-wrap items-center justify-between gap-2">
          <div v-if="x && kind !== 'card'" class="flex flex-wrap items-center gap-1.5 text-xs text-text-secondary">
            <template v-if="result.rows.length > 5 && kind !== 'pie'">
              <span class="font-medium">Exibir</span>
              <button
                v-for="option in limitOptions"
                :key="String(option)"
                type="button"
                :class="[
                  'rounded-full border px-2.5 py-0.5 font-semibold transition-colors cursor-pointer',
                  activeLimit === option
                    ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white'
                    : 'border-border-subtle bg-surface-elevated hover:border-accent/50'
                ]"
                :aria-pressed="activeLimit === option"
                @click="limit = option === 'all' ? result.rows.length : option"
              >
                {{ option === 'all' ? `Todos (${result.rows.length.toLocaleString('pt-BR')})` : option }}
              </button>
            </template>
            <ExplorerSelect id="builder-sort" :model-value="sort" :options="sortOptions" size="sm" class="ml-1 w-40" @update:model-value="sort = $event as 'value' | 'label'" />
          </div>
          <div v-else />
          <div
            class="flex items-center gap-1 rounded-lg border border-border-subtle bg-surface-elevated/45 p-1 dark:border-white/[0.06] dark:bg-white/5"
            role="group"
            aria-label="Tipo de gráfico"
          >
            <button
              v-for="option in kindOptions.filter(item => !item.value.endsWith('_stacked'))"
              :key="option.value"
              type="button"
              :class="[
                'cursor-pointer rounded-md p-1.5 transition-all',
                apexKind === option.value
                  ? 'border border-border-subtle bg-surface text-primary shadow-premium dark:bg-slate-700 dark:text-white'
                  : 'border border-transparent text-text-secondary hover:bg-surface/60 hover:text-primary dark:hover:text-white'
              ]"
              :title="option.label"
              :aria-label="option.label"
              :aria-pressed="apexKind === option.value"
              @click="pickKind(option.value)"
            >
              <component :is="KIND_ICONS[option.value]" class="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      <p v-if="error" role="alert" class="m-4 rounded-xl bg-red-600 p-4 text-sm font-medium text-white">{{ error }}</p>
      <div v-else-if="!values.length" class="px-6 py-10">
        <div class="mx-auto max-w-xl text-center text-text-muted">
          <BarChart2 :size="36" :stroke-width="1.5" class="mx-auto" aria-hidden="true" />
          <p class="mt-3 font-medium text-primary">Monte um gráfico respondendo os passos à direita</p>
          <p class="mt-1 text-sm">Ou comece por um destes exemplos e mude o que quiser:</p>
        </div>
        <div class="mx-auto mt-5 grid max-w-2xl gap-2 sm:grid-cols-2">
          <button
            v-for="example in examples"
            :key="example.title"
            type="button"
            class="flex h-full items-center justify-center gap-2 rounded-lg border border-border-subtle bg-surface-elevated px-3 py-2.5 text-center text-sm text-text-primary transition-colors hover:border-[var(--brand-primary)]/50"
            @click="applyExample(example)"
          >
            <Sparkles :size="15" class="shrink-0 text-accent" aria-hidden="true" />
            <span class="max-w-[26ch] text-balance">{{ example.title }}</span>
          </button>
        </div>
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
        <DataTable v-else-if="kind === 'matrix'" :rows="result.rows.slice(0, shown)" :columns="tableColumns" />
        <div v-else-if="chart" class="p-4">
          <ChatResultChart
            :key="chartRenderKey"
            :chart="chart"
            :type="apexType"
            :stacked="kind.endsWith('_stacked')"
            :row-limit="shown"
            :colors="COMPARE_COLORS"
            no-animation
          />
          <p v-if="kind === 'pie' && result.rows.length > PIE_MAX" class="mt-2 text-xs text-text-muted">
            Na pizza entram as {{ PIE_MAX }} maiores fatias; o resto vira “Outros”. Para ver todos, use barras.
          </p>
        </div>
        <p v-if="showsNoValue" class="flex items-start gap-1.5 border-t border-border-subtle px-4 py-3 text-xs text-text-muted">
          <Info :size="14" class="mt-px shrink-0" aria-hidden="true" />
          <span>
            “Sem valor” reúne os registros sem {{ x?.label.toLowerCase() }}{{ crossesViews ? ', inclusive os que não se ligam à tabela dessa coluna' : '' }}.
          </span>
        </p>
        <div v-if="result.sql" class="border-t border-border-subtle px-4 py-3">
          <div class="mb-1.5 flex items-center justify-between gap-2">
            <p class="eyebrow">SQL desta consulta</p>
            <button type="button" class="flex items-center gap-1.5 rounded-md px-2 py-1 text-xs text-text-secondary transition-colors hover:bg-[var(--conv-hover)] hover:text-text-primary" @click="copySql">
              <Check v-if="sqlCopied" :size="13" aria-hidden="true" />
              <Copy v-else :size="13" aria-hidden="true" />
              {{ sqlCopied ? 'Copiado' : 'Copiar SQL' }}
            </button>
          </div>
          <pre class="max-h-48 overflow-auto overscroll-contain whitespace-pre-wrap break-words rounded-lg bg-surface-elevated p-3 font-mono text-xs text-text-secondary">{{ result.sql }}</pre>
        </div>
      </div>
    </section>

    <aside class="space-y-2.5 rounded-xl border border-border-subtle bg-surface p-3.5 shadow-card @3xl:col-start-2 @3xl:row-start-2 @6xl:sticky @6xl:top-4 @6xl:col-start-3 @6xl:row-start-1" aria-label="Montagem do gráfico">
      <div class="flex items-center justify-between gap-2">
        <p class="eyebrow">Montagem do gráfico</p>
        <button
          v-if="values.length || x || filters.length"
          type="button"
          class="flex items-center gap-1 rounded-md px-2 py-1 text-xs text-red-600 transition-colors hover:bg-red-500/10 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300"
          title="Recomeçar o gráfico: tira Eixo Y, Eixo X, Comparar com e Filtros e volta aos exemplos"
          @click="clearAll"
        >
          <X :size="13" aria-hidden="true" />
          Limpar tudo
        </button>
      </div>
      <div
        v-for="(step, index) in STEPS"
        :id="`builder-step-${step.id}`"
        :key="step.id"
        :class="[
          'rounded-lg border p-2.5 transition-colors',
          dropTarget === step.id || highlighted === step.id ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)]/5' : 'border-border-subtle',
          step.id !== 'values' && !values.length ? 'opacity-50' : ''
        ]"
        role="group"
        :aria-label="step.label"
        @dragover.prevent="dropTarget = dragged && canAdd(dragged, dropArea(dragged, step.id)) ? step.id : ''"
        @dragleave="dropTarget = ''"
        @drop.prevent="onDrop(step.id)"
      >
        <p class="flex items-center gap-2 text-sm font-semibold text-text-primary">
          <span class="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--brand-primary)] text-xs text-white">{{ index + 1 }}</span>
          {{ step.label }}
        </p>
        <p class="mb-2 mt-0.5 pl-7 text-xs text-text-muted">{{ step.hint }}</p>

        <div v-if="step.id === 'values'" class="space-y-1.5">
          <div v-for="(value, position) in values.slice(0, 1)" :key="position" :class="[chipClass, 'flex-col']">
            <div class="flex w-full items-start gap-2">
              <span class="min-w-0 flex-1 break-words">
                {{ value.label }}
                <span class="block text-xs text-text-muted">{{ folderLabel(value.view) }}</span>
              </span>
              <button type="button" :class="removeClass" :aria-label="`Remover ${valueLabel(value)}`" @click="removeValue(position)"><X :size="13" aria-hidden="true" /></button>
            </div>
            <ExplorerSelect
              v-if="!value.count"
              :id="`builder-agg-${position}`"
              :model-value="value.agg"
              :options="aggOptions(value)"
              size="sm"
              class="w-full"
              @update:model-value="value.agg = $event as Agg"
            />
          </div>
          <div v-if="!values.length" class="flex flex-wrap gap-1.5">
            <button
              v-for="folder in folders.filter(item => canAdd(item.fields[0], 'values'))"
              :key="folder.name"
              type="button"
              class="rounded-full border border-border-subtle px-2.5 py-1 text-xs text-text-secondary transition-colors hover:border-[var(--brand-primary)]/50 hover:text-text-primary"
              @click="add(folder.fields[0], 'values')"
            >
              + {{ folder.fields[0].label.replace('Quantidade de ', '') }}
            </button>
          </div>
        </div>

        <template v-else-if="step.id === 'x'">
          <div v-if="x" :class="chipClass">
            <span class="min-w-0 flex-1 break-words">{{ x.label }}<span class="block text-xs text-text-muted">{{ folderLabel(x.view) }}</span></span>
            <button type="button" :class="removeClass" :aria-label="`Remover ${x.label}`" @click="x = null; legend = null"><X :size="13" aria-hidden="true" /></button>
          </div>
          <ExplorerSelect v-else-if="values.length" id="builder-pick-x" model-value="" :options="optionsFor('x')" placeholder="Escolha a coluna" size="sm" @update:model-value="addFromSelect($event, 'x')" />
        </template>

        <div v-else-if="step.id === 'legend'" class="space-y-1.5">
          <div v-for="(value, position) in values.slice(1)" :key="position" :class="[chipClass, 'flex-col']">
            <div class="flex w-full items-start gap-2">
              <span class="min-w-0 flex-1 break-words">
                {{ value.label }}
                <span class="block text-xs text-text-muted">{{ folderLabel(value.view) }}</span>
              </span>
              <button type="button" :class="removeClass" :aria-label="`Remover ${valueLabel(value)}`" @click="removeValue(position + 1)"><X :size="13" aria-hidden="true" /></button>
            </div>
            <ExplorerSelect
              v-if="!value.count"
              :id="`builder-agg-${position + 1}`"
              :model-value="value.agg"
              :options="aggOptions(value)"
              size="sm"
              class="w-full"
              @update:model-value="value.agg = $event as Agg"
            />
          </div>
          <div v-if="legend" :class="chipClass">
            <span class="min-w-0 flex-1 break-words">{{ legend.label }}<span class="block text-xs text-text-muted">{{ folderLabel(legend.view) }}</span></span>
            <button type="button" :class="removeClass" :aria-label="`Remover ${legend.label}`" @click="legend = null"><X :size="13" aria-hidden="true" /></button>
          </div>
          <template v-else-if="x">
            <p class="text-xs text-text-muted">Outra medida (pode ser de outra tabela)</p>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="folder in folders.filter(item => canAdd(item.fields[0], 'values'))"
                :key="folder.name"
                type="button"
                class="rounded-full border border-border-subtle px-2.5 py-1 text-xs text-text-secondary transition-colors hover:border-[var(--brand-primary)]/50 hover:text-text-primary"
                @click="add(folder.fields[0], 'values')"
              >
                + {{ folder.fields[0].label.replace('Quantidade de ', '') }}
              </button>
            </div>
            <template v-if="values.length === 1">
              <p class="text-xs text-text-muted">Ou separar por uma coluna</p>
              <ExplorerSelect id="builder-pick-legend" model-value="" :options="optionsFor('legend')" placeholder="Escolha a coluna" size="sm" @update:model-value="addFromSelect($event, 'legend')" />
            </template>
          </template>
          <template v-if="compareField && samplesOf(compareField).length">
            <p class="pt-1 text-xs text-text-muted">Só estes valores de {{ compareField.label.toLowerCase() }} (nenhum marcado = todos):</p>
            <div class="max-h-36 space-y-0.5 overflow-y-auto overscroll-contain">
              <label v-for="item in samplesOf(compareField).map(sample => String(sample.value))" :key="item" class="flex cursor-pointer items-start gap-2 rounded px-1 py-0.5 text-xs text-text-secondary hover:bg-surface">
                <input type="checkbox" class="explorer-check mt-px" :checked="!!onlyFilter(compareField)?.values.includes(item)" @change="toggleOnly(compareField, item)" />
                <span class="min-w-0 break-words">{{ valueText(compareField, item) }}</span>
              </label>
            </div>
          </template>
          <div v-if="comparing" class="flex gap-1 rounded-lg bg-surface-elevated p-1" role="group" aria-label="Como comparar">
            <button
              v-for="option in [{ stacked: false, label: 'Lado a lado' }, { stacked: true, label: 'Empilhado' }]"
              :key="option.label"
              type="button"
              :aria-pressed="kind.endsWith('_stacked') === option.stacked"
              :class="['flex-1 rounded-md px-2 py-1 text-xs transition-colors', kind.endsWith('_stacked') === option.stacked ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
              @click="chosenKind = (option.stacked ? `${apexType}_stacked` : apexType) as Kind"
            >
              {{ option.label }}
            </button>
          </div>
        </div>

        <div v-else class="space-y-2">
          <div v-if="values.length && (periodViews.length || shortcutFields.length)" class="flex flex-wrap gap-1.5" role="group" aria-label="Atalhos de filtro">
            <button
              v-if="periodViews.length && !filters.some(filter => filter.shortcut)"
              type="button"
              :class="pillClass"
              @click="addPeriod"
            >
              + Período
            </button>
            <button v-for="field in shortcutFields" :key="fieldKey(field)" type="button" :class="pillClass" @click="add(field, 'filters')">
              + {{ field.label }}
            </button>
          </div>
          <div v-for="(filter, position) in filters" :key="position" class="rounded-lg border border-border-subtle bg-surface-elevated p-2">
            <div class="flex items-start gap-2 text-sm text-text-primary">
              <button
                type="button"
                class="flex min-w-0 flex-1 items-start gap-1.5 text-left"
                :aria-expanded="!!filter.open"
                :aria-label="`${filter.open ? 'Fechar' : 'Abrir'} filtro de ${filter.label}`"
                @click="filter.open = !filter.open"
              >
                <ChevronRight :size="14" :class="['mt-0.5 shrink-0 text-text-muted transition-transform', filter.open ? 'rotate-90' : '']" aria-hidden="true" />
                <span class="min-w-0 break-words">
                  {{ filter.label }} <span :class="filterReady(filter) ? 'text-accent' : 'text-text-muted'">{{ filterValue(filter) }}</span>
                  <span class="block text-xs text-text-muted">{{ filter.shortcut ? `${periodViews.map(folderLabel).join(', ')} · cada tabela pela sua data` : folderLabel(filter.view) }}{{ filter.own && !filter.shortcut ? ' · padrão, só nesta tabela' : '' }}</span>
                </span>
              </button>
              <button type="button" :class="removeClass" :aria-label="`Remover filtro de ${filter.label}`" @click="filters.splice(position, 1)"><X :size="13" aria-hidden="true" /></button>
            </div>
            <div v-if="filter.open" class="mt-2 space-y-1.5">
              <div v-if="kindOf(filter) === 'flag'" class="flex gap-1 rounded-lg bg-surface p-1" role="group" :aria-label="filter.label">
                <button
                  v-for="option in [{ values: ['1'], label: 'Sim' }, { values: ['0'], label: 'Não' }, { values: [], label: 'Tanto faz' }]"
                  :key="option.label"
                  type="button"
                  :aria-pressed="filter.values.join() === option.values.join()"
                  :class="['flex-1 rounded-md px-2 py-1 text-xs transition-colors', filter.values.join() === option.values.join() ? 'bg-surface-elevated text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
                  @click="unown(filter); filter.values = option.values"
                >
                  {{ option.label }}
                </button>
              </div>
              <ExplorerSelect v-else-if="!filter.shortcut" :id="`builder-op-${position}`" :model-value="filter.op" :options="opOptions(filter)" size="sm" @update:model-value="filter.op = $event as Op; unown(filter)" />
              <template v-if="filter.op === 'period'">
                <div class="flex flex-wrap gap-1.5" role="group" :aria-label="`Período de ${filter.label}`">
                  <button
                    v-for="preset in periodsFor(filter)"
                    :key="preset.label"
                    type="button"
                    :aria-pressed="presetOn(filter, preset)"
                    :class="presetOn(filter, preset) ? pillOnClass : pillClass"
                    @click="unown(filter); pickPeriod(filter, preset)"
                  >
                    {{ preset.label }}
                  </button>
                </div>
                <div v-if="filter.period === 'last'" class="grid grid-cols-[auto_4rem_minmax(0,1fr)] items-center gap-1.5 text-xs text-text-secondary">
                  Últimos
                  <input v-model.number="filter.n" type="number" min="1" max="120" :class="inputClass" :aria-label="`Quantos, no filtro de ${filter.label}`" />
                  <ExplorerSelect :id="`builder-unit-${position}`" :model-value="filter.unit ?? 'month'" :options="unitsFor(filter)" size="sm" @update:model-value="filter.unit = $event as Unit" />
                </div>
                <div v-else-if="filter.period === 'years'" class="grid max-h-36 grid-cols-3 gap-0.5 overflow-y-auto">
                  <label v-for="year in yearChoices(filter)" :key="year" class="flex cursor-pointer items-center gap-1.5 rounded px-1 py-0.5 text-xs text-text-secondary hover:bg-surface">
                    <input type="checkbox" class="explorer-check mt-px" :checked="filter.values.includes(year)" @change="toggleFilterValue(filter, year)" />
                    {{ year }}
                  </label>
                </div>
                <div v-else-if="filter.period === 'range'" class="flex items-center gap-1.5">
                  <input v-model="filter.value" :type="filter.rangeKind ?? 'month'" :class="inputClass" :aria-label="`Começo do período de ${filter.label}`" />
                  <span class="text-xs text-text-muted">a</span>
                  <input v-model="filter.value2" :type="filter.rangeKind ?? 'month'" :class="inputClass" :aria-label="`Fim do período de ${filter.label}`" />
                </div>
                <div v-if="hasEnd(filter)" class="space-y-1">
                  <p class="text-xs text-text-muted">Contar quem</p>
                  <div class="flex gap-1 rounded-lg bg-surface p-1" role="group" aria-label="Contar quem">
                    <button
                      v-for="option in [{ active: false, label: 'Começou no período' }, { active: true, label: 'Estava ativo' }]"
                      :key="option.label"
                      type="button"
                      :aria-pressed="!!filter.active === option.active"
                      :class="['flex-1 rounded-md px-2 py-1 text-xs transition-colors', !!filter.active === option.active ? 'bg-surface-elevated text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
                      @click="filter.active = option.active"
                    >
                      {{ option.label }}
                    </button>
                  </div>
                </div>
              </template>
              <template v-else-if="kindOf(filter) !== 'flag' && ['eq', 'not_in', 'includes'].includes(filter.op) && samplesOf(filter).length">
                <input v-if="samplesOf(filter).length > 8" v-model="filter.search" :class="inputClass" :aria-label="`Procurar valor de ${filter.label}`" placeholder="Procurar valor" />
                <div class="max-h-44 space-y-0.5 overflow-y-auto overscroll-contain">
                  <label v-for="item in filterChoices(filter)" :key="item" class="flex cursor-pointer items-start gap-2 rounded px-1 py-0.5 text-xs text-text-secondary hover:bg-surface">
                    <input type="checkbox" class="explorer-check mt-px" :checked="filter.values.includes(item)" @change="toggleFilterValue(filter, item)" />
                    <span class="min-w-0 break-words">{{ valueText(filter, item) }}</span>
                  </label>
                </div>
              </template>
              <div v-else-if="kindOf(filter) !== 'flag' && filter.op !== 'empty' && filter.op !== 'not_empty'" class="flex items-center gap-1.5">
                <input v-model="filter.value" @input="unown(filter)" :type="kindOf(filter) === 'date' ? 'date' : 'text'" :class="inputClass" maxlength="200" :aria-label="`Valor do filtro de ${filter.label}`" :placeholder="filter.op === 'between' ? 'De' : 'Valor'" />
                <template v-if="filter.op === 'between'">
                  <span class="text-xs text-text-muted">e</span>
                  <input v-model="filter.value2" @input="unown(filter)" :class="inputClass" maxlength="200" :aria-label="`Valor final do filtro de ${filter.label}`" placeholder="Até" />
                </template>
              </div>
            </div>
          </div>
          <ExplorerSelect v-if="values.length" id="builder-pick-filter" model-value="" :options="optionsFor('filters')" placeholder="Adicionar filtro" size="sm" @update:model-value="addFromSelect($event, 'filters')" />
        </div>
      </div>
    </aside>

    <ChatPinModal
      :is-open="pinOpen"
      :title="pinTitle"
      :loading="pinning"
      :mode="editingWidgetId ? 'edit' : 'create'"
      @update:title="pinTitle = $event"
      @close="pinOpen = false"
      @save="savePin"
    />
  </div>
  </div>
</template>

<style scoped>
/* Mesmo checkbox verde de "Colunas visíveis" na tabela, mas no próprio input (o nativo fica branco no modo escuro do WebKit). */
.explorer-check {
  appearance: none;
  flex-shrink: 0;
  width: 1rem;
  height: 1rem;
  border: 1px solid var(--border-subtle);
  border-radius: 4px;
  background: var(--bg-surface-elevated) center / 11px no-repeat;
  cursor: pointer;
  transition: background-color 150ms, border-color 150ms;
}
.explorer-check:checked {
  border-color: var(--brand-primary);
  background-color: var(--brand-primary);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 6 9 17l-5-5'/%3E%3C/svg%3E");
}
.explorer-check:focus-visible {
  outline: 2px solid color-mix(in srgb, var(--brand-primary) 40%, transparent);
  outline-offset: 1px;
}
</style>
