<script setup lang="ts">
import { computed } from 'vue'
import { Award, BookOpen, Briefcase, DollarSign, FlaskConical, GraduationCap, Users } from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioFiltersState, InicioPesquisaData } from '../types'
import { formatCompactBrl, formatDomainLabel, formatInt } from '../utils/chartOptions'
import InicioChartCard from './InicioChartCard.vue'
import InicioChatBridge from './InicioChatBridge.vue'
import InicioEntityTable, { type EntityOption } from './InicioEntityTable.vue'
import InicioKpiGrid, { type InicioKpiItem } from './InicioKpiGrid.vue'

const props = defineProps<{
  data: InicioPesquisaData | null
  loading: boolean
  filters: InicioFiltersState
  campusLabel: string
  llmConfigured: boolean
  reloadSeq?: number
}>()

const kpiItems = computed<InicioKpiItem[]>(() => {
  const k = props.data?.kpis
  return [
    {
      key: 'pesq-projetos',
      title: 'Projetos de pesquisa',
      value: formatInt(k?.total_projetos),
      subtitle: `${formatInt(k?.projetos_completos)} completos · ${formatInt(k?.projetos_inferidos)} inferidos`,
      icon: Briefcase,
    },
    {
      key: 'pesq-bolsas',
      title: 'Orientações e bolsas',
      value: formatInt(k?.total_orientacoes),
      subtitle: `${formatInt(k?.bolsistas_distintos)} bolsistas · ${formatInt(k?.voluntarios_distintos)} voluntários`,
      icon: Users,
    },
    {
      key: 'pesq-investimento',
      title: 'Investimento em bolsas',
      value: formatCompactBrl(k?.investimento_estimado),
      subtitle: 'Soma por cotas e vigência',
      badge: 'Estimativa calculada',
      icon: DollarSign,
    },
    {
      key: 'pesq-obras',
      title: 'Obras científicas únicas',
      value: formatInt(k?.obras_unicas),
      subtitle: `${formatInt(k?.artigos_periodico)} artigos · ${formatInt(k?.softwares_patentes)} softwares/patentes`,
      icon: BookOpen,
    },
    {
      key: 'pesq-pesquisadores',
      title: 'Pesquisadores (Lattes)',
      value: formatInt(k?.pesquisadores_lattes),
      subtitle: `${formatInt(k?.bolsistas_produtividade)} bolsistas de produtividade (PQ)`,
      icon: GraduationCap,
    },
    {
      key: 'pesq-grupos',
      title: 'Grupos certificados',
      value: formatInt(k?.grupos_certificados),
      subtitle: `${formatInt(k?.membros_ativos_grupos)} membros ativos · ${formatInt(k?.lideres_grupos)} líderes`,
      icon: Award,
    },
    {
      key: 'pesq-aprovados',
      title: 'Projetos aprovados',
      value: formatInt(k?.projetos_aprovados),
      subtitle: 'Parecer favorável da diretoria',
      icon: FlaskConical,
    },
    {
      key: 'pesq-autores',
      title: 'Autores distintos',
      value: formatInt(k?.autores_distintos),
      subtitle: 'Produção científica (Lattes)',
      icon: Users,
    },
  ]
})

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = props.data?.evolucao_anual ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Projetos', data: rows.map((r) => r.projetos) },
      { name: 'Orientações e bolsas', data: rows.map((r) => r.orientacoes) },
      { name: 'Obras únicas', data: rows.map((r) => r.obras_unicas) },
    ],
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

const naturezaChart = computed<ChatChart | null>(() => {
  const rows = props.data?.projetos_por_natureza ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => formatDomainLabel(r.natureza)),
    series: [{ name: 'Projetos', data: rows.map((r) => r.total) }],
  }
})

const entityOptions: EntityOption[] = [
  { key: 'projetos', label: 'Projetos de pesquisa', searchPlaceholder: 'Buscar por título, coordenador, palavra-chave ou parceiro…' },
  { key: 'bolsas', label: 'Orientações e bolsas', searchPlaceholder: 'Buscar por plano de trabalho, projeto, orientando, orientador ou programa…' },
  { key: 'producoes', label: 'Produção científica', searchPlaceholder: 'Buscar por título da obra, autor, periódico ou tipo…' },
  { key: 'pesquisadores', label: 'Pesquisadores (Lattes)', searchPlaceholder: 'Buscar por nome, titulação, área ou linha de pesquisa…' },
  { key: 'grupos', label: 'Grupos CNPq', searchPlaceholder: 'Buscar por nome do grupo, líder, área ou parceiro…' },
]

const tableFilters = computed(() => ({
  campus: props.filters.campus,
  ano: props.filters.ano,
  grande_area: props.filters.pesquisaGrandeArea,
  natureza_projeto: props.filters.naturezaProjeto,
  programa_fomento: props.filters.programaFomento,
}))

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
        title="Evolução anual de pesquisa e produção"
        :subtitle="filters.ano ? `Projetos cadastrados, orientações/bolsas e obras científicas únicas em ${filters.ano}.` : 'Projetos cadastrados, orientações/bolsas e obras científicas únicas por ano (a partir de 2015).'"
        :chart="evolucaoChart"
        default-type="line"
        :loading="loading"
        empty-text="Sem dados anuais para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-pesq-programas"
        title="Orientações por programa de fomento"
        subtitle="Distribuição entre orientações bolsistas e voluntárias nos principais programas do SigPesq."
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

      <InicioChartCard
        test-id="inicio-chart-pesq-natureza"
        title="Projetos por natureza"
        subtitle="Pesquisa aplicada vs. pesquisa básica (cadastros completos no SigPesq)."
        :chart="naturezaChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem projetos com natureza informada para este recorte."
      />
    </div>

    <InicioEntityTable
      title="Diretório de Pesquisa, Produção e Grupos"
      subtitle="Pesquise localmente sem chave de API e exporte o recorte filtrado em CSV ou Excel."
      :entities="entityOptions"
      :filter-params="tableFilters"
      :reload-seq="reloadSeq"
    />

    <InicioChatBridge
      title="Precisa cruzar projetos, grupos e produções?"
      description="Faça perguntas específicas ao Chat sobre coautoria, vigência de bolsas ou histórico de pesquisadores."
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
