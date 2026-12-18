<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch, type Component } from 'vue'
import { useRoute } from 'vue-router'
import {
  AlertCircle,
  AlertTriangle,
  Award,
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Compass,
  ExternalLink,
  Filter,
  FolderKanban,
  Globe,
  GraduationCap,
  Handshake,
  Home,
  Landmark,
  Layers,
  RefreshCw,
  RotateCcw,
  Search,
  Sparkles,
  Tag,
  Users,
  Wallet,
  X,
} from 'lucide-vue-next'
import AppSelect, { type AppSelectOption } from '@/common/components/AppSelect.vue'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import InicioChartCard from '../components/InicioChartCard.vue'
import InicioKpiGrid, { type InicioKpiItem } from '../components/InicioKpiGrid.vue'
import InicioPortalNav from '../components/InicioPortalNav.vue'
import { useInicioCatalogo } from '../composables/useInicioPortal'
import type { PortalCatalogKey } from '../types'

const props = defineProps<{
  tipo: PortalCatalogKey
}>()

const route = useRoute()
const { data, loading, error, fetchCatalogo } = useInicioCatalogo()

const search = ref(typeof route.query.q === 'string' ? route.query.q : '')
const page = ref(1)
const ano = ref<number | null>(null)
const grandeArea = ref('')
const filtro1 = ref('')
const filtro2 = ref('')
const filtro3 = ref('')

let searchTimer: ReturnType<typeof setTimeout> | null = null
let skipNextSearchWatch = false

interface CatalogMeta {
  title: string
  listTitle: string
  placeholder: string
  icon: Component
  detailBase: string
  kpiIcons: [Component, Component, Component, Component]
}

const META: Record<PortalCatalogKey, CatalogMeta> = {
  pesquisadores: {
    title: 'Pesquisadores',
    listTitle: 'Diretório de Pesquisadores',
    placeholder: 'Buscar por nome, titulação ou área...',
    icon: Users,
    detailBase: '/inicio/pesquisadores',
    kpiIcons: [Users, GraduationCap, Award, Compass],
  },
  estudantes: {
    title: 'Estudantes',
    listTitle: 'Diretório de Estudantes',
    placeholder: 'Buscar por nome, curso ou orientador...',
    icon: GraduationCap,
    detailBase: '/inicio/estudantes',
    kpiIcons: [GraduationCap, Award, FolderKanban, BookOpen],
  },
  grupos: {
    title: 'Grupos de Pesquisa',
    listTitle: 'Diretório de Grupos de Pesquisa',
    placeholder: 'Buscar por nome, sigla, líder ou área...',
    icon: Layers,
    detailBase: '/inicio/grupos',
    kpiIcons: [Layers, CheckCircle2, Users, Sparkles],
  },
  projetos: {
    title: 'Projetos de Pesquisa',
    listTitle: 'Diretório de Projetos de Pesquisa',
    placeholder: 'Buscar por título, coordenador ou parceiro...',
    icon: FolderKanban,
    detailBase: '/inicio/projetos',
    kpiIcons: [FolderKanban, CheckCircle2, Users, Award],
  },
  bolsas: {
    title: 'Orientações e Bolsas',
    listTitle: 'Diretório de Orientações e Bolsas',
    placeholder: 'Buscar por plano, orientador, estudante ou edital...',
    icon: Award,
    detailBase: '/inicio/bolsas',
    kpiIcons: [Award, GraduationCap, Users, Wallet],
  },
  producoes: {
    title: 'Publicações',
    listTitle: 'Diretório de Produção Científica',
    placeholder: 'Buscar por título, autor, periódico ou DOI...',
    icon: BookOpen,
    detailBase: '/inicio/producoes',
    kpiIcons: [BookOpen, CheckCircle2, Sparkles, Users],
  },
  areas: {
    title: 'Áreas de Conhecimento',
    listTitle: 'Grandes Áreas de Pesquisa do Campus Serra',
    placeholder: 'Filtrar grande área ou subárea...',
    icon: Compass,
    detailBase: '/inicio/areas',
    kpiIcons: [Compass, Layers, FolderKanban, Award],
  },
  extensao: {
    title: 'Ações de Extensão',
    listTitle: 'Diretório de Ações de Extensão',
    placeholder: 'Buscar por título, coordenador ou fomento...',
    icon: Handshake,
    detailBase: '/inicio/extensao/acoes',
    kpiIcons: [Handshake, Users, Award, Clock],
  },
  ext_extensionistas: {
    title: 'Extensionistas',
    listTitle: 'Diretório de Extensionistas',
    placeholder: 'Buscar por nome, vínculo, papel ou ação...',
    icon: Users,
    detailBase: '/inicio/extensao/extensionistas',
    kpiIcons: [Users, Sparkles, Handshake, Layers],
  },
  ext_temas: {
    title: 'Temas de Extensão',
    listTitle: 'Temas e Grandes Áreas de Extensão',
    placeholder: 'Filtrar tema de extensão...',
    icon: Tag,
    detailBase: '/inicio/extensao/temas',
    kpiIcons: [Tag, Layers, Users, Award],
  },
  ext_comunidade: {
    title: 'Comunidade',
    listTitle: 'Ações por Alcance na Comunidade',
    placeholder: 'Buscar por ação, tipo ou grande área...',
    icon: Globe,
    detailBase: '/inicio/extensao/acoes',
    kpiIcons: [Users, Globe, Award, Clock],
  },
  ext_fomento: {
    title: 'Fomento',
    listTitle: 'Ações com Fomento Externo',
    placeholder: 'Buscar por ação, coordenador ou órgão de fomento...',
    icon: Landmark,
    detailBase: '/inicio/extensao/acoes',
    kpiIcons: [Landmark, Handshake, Layers, CheckCircle2],
  },
  ext_pendencias: {
    title: 'Pendências',
    listTitle: 'Ações com Pendências de Registro',
    placeholder: 'Buscar por ação, coordenador ou processo...',
    icon: AlertTriangle,
    detailBase: '/inicio/extensao/acoes',
    kpiIcons: [AlertTriangle, Users, CheckCircle2, Layers],
  },
}

