<script setup lang="ts">
import { computed } from 'vue'
import { ArrowRight, Award, BookOpen, Briefcase, Table2, Users } from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioFiltersState, InicioPesquisaData } from '../types'
import { formatDomainLabel, formatInt, formatMissingBeforeYear, isBeforeMinYear } from '../utils/chartOptions'
import InicioChartCard from './InicioChartCard.vue'
import InicioChatBridge from './InicioChatBridge.vue'
import InicioKpiGrid, { type InicioKpiItem } from './InicioKpiGrid.vue'

const props = defineProps<{
  data: InicioPesquisaData | null
  loading: boolean
  filters: InicioFiltersState
  campusLabel: string
  llmConfigured: boolean
}>()

const kpiItems = computed<InicioKpiItem[]>(() => {
  const k = props.data?.kpis
  const m = props.data?.anos_minimos
  const ano = props.filters.ano
  const projIndisp = isBeforeMinYear(ano, m?.projetos)
  const bolsasIndisp = isBeforeMinYear(ano, m?.orientacoes)
  const prodIndisp = isBeforeMinYear(ano, m?.producao)

  return [
    {
      key: 'pesq-projetos',
      title: 'Projetos de pesquisa',
      value: projIndisp ? '—' : formatInt(k?.total_projetos),
      subtitle: projIndisp
        ? formatMissingBeforeYear(m!.projetos!)
        : `${formatInt(k?.projetos_aprovados)} aprovados pela diretoria`,
      icon: Briefcase,
    },
    {
      key: 'pesq-bolsas',
      title: 'Orientações e bolsas',
      value: bolsasIndisp ? '—' : formatInt(k?.total_orientacoes),
      subtitle: bolsasIndisp
        ? formatMissingBeforeYear(m!.orientacoes!)
        : `${formatInt(k?.bolsistas_distintos)} bolsistas · ${formatInt(k?.voluntarios_distintos)} voluntários`,
      icon: Users,
    },
    {
      key: 'pesq-obras',
      title: 'Produção científica',
      value: prodIndisp ? '—' : formatInt(k?.obras_unicas),
      subtitle: prodIndisp
        ? formatMissingBeforeYear(m!.producao!)
        : `${formatInt(k?.artigos_periodico)} artigos · ${formatInt(k?.softwares_patentes)} softwares e patentes`,
      icon: BookOpen,
    },
    {
      key: 'pesq-grupos',
      title: 'Grupos certificados',
      value: formatInt(k?.grupos_certificados),
      subtitle: `${formatInt(k?.membros_ativos_grupos)} membros ativos · ${formatInt(k?.lideres_grupos)} líderes`,
      icon: Award,
    },
  ]
})

const evolucaoRows = computed(() =>
  (props.data?.evolucao_anual ?? []).filter((r) => r.projetos > 0 || r.orientacoes > 0),
)

const firstProjetosYear = computed<number | null>(
  () => props.data?.anos_minimos?.projetos ?? evolucaoRows.value.find((r) => r.projetos > 0)?.ano ?? null,
)

const hasLeadingMissingProjetos = computed(
  () => firstProjetosYear.value != null && evolucaoRows.value.length > 0 && evolucaoRows.value[0].ano < firstProjetosYear.value,
)

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = evolucaoRows.value
  if (!rows.length) return null
  const startYear = firstProjetosYear.value
  const m = props.data?.anos_minimos
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      {
        name: 'Projetos',
        data: rows.map((r) => (startYear != null && r.ano >= startYear ? r.projetos : null)),
      },
      {
        name: 'Orientações e bolsas',
        data: rows.map((r) => (isBeforeMinYear(r.ano, m?.orientacoes) ? null : r.orientacoes)),
      },
    ],
  }
})

const evolucaoSubtitle = computed(() => {
  if (props.filters.ano) {
    return `Projetos cadastrados e orientações/bolsas em ${props.filters.ano}.`
  }
  const base = 'Projetos cadastrados e orientações/bolsas por ano (a partir de 2015).'
  return hasLeadingMissingProjetos.value
    ? `${base} Projetos com ano de início a partir de ${firstProjetosYear.value}.`
    : base
})

