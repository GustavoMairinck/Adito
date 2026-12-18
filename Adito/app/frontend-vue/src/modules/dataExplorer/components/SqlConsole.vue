<script setup lang="ts">
import { computed, onMounted, ref, watch, type Component } from 'vue'
import { AreaChart, BarChart2, BarChartHorizontal, Check, Loader2, PieChart, Pin, Play, Table2, TrendingUp } from 'lucide-vue-next'
import { CoreError, call } from '@/common/api/core'
import ChatPinModal from '@/modules/chat/components/ChatPinModal.vue'
import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'
import { buildChart, isScalarResultData } from '@/modules/chat/composables/useChatApi'
import { CHAT_CHART_TYPES, canUsePie, defaultChartType, type ChatChartType } from '@/modules/chat/utils/chartType'
import { usePersonalDashboard } from '@/modules/dashboard/composables/usePersonalDashboard'
import DataTable from './DataTable.vue'
import type { DataValue } from '../types'

const props = defineProps<{
  id: string
  contextoId: string
  tables: string[]
  initialSql?: string
  autoRun?: boolean
}>()

interface SqlResult {
  columns: string[]
  rows: Record<string, DataValue>[]
  truncated: boolean
  sql: string
}

const sql = ref(props.initialSql || '')
const running = ref(false)
const error = ref('')
const result = ref<SqlResult | null>(null)
const view = ref<'table' | 'chart'>('table')
const chartType = ref<ChatChartType>('bar')
const pinOpen = ref(false)
const pinTitle = ref('')
const pinning = ref(false)
const pinned = ref(false)
const { createWidget } = usePersonalDashboard()
let autoRan = false

const scalar = computed(() => isScalarResultData(result.value?.rows as Record<string, any>[]))
const scalarValue = computed(() => {
  const value = result.value?.rows[0]?.[result.value.columns[0]]
  return typeof value === 'number' ? value.toLocaleString('pt-BR') : String(value ?? '—')
})
const chart = computed(() => (result.value && !scalar.value ? buildChart(result.value.rows as Record<string, any>[]) : null))
const columns = computed(() => result.value?.columns.map(name => ({ name, type: '' })) ?? [])
const CHART_ICONS: Record<ChatChartType, Component> = {
  bar: BarChart2,
  horizontal_bar: BarChartHorizontal,
  line: TrendingUp,
  area: AreaChart,
  pie: PieChart,
}
// Pizza só com uma série, sem negativos e com algum valor positivo, como no chat.
const pieAvailable = computed(() => canUsePie(chart.value?.series))

// Trocar de base invalida o resultado: fixar no painel salvaria a consulta da base antiga na nova.
watch(() => props.contextoId, (nextId) => {
  result.value = null
  error.value = ''
  pinned.value = false
  if (props.autoRun && props.initialSql && nextId && !autoRan) {
    autoRan = true
    void run()
  }
})

onMounted(() => {
  if (props.autoRun && props.initialSql && props.contextoId && !autoRan) {
    autoRan = true
    void run()
  }
})

async function run() {
  if (!sql.value.trim() || running.value) return
  running.value = true
  error.value = ''
  try {
    const data = await call<SqlResult>('explorer.sql', { contexto_id: props.contextoId, sql: sql.value })
    result.value = data
    pinned.value = false
    chartType.value = defaultChartType(data.rows as Record<string, any>[])
    if (!buildChart(data.rows as Record<string, any>[])) view.value = 'table'
  } catch (err) {
    error.value = err instanceof CoreError && typeof err.data?.detail === 'string'
      ? err.data.detail
      : 'Não foi possível executar a consulta.'
  } finally {
    running.value = false
  }
}

function openPin() {
  pinTitle.value = result.value?.sql.replace(/\s+/g, ' ').slice(0, 50) ?? 'Consulta'
  pinOpen.value = true
}

