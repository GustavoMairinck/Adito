<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  AreaChart,
  BarChart2,
  BarChartHorizontal,
  PieChart,
  TrendingUp,
} from 'lucide-vue-next'
import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'
import type { ChatChart } from '@/modules/chat/types'
import { CHAT_CHART_TYPES, canUsePie, type ChatChartType } from '@/modules/chat/utils/chartType'

const props = withDefaults(
  defineProps<{
    title: string
    subtitle?: string
    chart: ChatChart | null
    defaultType?: ChatChartType
    rowLimit?: number | 'all'
    loading?: boolean
    loadingText?: string
    emptyText?: string
    testId?: string
  }>(),
  {
    subtitle: undefined,
    defaultType: 'horizontal_bar',
    rowLimit: 'all',
    loading: false,
    loadingText: 'Carregando…',
    emptyText: 'Sem dados para os filtros selecionados.',
    testId: undefined,
  },
)

const chartTypeIcons = {
  bar: BarChart2,
  horizontal_bar: BarChartHorizontal,
  line: TrendingUp,
  area: AreaChart,
  pie: PieChart,
} as const

const pieUnavailableReason = 'Pizza só funciona com uma única série de valores, sem números negativos'

const selectedType = ref<ChatChartType | null>(null)

watch(
  () => props.defaultType,
  () => {
    selectedType.value = null
  },
)

const hasData = computed(
  () => Boolean(props.chart?.categories?.length && props.chart?.series?.length),
)

const isPieAvailable = computed(() => canUsePie(props.chart?.series))

const activeType = computed<ChatChartType>(() => {
  const chosen = selectedType.value ?? props.defaultType
  if (chosen === 'pie' && !isPieAvailable.value) {
    return props.defaultType === 'pie' ? 'bar' : props.defaultType
  }
  return chosen
})

function selectChartType(type: ChatChartType) {
  if (type === 'pie' && !isPieAvailable.value) return
  selectedType.value = type
}

function chartTypeTitle(type: ChatChartType, label: string): string {
  if (type === 'pie' && !isPieAvailable.value) return pieUnavailableReason
  return `Mostrar em ${label.toLowerCase()}`
}
</script>

<template>
  <section
    :data-testid="testId"
    class="overflow-visible rounded-xl border border-border-subtle bg-surface p-5 shadow-premium"
  >
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div class="min-w-0 flex-1">
        <h3 class="text-base font-semibold text-text-primary">{{ title }}</h3>
        <p v-if="subtitle" class="mt-0.5 text-xs text-text-secondary">
          {{ subtitle }}
        </p>
      </div>

      <div
        v-if="hasData"
        class="flex shrink-0 items-center gap-1 rounded-lg border border-border-subtle bg-surface-elevated/45 p-1 dark:border-white/[0.06] dark:bg-white/5"
        role="group"
        aria-label="Tipo de gráfico"
      >
        <button
          v-for="option in CHAT_CHART_TYPES"
          :key="option.value"
          type="button"
          :class="[
            'rounded-md p-1.5 transition-all',
            activeType === option.value
              ? 'border border-border-subtle bg-surface text-primary shadow-premium dark:bg-slate-700 dark:text-white'
              : 'border border-transparent text-text-secondary hover:bg-surface/60 hover:text-primary dark:hover:text-white',
            option.value === 'pie' && !isPieAvailable
              ? 'cursor-not-allowed opacity-40 hover:bg-transparent hover:text-text-secondary'
              : 'cursor-pointer',
          ]"
          :title="chartTypeTitle(option.value, option.label)"
          :aria-label="option.label"
          :aria-pressed="activeType === option.value"
          :aria-disabled="option.value === 'pie' && !isPieAvailable ? 'true' : undefined"
          :data-chart-type="option.value"
          @click="selectChartType(option.value)"
        >
          <component :is="chartTypeIcons[option.value]" class="h-4 w-4" />
        </button>
      </div>
    </div>

    <ChatResultChart
      v-if="hasData && chart"
      :chart="chart"
      :type="activeType"
      :row-limit="rowLimit"
    />
    <p v-else class="py-12 text-center text-sm text-text-secondary">
      {{ loading ? loadingText : emptyText }}
    </p>
  </section>
</template>
