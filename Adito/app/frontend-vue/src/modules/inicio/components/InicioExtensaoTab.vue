<script setup lang="ts">
import { computed } from 'vue'
import { ArrowRight, Award, Handshake, Table2, UserCheck, Users } from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioExtensaoData, InicioFiltersState } from '../types'
import { formatInt, formatMissingBeforeYear, isBeforeMinYear } from '../utils/chartOptions'
import InicioChartCard from './InicioChartCard.vue'
import InicioChatBridge from './InicioChatBridge.vue'
import InicioKpiGrid, { type InicioKpiItem } from './InicioKpiGrid.vue'

const props = defineProps<{
  data: InicioExtensaoData | null
  loading: boolean
  filters: InicioFiltersState
  campusLabel: string
  llmConfigured: boolean
}>()

const kpiItems = computed<InicioKpiItem[]>(() => {
  const k = props.data?.kpis
  const m = props.data?.anos_minimos
  const ano = props.filters.ano
  const acoesIndisp = isBeforeMinYear(ano, m?.acoes)
  const partIndisp = isBeforeMinYear(ano, m?.participacoes)
  const extMinCandidates = [m?.acoes, m?.equipe].filter((y): y is number => y != null)
  const extMinYear = extMinCandidates.length ? Math.min(...extMinCandidates) : null
  const extIndisp = isBeforeMinYear(ano, extMinYear)

  return [
    {
      key: 'ext-acoes',
      title: 'Ações cadastradas',
      value: acoesIndisp ? '—' : formatInt(k?.total_acoes),
      subtitle: acoesIndisp
        ? formatMissingBeforeYear(m!.acoes!)
        : `${formatInt(k?.acoes_extensao)} com natureza Extensão`,
      icon: Handshake,
    },
    {
      key: 'ext-publico',
      title: 'Público atendido',
      value: partIndisp ? '—' : formatInt(k?.publico_distinto),
      subtitle: partIndisp
        ? formatMissingBeforeYear(m!.participacoes!)
        : `${formatInt(k?.total_participacoes)} participações registradas`,
      icon: Users,
    },
    {
      key: 'ext-certificados',
      title: 'Certificados emitidos',
      value: partIndisp ? '—' : formatInt(k?.total_certificados),
      subtitle: partIndisp
        ? formatMissingBeforeYear(m!.participacoes!)
        : `${formatInt(Math.round(k?.carga_horaria_total ?? 0))} h de carga horária`,
      icon: Award,
    },
    {
      key: 'ext-extensionistas',
      title: 'Extensionistas distintos',
      value: extIndisp ? '—' : formatInt(k?.extensionistas_distintos),
      subtitle: extIndisp ? formatMissingBeforeYear(extMinYear!) : 'Coordenadores + equipe de execução',
      icon: UserCheck,
    },
  ]
})

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = (props.data?.evolucao_anual ?? []).filter((r) => r.acoes > 0)
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Ações cadastradas', data: rows.map((r) => r.acoes) },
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
  const rows = (props.data?.equipe_por_vinculo ?? []).filter((r) => r.pessoas_distintas > 0)
  if (!rows.length) return null
  return {
    categories: rows.map((r) => r.vinculo),
    series: [
      { name: 'Pessoas distintas', data: rows.map((r) => r.pessoas_distintas) },
    ],
  }
})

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
        title="Ações cadastradas por ano"
        :subtitle="filters.ano ? `Ações registradas em ${filters.ano}.` : 'Ações registradas por ano de cadastro (a partir de 2015).'"
        :chart="evolucaoChart"
        default-type="bar"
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
        subtitle="Pessoas distintas na equipe (alunos, servidores e convidados)."
        :chart="equipeChart"
        default-type="horizontal_bar"
        :loading="loading"
        empty-text="Sem registros de equipe para os filtros selecionados."
      />
    </div>

    <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-surface-elevated/45 px-4 py-3 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <Table2 class="h-4 w-4 shrink-0 text-accent" />
        Precisa consultar registro por registro ou montar cruzamentos?
      </span>
      <router-link
        to="/explorar"
        data-testid="inicio-ext-ir-explorar"
        class="inline-flex items-center gap-1 font-semibold text-accent hover:underline"
      >
        Abrir em Explorar dados
        <ArrowRight class="h-3.5 w-3.5" />
      </router-link>
    </div>

    <InicioChatBridge
      title="Quer saber algo mais específico sobre Extensão? Pergunte ao Chat do Adito"
      description="Pergunte em linguagem natural para cruzar ações, público atendido, equipes e parcerias do campus."
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