const meta = computed(() => META[props.tipo])

function fmtInt(val: unknown): string {
  const n = Number(val)
  return Number.isFinite(n) ? new Intl.NumberFormat('pt-BR').format(n) : '0'
}

function fmtMoney(val: unknown): string {
  const n = Number(val)
  if (!Number.isFinite(n)) return 'R$ 0'
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 }).format(n)
}

function fmtKpiValue(val: number, format?: 'int' | 'currency' | 'hours' | 'percent'): string {
  if (format === 'currency') return fmtMoney(val)
  if (format === 'hours') return `${fmtInt(val)} h`
  if (format === 'percent') return `${fmtInt(val)}%`
  return fmtInt(val)
}

const kpiItems = computed<InicioKpiItem[]>(() => {
  const raw = data.value?.kpis ?? []
  const icons = meta.value.kpiIcons
  return raw.map((k, idx) => ({
    key: k.key,
    title: k.title,
    value: fmtKpiValue(k.value, k.format),
    subtitle: k.subtitle,
    icon: icons[idx % icons.length],
  }))
})

function toOptions(values: Array<string | number> | undefined, allLabel: string): AppSelectOption[] {
  const opts: AppSelectOption[] = [{ value: '', label: allLabel }]
  for (const v of values ?? []) {
    opts.push({ value: String(v), label: String(v) })
  }
  return opts
}

const anoOptions = computed<AppSelectOption[]>(() => {
  const anos = (data.value?.filtros_disponiveis?.anos ?? []) as number[]
  return [{ value: null, label: 'Todos os anos' }, ...anos.map((a) => ({ value: Number(a), label: String(a) }))]
})

const hasActiveFilters = computed(() =>
  Boolean(search.value.trim() || ano.value !== null || grandeArea.value || filtro1.value || filtro2.value || filtro3.value),
)

function load() {
  void fetchCatalogo(props.tipo, {
    q: search.value.trim(),
    page: page.value,
    page_size: 20,
    ano: ano.value,
    grande_area: grandeArea.value,
    filtro1: filtro1.value,
    filtro2: filtro2.value,
    filtro3: filtro3.value,
  })
}

function resetAll() {
  if (searchTimer) clearTimeout(searchTimer)
  if (search.value !== '') skipNextSearchWatch = true
  search.value = ''
  page.value = 1
  ano.value = null
  grandeArea.value = ''
  filtro1.value = ''
  filtro2.value = ''
  filtro3.value = ''
  load()
}

