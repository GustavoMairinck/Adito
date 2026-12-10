<script setup lang="ts">
import { computed } from 'vue'
import { Briefcase, DollarSign, Handshake, Users } from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioVisaoGeralData } from '../types'
import { formatCompactBrl, formatInt } from '../utils/chartOptions'
import InicioChartCard from './InicioChartCard.vue'
import InicioChatBridge from './InicioChatBridge.vue'
import InicioKpiGrid, { type InicioKpiItem } from './InicioKpiGrid.vue'

const props = defineProps<{
  data: InicioVisaoGeralData | null
  loading: boolean
  campusLabel: string
  ano: number | null
  llmConfigured: boolean
}>()

const kpiItems = computed<InicioKpiItem[]>(() => {
  const k = props.data?.kpis
  return [
    {
      key: 'vg-projetos',
      title: 'Projetos de pesquisa',
      value: formatInt(k?.projetos_pesquisa),
      subtitle: 'No Campus Serra',
      icon: Briefcase,
    },
    {
      key: 'vg-acoes',
      title: 'Ações de extensão e ensino',
      value: formatInt(k?.acoes_extensao),
      subtitle: 'Ações registradas no campus',
      icon: Handshake,
    },
    {
      key: 'vg-bolsas',
      title: 'Orientações e bolsas',
      value: formatInt(k?.orientacoes_bolsas),
      subtitle: `Fomento estimado: ${formatCompactBrl(k?.investimento_estimado)}`,
      icon: DollarSign,
    },
    {
      key: 'vg-publico',
      title: 'Público atendido',
      value: formatInt(k?.publico_atendido),
      subtitle: 'Pessoas distintas atendidas',
      icon: Users,
    },
  ]
})

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = (props.data?.evolucao_anual ?? []).filter(
    (r) => r.projetos_pesquisa > 0 || r.acoes_extensao > 0 || r.orientacoes_bolsas > 0,
  )
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Projetos de pesquisa', data: rows.map((r) => r.projetos_pesquisa) },
      { name: 'Ações de extensão e ensino', data: rows.map((r) => r.acoes_extensao) },
      { name: 'Orientações e bolsas', data: rows.map((r) => r.orientacoes_bolsas) },
    ],
  }
})

const publicoChart = computed<ChatChart | null>(() => {
  const rows = (props.data?.evolucao_anual ?? []).filter((r) => r.publico_atendido > 0)
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Público atendido', data: rows.map((r) => r.publico_atendido) },
    ],
  }
})

const chatSuggestions = computed<InicioChatSuggestion[]>(() => {
  const escopo = `no ${props.campusLabel}`
  const periodo = props.ano ? ` em ${props.ano}` : ''
  return [
    {
      label: `Quais pessoas atuam tanto em Pesquisa quanto em Extensão ${escopo}?`,
      query: `Quais pessoas atuam tanto em Pesquisa quanto em Extensão ${escopo}?`,
    },
    {
      label: `Quem pesquisa sobre Inteligência Artificial ${escopo}?`,
      query: `Quem trabalha ou pesquisa sobre Inteligência Artificial ${escopo}?`,
    },
    {
      label: `Quais empresas parceiras atuam ${escopo}${periodo}?`,
      query: `Quais empresas e instituições parceiras atuam ${escopo}${periodo}?`,
    },
  ]
})
</script>

<template>
  <div data-testid="inicio-tab-visao-geral" class="space-y-6">
    <InicioKpiGrid :items="kpiItems" :loading="loading" />

    <!-- Gráficos principais alinhados aos 4 indicadores da Visão Geral -->
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <InicioChartCard
        test-id="inicio-chart-vg-evolucao"
        title="Evolução anual comparada"
        :subtitle="ano ? `Projetos de pesquisa, ações de extensão e ensino e orientações/bolsas em ${ano}.` : 'Projetos de pesquisa, ações de extensão e ensino e orientações/bolsas por ano (a partir de 2015).'"
        :chart="evolucaoChart"
        default-type="line"
        :loading="loading"
        loading-text="Carregando evolução anual…"
        empty-text="Sem dados anuais para o recorte selecionado."
      />

      <InicioChartCard
        test-id="inicio-chart-vg-publico"
        title="Público atendido por ano"
        :subtitle="ano ? `Pessoas distintas alcançadas por ações de extensão e ensino em ${ano}.` : 'Pessoas distintas alcançadas por ações de extensão e ensino por ano (a partir de 2015).'"
        :chart="publicoChart"
        default-type="bar"
        :loading="loading"
        loading-text="Carregando público atendido…"
        empty-text="Sem dados de público atendido para o recorte selecionado."
      />
    </div>

    <InicioChatBridge
      title="Quer saber algo mais específico? Pergunte ao Chat do Adito"
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
