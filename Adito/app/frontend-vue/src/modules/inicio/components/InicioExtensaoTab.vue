<script setup lang="ts">
import { computed } from 'vue'
import {
  AlertTriangle,
  Award,
  Clock,
  FileWarning,
  Handshake,
  Landmark,
  UserCheck,
  Users,
} from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioExtensaoData, InicioFiltersState } from '../types'
import { formatInt } from '../utils/chartOptions'
import InicioChartCard from './InicioChartCard.vue'
import InicioChatBridge from './InicioChatBridge.vue'
import InicioEntityTable, { type EntityOption } from './InicioEntityTable.vue'
import InicioKpiGrid, { type InicioKpiItem } from './InicioKpiGrid.vue'

const props = defineProps<{
  data: InicioExtensaoData | null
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
      key: 'ext-acoes',
      title: 'Ações cadastradas',
      value: formatInt(k?.total_acoes),
      subtitle: `${formatInt(k?.acoes_extensao)} com natureza Extensão`,
      icon: Handshake,
    },
    {
      key: 'ext-publico',
      title: 'Público atendido',
      value: formatInt(k?.publico_distinto),
      subtitle: `${formatInt(k?.total_participacoes)} participações registradas`,
      icon: Users,
    },
    {
      key: 'ext-certificados',
      title: 'Certificados emitidos',
      value: formatInt(k?.total_certificados),
      subtitle: `${formatInt(Math.round(k?.carga_horaria_total ?? 0))} h de carga horária`,
      icon: Award,
    },
    {
      key: 'ext-extensionistas',
      title: 'Extensionistas distintos',
      value: formatInt(k?.extensionistas_distintos),
      subtitle: 'Coordenadores + equipe de execução',
      icon: UserCheck,
    },
    {
      key: 'ext-fomento',
      title: 'Ações com fomento externo',
      value: formatInt(k?.acoes_fomento_externo),
      subtitle: 'Exclui recurso próprio / sem fomento',
      icon: Landmark,
    },
    {
      key: 'ext-pendencias',
      title: 'Pendências de relatório',
      value: formatInt(k?.pendencias_relatorio),
      subtitle: 'Ações sem relatório aprovado',
      icon: FileWarning,
    },
    {
      key: 'ext-sem-part',
      title: 'Ações sem participação',
      value: formatInt(k?.acoes_sem_participacao),
      subtitle: 'Sem público inscrito registrado',
      icon: AlertTriangle,
    },
    {
      key: 'ext-carga',
      title: 'Carga horária total',
      value: `${formatInt(Math.round(k?.carga_horaria_total ?? 0))} h`,
      subtitle: 'Soma das participações (sem valores em R$)',
      icon: Clock,
    },
  ]
})

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = props.data?.evolucao_anual ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Ações cadastradas', data: rows.map((r) => r.acoes) },
      { name: 'Público distinto', data: rows.map((r) => r.publico_distinto) },
    ],
  }
})

const tipoChart = computed<ChatChart | null>(() => {
  const rows = props.data?.acoes_por_tipo ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => r.tipo_acao),
    series: [{ name: 'Ações', data: rows.map((r) => r.total) }],
  }
})

const areaChart = computed<ChatChart | null>(() => {
  const rows = props.data?.acoes_por_area ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => r.grande_area),
    series: [{ name: 'Ações', data: rows.map((r) => r.total) }],
  }
})

const equipeChart = computed<ChatChart | null>(() => {
  const rows = props.data?.equipe_por_vinculo ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => r.vinculo),
    series: [
      { name: 'Pessoas distintas', data: rows.map((r) => r.pessoas_distintas) },
      { name: 'Vínculos em atividades', data: rows.map((r) => r.vinculos) },
    ],
  }
})

const entityOptions: EntityOption[] = [
  { key: 'acoes', label: 'Ações de extensão', searchPlaceholder: 'Buscar por título, coordenador, tipo, área ou fomento…' },
  { key: 'fomento', label: 'Fomento externo', searchPlaceholder: 'Buscar por órgão de fomento, título ou coordenador…' },
  { key: 'pendencias', label: 'Pendências de relatório', searchPlaceholder: 'Buscar ações sem relatório aprovado…' },
  { key: 'sem_participacao', label: 'Sem participação', searchPlaceholder: 'Buscar ações sem público registrado…' },
  { key: 'extensionistas', label: 'Extensionistas e equipe', searchPlaceholder: 'Buscar por nome, vínculo, papel ou ação…' },
]

const tableFilters = computed(() => ({
  campus: props.filters.campus,
  ano: props.filters.ano,
  grande_area: props.filters.extensaoGrandeArea,
  natureza: props.filters.naturezaExtensao,
  tipo_acao: props.filters.tipoAcao,
}))

const chatSuggestions = computed<InicioChatSuggestion[]>(() => {
  const escopo = `no ${props.campusLabel}`
  return [
    {
      label: 'Quais ações de extensão tiveram maior público distinto atendido?',
      query: 'Quais as 10 ações de extensão com maior público distinto atendido e qual o total de certificados emitidos em cada uma?',
    },
    {
      label: `Qual a distribuição por vínculo e papel da equipe de extensão ${escopo}?`,
      query: `Qual a distribuição por vínculo e papel da equipe de execução dos projetos de extensão ${escopo}?`,
    },
    {
      label: `Quais ações de extensão ${escopo} possuem fomento externo?`,
      query: `Quais ações de extensão ${escopo} possuem fomento externo e quais órgãos financiaram cada uma?`,
    },
  ]
})
</script>

<template>
  <div data-testid="inicio-tab-extensao" class="space-y-6">
    <InicioKpiGrid :items="kpiItems" :loading="loading" />

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <InicioChartCard
        test-id="inicio-chart-ext-evolucao"
        title="Evolução anual de ações e público"
        :subtitle="filters.ano ? `Ações cadastradas e pessoas distintas atendidas em ${filters.ano}.` : 'Ações cadastradas (por ano de cadastro) e pessoas distintas atendidas por ano (a partir de 2015).'"
        :chart="evolucaoChart"
        default-type="line"
        :loading="loading"
        empty-text="Sem dados anuais para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-ext-tipo"
        title="Ações por tipo"
        subtitle="Distribuição de cursos, eventos, projetos, programas e prestação de serviço."
        :chart="tipoChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem ações para os filtros selecionados."
      />

      <InicioChartCard
        test-id="inicio-chart-ext-area"
        title="Temas e grandes áreas"
        subtitle="Principais grandes áreas temáticas atendidas pelas ações."
        :chart="areaChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem grandes áreas informadas neste recorte."
      />

      <InicioChartCard
        test-id="inicio-chart-ext-equipe"
        title="Equipe de execução por vínculo"
        subtitle="Pessoas distintas e vínculos em atividades (alunos, servidores e convidados)."
        :chart="equipeChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem registros de equipe para os filtros selecionados."
      />
    </div>

    <InicioEntityTable
      title="Diretório de Extensão, Fomento e Pendências"
      subtitle="Consulte ações, fomento externo, relatórios pendentes e extensionistas sem chave de API, com exportação CSV/Excel."
      :entities="entityOptions"
      :filter-params="tableFilters"
      :reload-seq="reloadSeq"
    />

    <InicioChatBridge
      title="Precisa investigar alguma ação ou equipe em detalhe?"
      description="Abra o Chat com IA para cruzamentos entre extensão, pesquisa e atuação de pessoas."
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