function onFilterChange() {
  page.value = 1
  load()
}

function goPage(next: number) {
  if (!data.value) return
  if (next < 1 || next > data.value.total_pages) return
  page.value = next
  load()
}

watch(
  () => props.tipo,
  () => {
    if (searchTimer) clearTimeout(searchTimer)
    const nextSearch = typeof route.query.q === 'string' ? route.query.q : ''
    if (search.value !== nextSearch) skipNextSearchWatch = true
    search.value = nextSearch
    page.value = 1
    ano.value = null
    grandeArea.value = ''
    filtro1.value = ''
    filtro2.value = ''
    filtro3.value = ''
    load()
  },
)

watch(search, () => {
  if (skipNextSearchWatch) {
    skipNextSearchWatch = false
    return
  }
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    load()
  }, 250)
})

const { dadosReloadSeq } = useAtualizacoes()
watch(dadosReloadSeq, (seq) => {
  if (seq > 0) load()
})

onMounted(() => {
  load()
})

onBeforeUnmount(() => {
  if (searchTimer) clearTimeout(searchTimer)
})

function asStr(val: unknown): string {
  return typeof val === 'string' ? val : ''
}

function asStrList(val: unknown): string[] {
  return Array.isArray(val) ? val.filter((x): x is string => typeof x === 'string') : []
}
</script>

