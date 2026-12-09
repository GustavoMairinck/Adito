<script setup lang="ts">
import { computed } from 'vue'
import {
  ArrowRight,
  Award,
  BookOpen,
  Briefcase,
  DollarSign,
  FlaskConical,
  GraduationCap,
  Handshake,
  Users,
} from 'lucide-vue-next'
import type { ChatChart } from '@/modules/chat/types'
import type { InicioChatSuggestion, InicioTabKey, InicioVisaoGeralData } from '../types'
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

const emit = defineEmits<{
  'select-tab': [tab: InicioTabKey]
}>()

const kpiItems = computed<InicioKpiItem[]>(() => {
  const k = props.data?.kpis
  return [
    {
      key: 'vg-projetos',
      title: 'Projetos de pesquisa',
      value: formatInt(k?.projetos_pesquisa),
      subtitle: 'SigPesq (sigilosos excluídos)',
      icon: Briefcase,
    },
    {
      key: 'vg-acoes',
      title: 'Ações de extensão e ensino',
      value: formatInt(k?.acoes_extensao),
      subtitle: 'Registros consolidados de extensão',
      icon: Handshake,
    },
    {
      key: 'vg-bolsas',
      title: 'Orientações e bolsas',
      value: formatInt(k?.orientacoes_bolsas),
      subtitle: `Estimativa: ${formatCompactBrl(k?.investimento_estimado)}`,
      badge: 'Estimativa',
      icon: DollarSign,
    },
    {
      key: 'vg-obras',
      title: 'Obras científicas únicas',
      value: formatInt(k?.obras_unicas),
      subtitle: 'Produção acadêmica (Lattes)',
      icon: BookOpen,
    },
    {
      key: 'vg-pesquisadores',
      title: 'Pesquisadores (Lattes)',
      value: formatInt(k?.pesquisadores_lattes),
      subtitle: props.ano ? 'Total do campus (sem filtro anual)' : 'Currículos públicos integrados',
      icon: GraduationCap,
    },
    {
      key: 'vg-grupos',
      title: 'Grupos certificados',
      value: formatInt(k?.grupos_certificados),
      subtitle: props.ano ? 'Total do campus (sem filtro anual)' : 'Diretório CNPq / DGP',
      icon: Award,
    },
    {
      key: 'vg-publico',
      title: 'Público atendido',
      value: formatInt(k?.publico_atendido),
      subtitle: 'Pessoas distintas em extensão',
      icon: Users,
    },
    {
      key: 'vg-investimento',
      title: 'Fomento estimado em bolsas',
      value: formatCompactBrl(k?.investimento_estimado),
      subtitle: 'Cálculo por cotas e datas',
      badge: 'Estimativa',
      icon: FlaskConical,
    },
  ]
})

const evolucaoChart = computed<ChatChart | null>(() => {
  const rows = props.data?.evolucao_anual ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => String(r.ano)),
    series: [
      { name: 'Projetos de pesquisa', data: rows.map((r) => r.projetos_pesquisa) },
      { name: 'Ações de extensão', data: rows.map((r) => r.acoes_extensao) },
      { name: 'Orientações e bolsas', data: rows.map((r) => r.orientacoes_bolsas) },
      { name: 'Obras científicas', data: rows.map((r) => r.obras_unicas) },
    ],
  }
})

const areasChart = computed<ChatChart | null>(() => {
  const rows = props.data?.grandes_areas ?? []
  if (!rows.length) return null
  return {
    categories: rows.map((r) => r.grande_area),
    series: [
      { name: 'Projetos de pesquisa', data: rows.map((r) => r.projetos_pesquisa) },
      { name: 'Ações de extensão', data: rows.map((r) => r.acoes_extensao) },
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

    <!-- Atalhos rápidos para os dois painéis detalhados -->
    <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
      <button
        type="button"
        data-testid="inicio-atalho-pesquisa"
        class="group flex items-center justify-between rounded-xl border border-border-subtle bg-surface p-5 text-left shadow-premium transition-colors hover:border-[var(--brand-primary)]/40"
        @click="emit('select-tab', 'pesquisa')"
      >
        <div class="space-y-1">
          <p class="text-xs font-semibold uppercase tracking-[0.06em] text-accent">
            Pesquisa e Produção
          </p>
          <h2 class="text-base font-semibold text-text-primary">
            Explorar projetos, bolsas, grupos CNPq e currículos Lattes
          </h2>
          <p class="text-xs text-text-secondary">
            Gráficos detalhados, busca local por tema ou pesquisador e exportação CSV/Excel.
          </p>
        </div>
        <ArrowRight class="h-5 w-5 shrink-0 text-text-secondary transition-transform group-hover:translate-x-1 group-hover:text-text-primary" />
      </button>

      <button
        type="button"
        data-testid="inicio-atalho-extensao"
        class="group flex items-center justify-between rounded-xl border border-border-subtle bg-surface p-5 text-left shadow-premium transition-colors hover:border-[var(--brand-primary)]/40"
        @click="emit('select-tab', 'extensao')"
      >
        <div class="space-y-1">
          <p class="text-xs font-semibold uppercase tracking-[0.06em] text-accent">
            Extensão e Comunidade
          </p>
          <h2 class="text-base font-semibold text-text-primary">
            Explorar ações, público atendido, fomento e pendências
          </h2>
          <p class="text-xs text-text-secondary">
            Distribuição por tipo/natureza, equipe de execução, relatórios pendentes e exportação.
          </p>
        </div>
        <ArrowRight class="h-5 w-5 shrink-0 text-text-secondary transition-transform group-hover:translate-x-1 group-hover:text-text-primary" />
      </button>
    </div>

    <!-- Gráficos principais no padrão do Adito -->
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <InicioChartCard
        test-id="inicio-chart-vg-evolucao"
        title="Evolução anual comparada"
        :subtitle="ano ? `Projetos de pesquisa, ações de extensão, orientações e obras científicas únicas em ${ano}.` : 'Projetos de pesquisa, ações de extensão, orientações e obras científicas únicas por ano (a partir de 2015).'"
        :chart="evolucaoChart"
        default-type="line"
        :loading="loading"
        loading-text="Carregando evolução anual…"
        empty-text="Sem dados anuais para o recorte selecionado."
      />

      <InicioChartCard
        test-id="inicio-chart-vg-areas"
        title="Principais grandes áreas"
        subtitle="Projetos de pesquisa e ações de extensão por grande área do conhecimento."
        :chart="areasChart"
        default-type="horizontal_bar"
        :loading="loading"
        loading-text="Carregando grandes áreas…"
        empty-text="Sem grandes áreas registradas para este recorte."
      />
    </div>

    <InicioChatBridge
      title="Quer cruzar bases ou fazer uma pergunta específica?"
      description="Use o Chat com IA do Adito para perguntas abertas sobre pessoas, projetos, parcerias e produção."
      :suggestions="chatSuggestions"
      :llm-configured="llmConfigured"
    />
  </div>
</template>