async function savePin() {
  if (!result.value) return
  pinning.value = true
  const type = scalar.value ? 'metric_card' : view.value === 'chart' ? chartType.value : 'table'
  try {
    await createWidget({
      title: pinTitle.value,
      question_original: result.value.sql,
      sql_validated: result.value.sql,
      contexto: props.contextoId,
      chart_type: type,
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
</script>

<template>
  <div class="space-y-4">
    <div class="rounded-xl border border-border-subtle bg-surface p-4 shadow-card">
      <label :for="`${id}-sql`" class="eyebrow mb-1.5 block px-0.5">Consulta SQL</label>
      <textarea
        :id="`${id}-sql`"
        v-model="sql"
        rows="5"
        spellcheck="false"
        placeholder="SELECT coluna, COUNT(*) AS total FROM tabela GROUP BY coluna"
        class="w-full resize-y rounded-lg border border-border-subtle bg-surface px-3 py-2.5 font-mono text-sm text-text-primary shadow-card placeholder:font-sans placeholder:text-text-muted transition-colors hover:border-[var(--brand-primary)]/50 focus:border-[var(--brand-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--brand-primary)]/20 dark:hover:border-[#68d388]/50 dark:focus:border-[#68d388]"
        @keydown.ctrl.enter.prevent="run"
        @keydown.meta.enter.prevent="run"
      />
      <div class="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p class="min-w-0 text-xs text-text-muted">
          Somente <code class="font-mono">SELECT</code>, com as colunas listadas (sem <code class="font-mono">*</code>).
          Tabelas: <code v-for="(table, index) in tables" :key="table" class="font-mono">{{ table }}{{ index < tables.length - 1 ? ', ' : '' }}</code>
        </p>
        <button type="button" class="btn-primary flex items-center gap-1.5" :disabled="running || !sql.trim()" @click="run">
          <Loader2 v-if="running" :size="15" class="animate-spin" aria-hidden="true" />
          <Play v-else :size="15" aria-hidden="true" />
          Executar
        </button>
      </div>
    </div>

    <p v-if="error" role="alert" class="whitespace-pre-wrap rounded-xl bg-red-600 p-4 font-mono text-sm font-medium text-white">{{ error }}</p>

    <div
      v-if="result"
      :class="['overflow-hidden rounded-xl border border-border-subtle bg-surface shadow-sm transition-opacity', running ? 'opacity-60' : '']"
    >
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle p-4">
        <p class="text-sm text-text-secondary" role="status">
          {{ scalar ? 'Valor único' : `${result.rows.length.toLocaleString('pt-BR')} ${result.rows.length === 1 ? 'linha' : 'linhas'}` }}
          <span v-if="result.truncated" class="text-text-muted">· mostrando as primeiras 1.000</span>
        </p>
        <div class="flex flex-wrap items-center gap-2">
          <div
            v-if="!scalar && view === 'chart'"
            class="flex items-center gap-0.5 rounded-lg bg-surface-elevated p-1"
            role="group"
            aria-label="Tipo de gráfico"
          >
            <button
              v-for="option in CHAT_CHART_TYPES"
              :key="option.value"
              type="button"
              :disabled="option.value === 'pie' && !pieAvailable"
              :aria-label="option.label"
              :aria-pressed="chartType === option.value"
              :title="option.value === 'pie' && !pieAvailable ? 'Pizza disponível apenas com uma série de valores positivos' : option.label"
              :class="[
                'rounded-md p-1.5 transition-all',
                chartType === option.value
                  ? 'border border-border-subtle bg-surface text-accent shadow-xs'
                  : 'border border-transparent text-text-secondary hover:bg-surface/60 hover:text-text-primary',
                option.value === 'pie' && !pieAvailable ? 'cursor-not-allowed opacity-40 hover:bg-transparent hover:text-text-secondary' : 'cursor-pointer'
              ]"
              @click="chartType = option.value"
            >
              <component :is="CHART_ICONS[option.value]" :size="15" aria-hidden="true" />
            </button>
          </div>
          <div v-if="!scalar && chart" class="flex gap-1 rounded-lg bg-surface-elevated p-1" role="group" aria-label="Visualização do resultado">
            <button
              type="button"
              :aria-pressed="view === 'table'"
              :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', view === 'table' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
              @click="view = 'table'"
            >
              <Table2 :size="15" aria-hidden="true" />
              Tabela
            </button>
            <button
              type="button"
              :aria-pressed="view === 'chart'"
              :class="['flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs transition-colors', view === 'chart' ? 'bg-surface text-accent shadow-sm' : 'text-text-secondary hover:text-text-primary']"
              @click="view = 'chart'"
            >
              <BarChart2 :size="15" aria-hidden="true" />
              Gráfico
            </button>
          </div>
          <button type="button" class="btn-secondary flex items-center gap-1.5 text-xs" :disabled="pinned" @click="openPin">
            <Check v-if="pinned" :size="14" aria-hidden="true" />
            <Pin v-else :size="14" aria-hidden="true" />
            {{ pinned ? 'Fixado no Meu Painel' : 'Fixar no Meu Painel' }}
          </button>
        </div>
      </div>
      <div v-if="scalar" class="px-6 py-10 text-center">
        <p class="eyebrow">{{ result.columns[0] }}</p>
        <p class="mt-2 font-mono text-4xl font-semibold tabular-nums text-text-primary">{{ scalarValue }}</p>
      </div>
      <div v-else-if="view === 'chart' && chart" class="p-4">
        <ChatResultChart :chart="chart" :type="chartType" row-limit="all" />
      </div>
      <DataTable v-else :rows="result.rows" :columns="columns" />
    </div>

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