const producaoAnualChart = computed<ChatChart | null>(() => {
  const rows = (props.data?.evolucao_anual ?? []).filter((r) => r.obras_unicas > 0)
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [{ name: 'Obras únicas', data: rows.map((r) => r.obras_unicas) }],
  }
})

const programasChart = computed<ChatChart | null>(() => {
  const rows = props.data?.bolsas_por_programa ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => formatDomainLabel(r.programa)),
    series: [
      { name: 'Orientações bolsistas', data: rows.map((r) => r.bolsistas) },
      { name: 'Orientações voluntárias', data: rows.map((r) => r.voluntarios) },
    ],
  }
})

const producaoTipoChart = computed<ChatChart | null>(() => {
  const rows = props.data?.producoes_por_tipo ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => formatDomainLabel(r.tipo)),
    series: [{ name: 'Obras únicas', data: rows.map((r) => r.obras_unicas) }],
  }
})

const chatSuggestions = computed<InicioChatSuggestion[]>(() => {
  const escopo = `no ${props.campusLabel}`
  return [
    {
      label: `Quais projetos de pesquisa receberam maior investimento estimado em bolsas ${escopo}?`,
      query: `Quais os 10 projetos de pesquisa que receberam maior investimento estimado em bolsas ${escopo}?`,
    },
    {
      label: 'Quais líderes de grupos CNPq são bolsistas de produtividade?',
      query: 'Quais líderes de grupos de pesquisa do CNPq são bolsistas de produtividade?',
    },
    {
      label: `Quantas bolsas de pesquisa estão vigentes hoje ${escopo}?`,
      query: `Quantas bolsas de pesquisa estão vigentes hoje ${escopo}, agrupadas por programa?`,
    },
  ]
})
</script>

<template>
  <div data-testid="inicio-tab-pesquisa" class="space-y-6">
    <InicioKpiGrid :items="kpiItems" :loading="loading" />

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <InicioChartCard
        test-id="inicio-chart-pesq-evolucao"
        title="Projetos e orientações por ano"
        :subtitle="evolucaoSubtitle"
        :chart="evolucaoChart"
        default-type="line"
        :loading="loading"
        empty-text="Sem dados anuais para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-pesq-producao-anual"
        title="Produção científica por ano"
        :subtitle="filters.ano ? `Obras científicas únicas registradas em ${filters.ano}.` : 'Obras científicas únicas por ano no Lattes (a partir de 2015).'"
        :chart="producaoAnualChart"
        default-type="bar"
        :loading="loading"
        empty-text="Sem produções científicas para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-pesq-programas"
        title="Orientações por programa de fomento"
        subtitle="Distribuição entre orientações bolsistas e voluntárias nos principais programas."
        :chart="programasChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem programas registrados para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-pesq-producao-tipo"
        title="Produção científica por tipo"
        subtitle="Obras únicas deduplicadas por produção (Lattes)."
        :chart="producaoTipoChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem produções registradas para os filtros selecionados."
      />
    </div>

    <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-surface-elevated/45 px-4 py-3 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <Table2 class="h-4 w-4 shrink-0 text-accent" />
        Precisa consultar registro por registro ou montar cruzamentos?
      </span>
      <router-link
        to="/explorar"
        data-testid="inicio-pesq-ir-explorar"
        class="inline-flex items-center gap-1 font-semibold text-accent hover:underline"
      >
        Abrir em Explorar dados
        <ArrowRight class="h-3.5 w-3.5" />
      </router-link>
    </div>

    <InicioChatBridge
      title="Quer saber algo mais específico sobre Pesquisa? Pergunte ao Chat do Adito"
      description="Pergunte em linguagem natural sobre coautoria, vigência de bolsas, projetos por tema ou histórico de pesquisadores."
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
