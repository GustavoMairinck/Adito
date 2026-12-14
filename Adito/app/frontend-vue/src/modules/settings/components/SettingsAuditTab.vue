<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import {
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Clock,
  Code2,
  Loader2,
  RefreshCw,
  Search,
  XCircle,
} from 'lucide-vue-next'
import { call } from '@/common/api/core'

interface QueryExecutionRow {
  id: string
  question_original?: string
  generated_sql?: string
  is_valid: boolean
  error_message?: string | null
  execution_time_ms?: number | null
  created_at: string
}

const queryExecutions = ref<QueryExecutionRow[]>([])
const loadingExecutions = ref(false)
const auditError = ref('')
const auditFilter = ref<'all' | 'valid' | 'invalid'>('all')
const auditSearchQuery = ref('')
const auditCurrentPage = ref(1)
const auditItemsPerPage = ref(10)
const expandedAuditId = ref<string | null>(null)

async function fetchQueryExecutions() {
  loadingExecutions.value = true
  auditError.value = ''
  try {
    const params: Record<string, string> = { limit: '100' }
    if (auditFilter.value === 'valid') params.is_valid = 'true'
    if (auditFilter.value === 'invalid') params.is_valid = 'false'
    const response = await call<QueryExecutionRow[]>('admin.query_executions', params)
    queryExecutions.value = Array.isArray(response) ? response : []
  } catch (error) {
    queryExecutions.value = []
    auditError.value = 'Não foi possível carregar o histórico de SQL.'
    console.error('Erro ao buscar auditoria de SQL:', error)
  } finally {
    loadingExecutions.value = false
  }
}

const filteredAuditLogs = computed(() => {
  let logs = queryExecutions.value
  if (auditSearchQuery.value.trim()) {
    const q = auditSearchQuery.value.toLowerCase()
    logs = logs.filter((log) => log.question_original && log.question_original.toLowerCase().includes(q))
  }
  return logs
})

const auditStats = computed(() => {
  const total = queryExecutions.value.length
  const valid = queryExecutions.value.filter((log) => log.is_valid).length
  const invalid = total - valid
  return { total, valid, invalid }
})

const totalAuditPages = computed(() => Math.ceil(filteredAuditLogs.value.length / auditItemsPerPage.value))

const paginatedAuditLogs = computed(() => {
  const start = (auditCurrentPage.value - 1) * auditItemsPerPage.value
  const end = start + auditItemsPerPage.value
  return filteredAuditLogs.value.slice(start, end)
})

function nextAuditPage() {
  if (auditCurrentPage.value < totalAuditPages.value) auditCurrentPage.value++
}

function prevAuditPage() {
  if (auditCurrentPage.value > 1) auditCurrentPage.value--
}

watch(auditFilter, () => {
  auditCurrentPage.value = 1
  void fetchQueryExecutions()
})

watch(auditSearchQuery, () => {
  auditCurrentPage.value = 1
})

onMounted(() => {
  void fetchQueryExecutions()
})

defineExpose({
  reload: fetchQueryExecutions,
})
</script>