<template>
  <div class="min-h-full bg-primary p-4 text-text-primary md:p-8">
    <div class="mx-auto max-w-6xl space-y-6">
      <!-- Cabeçalho fixo padronizado com o Painel -->
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="space-y-1.5">
          <h1 class="flex items-center gap-3 text-3xl font-bold tracking-[-0.03em] text-text-primary">
            <Home class="h-8 w-8 text-accent" stroke-width="1.75" />
            Início
          </h1>
          <p class="max-w-3xl text-sm text-text-secondary">
            Indicadores de <strong>Pesquisa</strong> e <strong>Extensão</strong> do <strong>IFES Campus Serra</strong>.
          </p>
        </div>

        <button
          type="button"
          data-testid="inicio-atualizar-btn"
          :disabled="loading"
          title="Recarregar indicadores e dados da base"
          class="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3.5 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] disabled:opacity-50"
          @click="load"
        >
          <RefreshCw :class="['h-3.5 w-3.5', { 'animate-spin': loading }]" />
          Atualizar dados
        </button>
      </header>

      <!-- Navegação em 2 níveis -->
      <InicioPortalNav />

      <!-- Filtros estruturados minimalistas (sem card) -->
      <section
        v-if="tipo !== 'areas' && tipo !== 'ext_temas'"
        aria-label="Filtros do catálogo"
        class="flex flex-wrap items-center gap-2.5"
      >
        <Filter class="h-3.5 w-3.5 shrink-0 text-text-secondary" aria-hidden="true" />

        <div v-if="['estudantes', 'projetos', 'bolsas', 'producoes', 'extensao', 'ext_extensionistas', 'ext_comunidade', 'ext_fomento', 'ext_pendencias'].includes(tipo)" class="w-36">
            <AppSelect
              :model-value="ano"
              :options="anoOptions"
              aria-label="Filtrar por ano"
              size="compact"
              @update:model-value="(v) => { ano = v === null || v === '' ? null : Number(v); onFilterChange() }"
            />
          </div>

          <div v-if="['pesquisadores', 'grupos', 'projetos', 'extensao', 'ext_comunidade', 'ext_fomento'].includes(tipo)" class="w-52">
            <AppSelect
              :model-value="grandeArea"
              :options="toOptions(data?.filtros_disponiveis?.grandes_areas, 'Todas as áreas')"
              aria-label="Filtrar por grande área"
              size="compact"
              @update:model-value="(v) => { grandeArea = String(v ?? ''); onFilterChange() }"
            />
          </div>

          <template v-if="tipo === 'pesquisadores'">
            <div class="w-44">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.titulacoes, 'Todas as titulações')"
                aria-label="Filtrar por titulação"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-44">
              <AppSelect
                :model-value="filtro2"
                :options="[
                  { value: '', label: 'Produtividade (todos)' },
                  { value: 'sim', label: 'Apenas bolsistas PQ' },
                  { value: 'nao', label: 'Sem bolsa PQ' },
                ]"
                aria-label="Filtrar por bolsa de produtividade"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'estudantes'">
            <div class="w-44">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.niveis, 'Todos os níveis')"
                aria-label="Filtrar por nível"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-48">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.cursos, 'Todos os cursos')"
                aria-label="Filtrar por curso"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro3"
                :options="toOptions(data?.filtros_disponiveis?.programas, 'Todos os programas')"
                aria-label="Filtrar por programa"
                size="compact"
                @update:model-value="(v) => { filtro3 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'grupos'">
            <div class="w-44">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.situacoes, 'Todas as situações')"
                aria-label="Filtrar por situação"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'projetos'">
            <div class="w-44">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.naturezas, 'Todas as naturezas')"
                aria-label="Filtrar por natureza"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-44">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.pareceres, 'Todos os pareceres')"
                aria-label="Filtrar por parecer"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'bolsas'">
            <div class="w-40">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.programas, 'Todos os programas')"
                aria-label="Filtrar por programa"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.modalidades, 'Todas as modalidades')"
                aria-label="Filtrar por modalidade"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro3"
                :options="toOptions(data?.filtros_disponiveis?.agencias, 'Todas as agências')"
                aria-label="Filtrar por agência"
                size="compact"
                @update:model-value="(v) => { filtro3 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'producoes'">
            <div class="w-44">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.tipos, 'Todos os tipos')"
                aria-label="Filtrar por tipo"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-48">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.subtipos, 'Todos os subtipos')"
                aria-label="Filtrar por subtipo"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'extensao' || tipo === 'ext_comunidade'">
            <div class="w-40">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.tipos, 'Todos os tipos')"
                aria-label="Filtrar por tipo de ação"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.naturezas, 'Todas as naturezas')"
                aria-label="Filtrar por natureza"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'ext_extensionistas'">
            <div class="w-48">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.vinculos, 'Todos os vínculos')"
                aria-label="Filtrar por vínculo"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-44">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.papeis, 'Todos os papéis')"
                aria-label="Filtrar por papel"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'ext_fomento'">
            <div class="w-48">
              <AppSelect
                :model-value="filtro1"
                :options="toOptions(data?.filtros_disponiveis?.orgaos, 'Todos os órgãos')"
                aria-label="Filtrar por órgão de fomento"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.tipos, 'Todos os tipos')"
                aria-label="Filtrar por tipo de ação"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <template v-else-if="tipo === 'ext_pendencias'">
            <div class="w-52">
              <AppSelect
                :model-value="filtro1"
                :options="[
                  { value: '', label: 'Todas as pendências' },
                  { value: 'relatorio', label: 'Relatório pendente' },
                  { value: 'sem_participacao', label: 'Sem participação registrada' },
                ]"
                aria-label="Filtrar por tipo de pendência"
                size="compact"
                @update:model-value="(v) => { filtro1 = String(v ?? ''); onFilterChange() }"
              />
            </div>
            <div class="w-40">
              <AppSelect
                :model-value="filtro2"
                :options="toOptions(data?.filtros_disponiveis?.tipos, 'Todos os tipos')"
                aria-label="Filtrar por tipo de ação"
                size="compact"
                @update:model-value="(v) => { filtro2 = String(v ?? ''); onFilterChange() }"
              />
            </div>
          </template>

          <button
            v-if="hasActiveFilters"
            type="button"
            data-testid="catalogo-limpar-filtros"
            class="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle px-2.5 py-1.5 text-xs font-medium text-text-secondary hover:bg-surface-elevated hover:text-text-primary"
            @click="resetAll"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Limpar
          </button>
      </section>

      <!-- Erro -->
      <div
        v-if="error"
        role="alert"
        class="flex items-center justify-between gap-3 rounded-xl border border-red-300/70 bg-red-50/75 px-4 py-3 text-sm text-red-900 dark:border-red-500/40 dark:bg-red-950/35 dark:text-red-200"
      >
        <div class="flex items-center gap-2">
          <AlertCircle class="h-4.5 w-4.5 shrink-0" />
          <span>{{ error }}</span>
        </div>
        <button type="button" class="text-xs font-semibold underline" @click="load">Tentar novamente</button>
      </div>

      <!-- 4 KPI Cards padronizados com o Painel -->
      <InicioKpiGrid
        v-if="kpiItems.length"
        data-testid="catalogo-kpis"
        :items="kpiItems"
        :loading="loading && !data"
      />

      <!-- Gráficos padronizados com o Painel (2 lado a lado, ou 1 amplo em Áreas) -->
      <section
        v-if="data?.graficos?.length"
        aria-label="Gráficos da seção"
        data-testid="catalogo-graficos"
        :class="['grid gap-4', data.graficos.length === 1 ? 'grid-cols-1' : 'lg:grid-cols-2']"
      >
        <InicioChartCard
          v-for="chart in data.graficos"
          :key="`${tipo}-${chart.id}`"
          :title="chart.title"
          :subtitle="chart.subtitle"
          :default-type="chart.default_type"
          :chart="{ categories: chart.categories, series: chart.series }"
          :loading="loading && !data"
          :test-id="`catalogo-chart-${chart.id}`"
        />
      </section>

      <!-- Diretório limpo em card único com busca integrada no cabeçalho -->
      <section class="overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-premium">
        <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle px-5 py-3.5">
          <div class="space-y-0.5">
            <div class="flex items-center gap-2">
              <component :is="meta.icon" class="h-4.5 w-4.5 text-accent" stroke-width="1.9" />
              <h2 class="text-sm font-semibold text-text-primary">{{ meta.listTitle }}</h2>
              <span
                v-if="data"
                data-testid="catalogo-total-badge"
                class="rounded-full bg-accent/12 px-2 py-0.5 text-xs font-semibold tabular-nums text-accent"
              >
                {{ fmtInt(data.total) }}
              </span>
            </div>
            <p class="text-xs text-text-secondary">
              Clique em um item para abrir a ficha completa
            </p>
          </div>

          <!-- Busca compacta junto aos resultados -->
          <div class="relative w-full sm:w-72 md:w-80">
            <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary" />
            <input
              v-model="search"
              type="text"
              data-testid="catalogo-busca-input"
              :aria-label="`Buscar em ${meta.title}`"
              :placeholder="meta.placeholder"
              class="w-full rounded-xl border border-border-standard/80 bg-primary py-2 pl-9 pr-8 text-xs text-text-primary placeholder:text-text-secondary/70 focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 sm:text-sm"
            />
            <button
              v-if="search"
              type="button"
              aria-label="Limpar busca"
              class="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-text-secondary hover:text-text-primary"
              @click="search = ''"
            >
              <X class="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <!-- Loading -->
        <div v-if="loading && !data" class="divide-y divide-border-subtle/70">
          <div v-for="n in 6" :key="n" class="h-16 animate-pulse bg-surface-elevated/30" />
        </div>

        <!-- Vazio -->
        <div
          v-else-if="data && data.items.length === 0"
          data-testid="catalogo-vazio"
          class="p-10 text-center text-sm text-text-secondary"
        >
          Nenhum registro encontrado para os filtros aplicados no Campus Serra.
        </div>

        <!-- Lista em linhas -->
        <ul v-else-if="data" data-testid="catalogo-lista" class="divide-y divide-border-subtle/70">
          <li v-for="item in data.items" :key="String(item.slug || item.id)">
            <RouterLink
              :to="`${meta.detailBase}/${item.slug || item.id}`"
              :data-testid="`catalogo-item-${item.slug || item.id}`"
              class="group flex items-center justify-between gap-4 px-5 py-3.5 transition-colors hover:bg-surface-elevated/55"
            >
              <div class="min-w-0 flex-1 space-y-1">
                <!-- Título + badge principal -->
                <div class="flex flex-wrap items-center gap-2">
                  <span class="truncate text-sm font-semibold text-text-primary group-hover:text-accent">
                    {{ asStr(item.nome || item.titulo || item.titulo_plano) }}
                  </span>
                  <span
                    v-if="tipo === 'pesquisadores' && item.bolsista_pq"
                    class="rounded-full bg-accent/12 px-2 py-0.5 text-xs font-semibold text-accent"
                  >
                    {{ asStr(item.categoria_pq) || 'PQ' }}
                  </span>
                  <span
                    v-if="tipo === 'grupos' && item.sigla"
                    class="rounded bg-surface-elevated px-1.5 py-0.5 text-xs font-semibold text-text-secondary"
                  >
                    {{ asStr(item.sigla) }}
                  </span>
                  <span
                    v-if="tipo === 'bolsas' && item.programa"
                    class="rounded-full bg-accent/12 px-2 py-0.5 text-xs font-semibold text-accent"
                  >
                    {{ asStr(item.programa) }}
                  </span>
                  <span
                    v-if="tipo === 'ext_fomento' && item.orgao_fomento"
                    class="rounded-full bg-accent/12 px-2 py-0.5 text-xs font-semibold text-accent"
                  >
                    {{ asStr(item.orgao_fomento) }}
                  </span>
                  <span
                    v-if="tipo === 'ext_pendencias' && item.relatorio_pendente"
                    class="rounded-full bg-amber-500/15 px-2 py-0.5 text-xs font-semibold text-amber-700 dark:text-amber-300"
                  >
                    Relatório pendente
                  </span>
                  <span
                    v-if="tipo === 'ext_pendencias' && item.sem_participacao"
                    class="rounded-full bg-surface-elevated px-2 py-0.5 text-xs font-medium text-text-secondary"
                  >
                    Sem participação
                  </span>
                </div>

                <!-- Subtítulo / metadados por catálogo -->
                <p v-if="tipo === 'pesquisadores'" class="truncate text-xs text-text-secondary">
                  {{ asStr(item.titulacao) || 'Titulação não informada' }}
                  <span v-if="asStrList(item.grandes_areas).length"> · {{ asStrList(item.grandes_areas).join(', ') }}</span>
                </p>

                <p v-else-if="tipo === 'estudantes'" class="truncate text-xs text-text-secondary">
                  {{ asStrList(item.cursos).join(', ') || 'Curso não informado' }}
                  <span v-if="asStrList(item.niveis).length"> · {{ asStrList(item.niveis).join(', ') }}</span>
                </p>

                <p v-else-if="tipo === 'grupos'" class="truncate text-xs text-text-secondary">
                  {{ asStr(item.grande_area) || 'Área não informada' }}
                  <span v-if="item.lideres"> · Líder(es): {{ asStr(item.lideres) }}</span>
                </p>

                <p v-else-if="tipo === 'projetos'" class="truncate text-xs text-text-secondary">
                  Coord.: {{ asStr(item.coordenador_nome) || 'Não informado' }}
                  <span v-if="item.grande_area"> · {{ asStr(item.grande_area) }}</span>
                </p>

                <p v-else-if="tipo === 'bolsas'" class="truncate text-xs text-text-secondary">
                  Estudante: {{ asStr(item.estudante) || 'Não informado' }} · Orientador: {{ asStr(item.orientador) || 'Não informado' }}
                </p>

                <p v-else-if="tipo === 'producoes'" class="truncate text-xs text-text-secondary">
                  {{ asStr(item.autores) || 'Autores não informados' }}
                  <span v-if="item.veiculo"> · {{ asStr(item.veiculo) }}</span>
                </p>

                <p v-else-if="tipo === 'areas'" class="truncate text-xs text-text-secondary">
                  {{ asStrList(item.subareas).slice(0, 4).join(' · ') || 'Grande área de pesquisa' }}
                </p>

                <p v-else-if="tipo === 'ext_extensionistas'" class="truncate text-xs text-text-secondary">
                  {{ asStrList(item.papeis).join(', ') || 'Extensionista' }}
                  <span v-if="asStrList(item.vinculos).length"> · {{ asStrList(item.vinculos).join(', ') }}</span>
                </p>

                <p v-else-if="tipo === 'ext_temas'" class="truncate text-xs text-text-secondary">
                  {{ fmtInt(item.acoes) }} ações · {{ fmtInt(item.equipe) }} pessoas na equipe
                </p>

                <p v-else-if="tipo === 'ext_comunidade'" class="truncate text-xs text-text-secondary">
                  {{ asStr(item.tipo_acao) || 'Ação' }}
                  <span v-if="item.grande_area"> · {{ asStr(item.grande_area) }}</span>
                </p>

                <p v-else class="truncate text-xs text-text-secondary">
                  Coord.: {{ asStr(item.coordenador_nome) || 'Não informado' }}
                  <span v-if="item.tipo_acao"> · {{ asStr(item.tipo_acao) }}</span>
                </p>
              </div>

              <!-- Métricas compactas à direita + seta -->
              <div class="flex shrink-0 items-center gap-3 text-xs text-text-secondary">
                <span v-if="tipo === 'pesquisadores'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.qtd_projetos) }} proj · {{ fmtInt(item.qtd_producoes) }} obras
                </span>
                <span v-else-if="tipo === 'estudantes'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.qtd_orientacoes) }} orient.
                </span>
                <span v-else-if="tipo === 'grupos'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.qtd_ativos) }} ativos
                </span>
                <span v-else-if="tipo === 'projetos'" class="hidden sm:inline tabular-nums">
                  {{ item.ano_inicio || 'Sem ano' }}
                </span>
                <span v-else-if="tipo === 'bolsas'" class="hidden sm:inline tabular-nums">
                  {{ item.ano || '—' }}<template v-if="Number(item.investimento_estimado) > 0"> · Estimativa: {{ fmtMoney(item.investimento_estimado) }}</template>
                </span>
                <span v-else-if="tipo === 'producoes'" class="hidden sm:inline-flex items-center gap-1 tabular-nums">
                  <ExternalLink v-if="item.doi_url" class="h-3 w-3 text-accent" />
                  {{ item.ano || '—' }}
                </span>
                <span v-else-if="tipo === 'areas'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.projetos) }} proj · {{ fmtInt(item.bolsas) }} bolsas · {{ fmtInt(item.grupos) }} grupos
                </span>
                <span v-else-if="tipo === 'ext_extensionistas'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.qtd_acoes) }} ação(ões)<template v-if="item.ano_inicio"> · {{ item.ano_inicio }}–{{ item.ano_fim }}</template>
                </span>
                <span v-else-if="tipo === 'ext_temas'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.publico) }} pessoas · {{ fmtInt(item.certificados) }} cert.
                </span>
                <span v-else-if="tipo === 'ext_comunidade'" class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.publico_atendido) }} pessoas · {{ fmtInt(item.certificados) }} cert.
                </span>
                <span v-else-if="tipo === 'ext_fomento' || tipo === 'ext_pendencias'" class="hidden sm:inline tabular-nums">
                  {{ item.ano_cadastro || '—' }}
                </span>
                <span v-else class="hidden sm:inline tabular-nums">
                  {{ fmtInt(item.publico_atendido) }} pessoas · {{ item.ano_cadastro || '—' }}
                </span>
                <ChevronRight class="h-4 w-4 text-text-secondary/60 transition-transform group-hover:translate-x-0.5 group-hover:text-accent" />
              </div>
            </RouterLink>
          </li>
        </ul>

        <!-- Paginação integrada no rodapé do card -->
        <nav
          v-if="data && data.total_pages > 1"
          aria-label="Paginação do catálogo"
          data-testid="catalogo-paginacao"
          class="flex items-center justify-between border-t border-border-subtle bg-surface-elevated/35 px-5 py-3 text-xs text-text-secondary"
        >
          <span>
            Página <strong class="text-text-primary">{{ data.page }}</strong> de
            <strong class="text-text-primary">{{ data.total_pages }}</strong>
            ({{ fmtInt(data.total) }} registros)
          </span>
          <div class="flex items-center gap-2">
            <button
              type="button"
              :disabled="data.page <= 1 || loading"
              class="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-surface px-2.5 py-1.5 font-medium hover:bg-surface-elevated disabled:opacity-40"
              @click="goPage(data.page - 1)"
            >
              <ChevronLeft class="h-3.5 w-3.5" />
              Anterior
            </button>
            <button
              type="button"
              :disabled="data.page >= data.total_pages || loading"
              class="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-surface px-2.5 py-1.5 font-medium hover:bg-surface-elevated disabled:opacity-40"
              @click="goPage(data.page + 1)"
            >
              Próxima
              <ChevronRight class="h-3.5 w-3.5" />
            </button>
          </div>
        </nav>
      </section>
    </div>
  </div>
</template>