<template>
  <div class="space-y-6">
    <!-- Stats Cards -->
    <div class="grid grid-cols-1 gap-6 xl:grid-cols-3">
      <div class="premium-card p-6">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="text-xs font-bold uppercase tracking-[0.14em] text-text-muted">Total de Consultas</p>
            <p class="mt-2 text-4xl font-semibold tracking-[-0.04em] text-text-primary">{{ auditStats.total }}</p>
          </div>
          <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-[var(--brand-primary)]/20 bg-[var(--brand-primary)]/10">
            <Code2 class="h-6 w-6 text-[var(--brand-primary)] dark:text-[#68d388]" stroke-width="1.75" />
          </div>
        </div>
      </div>

      <div class="premium-card p-6">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="text-xs font-bold uppercase tracking-[0.14em] text-text-muted">Consultas Válidas</p>
            <p class="mt-2 text-4xl font-semibold tracking-[-0.04em] text-text-primary">{{ auditStats.valid }}</p>
          </div>
          <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-[var(--brand-primary)]/20 bg-[var(--brand-primary)]/10">
            <CheckCircle2 class="h-6 w-6 text-[var(--brand-primary)] dark:text-[#68d388]" stroke-width="1.75" />
          </div>
        </div>
      </div>

      <div class="premium-card p-6">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="text-xs font-bold uppercase tracking-[0.14em] text-text-muted">Consultas Inválidas</p>
            <p class="mt-2 text-4xl font-semibold tracking-[-0.04em] text-text-primary">{{ auditStats.invalid }}</p>
          </div>
          <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-[#C50707]/20 bg-[#C50707]/10 dark:border-red-400/25 dark:bg-red-500/15">
            <XCircle class="h-6 w-6 text-[#C50707] dark:text-red-300" stroke-width="1.75" />
          </div>
        </div>
      </div>
    </div>

    <!-- Toolbar -->
    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div class="flex flex-1 flex-wrap items-center gap-4">
        <div class="relative flex-1 md:max-w-md">
          <Search class="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted" stroke-width="2" />
          <input
            v-model="auditSearchQuery"
            type="text"
            placeholder="Pesquisar por pergunta..."
            class="w-full rounded-lg border border-border-subtle bg-surface py-2.5 pl-10 pr-4 text-sm text-text-primary placeholder-text-muted transition-all focus:border-[var(--brand-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--brand-primary)]/20"
          />
        </div>

        <div class="flex items-center gap-1 rounded-lg border border-border-subtle bg-surface p-1">
          <button
            v-for="f in [
              { key: 'all' as const, label: 'Todos' },
              { key: 'valid' as const, label: 'Válidos' },
              { key: 'invalid' as const, label: 'Inválidos' },
            ]"
            :key="f.key"
            type="button"
            :class="[
              'rounded-md px-4 py-1.5 text-xs font-semibold transition-all duration-200',
              auditFilter === f.key
                ? 'bg-surface-elevated text-text-primary shadow-sm'
                : 'text-text-secondary hover:bg-surface-elevated/50 hover:text-text-primary',
            ]"
            @click="auditFilter = f.key"
          >
            {{ f.label }}
          </button>
        </div>
      </div>

      <button
        type="button"
        class="btn-secondary flex items-center gap-2 text-xs"
        :disabled="loadingExecutions"
        @click="fetchQueryExecutions"
      >
        <RefreshCw :class="['h-3.5 w-3.5', loadingExecutions ? 'animate-spin' : '']" />
        Atualizar
      </button>
    </div>

    <div v-if="auditError" class="rounded-lg border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-400">
      {{ auditError }}
    </div>

    <!-- Audit List -->
    <div class="space-y-3">
      <div v-if="loadingExecutions" class="premium-card flex items-center justify-center py-16">
        <Loader2 class="h-6 w-6 animate-spin text-text-muted" />
      </div>

      <template v-else-if="paginatedAuditLogs.length > 0">
        <div
          v-for="log in paginatedAuditLogs"
          :key="log.id"
          :class="[
            'overflow-hidden rounded-xl border backdrop-blur-md transition-all duration-300',
            expandedAuditId === log.id
              ? 'border-accent/30 bg-surface-elevated/40'
              : 'border-border-subtle bg-surface/30 hover:border-border-standard hover:bg-surface/50',
          ]"
        >
          <button
            type="button"
            class="group flex w-full items-center gap-5 px-6 py-5 text-left transition-all"
            @click="expandedAuditId = expandedAuditId === log.id ? null : log.id"
          >
            <div class="min-w-0 flex-1">
              <p class="truncate text-sm font-semibold text-text-primary transition-colors group-hover:text-accent">
                {{ log.question_original || 'Pergunta não registrada' }}
              </p>
              <div class="mt-1 flex flex-wrap items-center gap-3 text-xs text-text-muted">
                <span class="flex items-center gap-1">
                  <Clock class="h-3 w-3" />
                  {{ new Date(log.created_at).toLocaleString('pt-BR') }}
                </span>
                <span v-if="log.execution_time_ms != null">{{ log.execution_time_ms }}ms</span>
              </div>
            </div>

            <div class="flex shrink-0 items-center gap-3">
              <span
                :class="[
                  'inline-flex shrink-0 items-center gap-1.5 rounded-md border px-3 py-1 text-xs font-bold uppercase tracking-widest',
                  log.is_valid
                    ? 'border-emerald-500/20 bg-emerald-500/5 text-emerald-500'
                    : 'border-red-500/20 bg-red-500/5 text-red-400',
                ]"
              >
                {{ log.is_valid ? 'Válida' : 'Inválida' }}
              </span>
              <div class="rounded-md border border-border-subtle bg-surface/50 p-1.5">
                <ChevronUp v-if="expandedAuditId === log.id" class="h-4 w-4 text-text-muted" />
                <ChevronDown v-else class="h-4 w-4 text-text-muted" />
              </div>
            </div>
          </button>

          <div v-if="expandedAuditId === log.id" class="border-t border-border-subtle bg-background/40">
            <div class="space-y-4 px-6 py-6">
              <p class="px-1 text-xs font-bold uppercase tracking-[0.2em] text-text-muted">SQL Gerado</p>
              <div class="relative overflow-hidden rounded-xl border border-border-subtle bg-primary dark:bg-black/20">
                <pre class="overflow-x-auto whitespace-pre-wrap p-6 font-mono text-sm leading-relaxed text-sky-700 dark:text-sky-400">{{ log.generated_sql }}</pre>
              </div>

              <div v-if="log.error_message" class="rounded-lg border border-red-500/20 bg-red-500/5 p-3">
                <p class="text-xs font-semibold text-red-400">Erro: {{ log.error_message }}</p>
              </div>
            </div>
          </div>
        </div>
      </template>

      <div v-else class="premium-card flex flex-col items-center gap-3 py-16 text-center">
        <Code2 class="h-10 w-10 text-text-muted opacity-40" />
        <p class="text-sm text-text-secondary">Nenhuma consulta encontrada.</p>
        <p class="text-xs text-text-muted">Perguntas feitas no chat que geram consultas serão listadas aqui.</p>
      </div>

      <div v-if="totalAuditPages > 1" class="flex items-center justify-between pt-2">
        <span class="text-sm text-text-secondary">
          Página {{ auditCurrentPage }} de {{ totalAuditPages }} ({{ filteredAuditLogs.length }} registros)
        </span>
        <div class="flex gap-2">
          <button
            type="button"
            :disabled="auditCurrentPage === 1"
            class="flex items-center gap-1 rounded-lg border border-border-subtle px-3 py-1.5 text-sm text-text-primary transition-colors hover:bg-surface-elevated/40 disabled:opacity-50"
            @click="prevAuditPage"
          >
            <ChevronLeft class="h-4 w-4" /> Anterior
          </button>
          <button
            type="button"
            :disabled="auditCurrentPage === totalAuditPages"
            class="flex items-center gap-1 rounded-lg border border-border-subtle px-3 py-1.5 text-sm text-text-primary transition-colors hover:bg-surface-elevated/40 disabled:opacity-50"
            @click="nextAuditPage"
          >
            Próxima <ChevronRight class="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
