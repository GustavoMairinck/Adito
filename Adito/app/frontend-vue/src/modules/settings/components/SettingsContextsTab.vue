<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Clock,
  Database,
  Loader2,
  RefreshCw,
  Search,
  X,
  XCircle,
} from 'lucide-vue-next'
import { call } from '@/common/api/core'
import ConfirmModal from '@/common/components/feedback/ConfirmModal.vue'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import { formatBaseVersion } from '@/modules/chat/utils/historyGroups'

const props = defineProps<{
  activeLlmLabel: string
  supportsEmbeddings: boolean
}>()

const emit = defineEmits<{
  'sync-state-change': [running: boolean]
  'sync-finished': []
}>()

const {
  status: baseStatus,
  app: appUpdate,
  dadosNovos,
  verificando,
  erroVerificacao,
  verificar,
} = useAtualizacoes()

const baseCheckFeedback = ref<{ type: 'info' | 'error'; text: string } | null>(null)
const formattedBaseSync = computed(() => formatBaseVersion(baseStatus.value?.versao))

async function checkUpdatesNow() {
  baseCheckFeedback.value = null
  await verificar({ forcar: true })
  if (baseStatus.value?.desenvolvimento) {
    baseCheckFeedback.value = {
      type: 'info',
      text: 'Modo desenvolvimento: a base local do repositório é usada diretamente.',
    }
    return
  }
  if (erroVerificacao.value) {
    baseCheckFeedback.value = {
      type: 'error',
      text: 'Não foi possível verificar atualizações agora (sem conexão ou serviço indisponível).',
    }
    return
  }
  if (appUpdate.value && dadosNovos.value) {
    baseCheckFeedback.value = {
      type: 'info',
      text: `Há novas versões do aplicativo (${appUpdate.value.version}) e da base de dados (${formatBaseVersion(dadosNovos.value.versao) || dadosNovos.value.versao}) disponíveis.`,
    }
    return
  }
  if (appUpdate.value) {
    baseCheckFeedback.value = {
      type: 'info',
      text: `Nova versão do aplicativo disponível (${appUpdate.value.version}). Use "Atualização disponível" na barra lateral.`,
    }
    return
  }
  if (dadosNovos.value) {
    baseCheckFeedback.value = {
      type: 'info',
      text: `Nova versão de dados disponível (${formatBaseVersion(dadosNovos.value.versao) || dadosNovos.value.versao}).`,
    }
    return
  }
  if (!baseStatus.value) {
    baseCheckFeedback.value = {
      type: 'error',
      text: 'Não foi possível consultar o status da base local no momento.',
    }
    return
  }
  baseCheckFeedback.value = {
    type: 'info',
    text: 'Aplicativo e base local já estão na versão mais recente.',
  }
}

interface EtlTriggeredRun {
  dagId: string
  label: string
  dagRunId: string
  state: string
  triggeredAt: string | null
}

interface EtlLog {
  id: number
  timestamp: string
  message: string
  status: 'running' | 'success' | 'error' | 'cancelled'
  totalRecords: number
  changedRecords: number
  rows?: unknown[]
  runs: EtlTriggeredRun[]
}

interface ContextoCarregado {
  id: string
  slug: string
  nome: string
  descricao: string
  ativo: boolean
  tabelas: string[]
  rag_itens: number
  valores: number
  atualizado_em: string | null
  erros: string[]
}

const etlSyncing = ref(false)
const etlDispatchLocked = ref(false)
const confirmSync = ref(false)
const confirmCancelOpen = ref(false)
const syncCancelledNotice = ref('')
const expandedLog = ref<number | null>(null)
let activeSyncController: AbortController | null = null

const etlSearchQuery = ref('')
const etlCurrentPage = ref(1)
const etlItemsPerPage = ref(3)

const etlLogs = ref<EtlLog[]>((() => {
  try {
    const saved = localStorage.getItem('adito_etl_logs')
    const parsed: EtlLog[] = saved ? JSON.parse(saved) : []
    if (!Array.isArray(parsed)) return []
    // Normaliza eventuais registros legados que ficaram presos em 'running' após fechamento abrupto.
    return parsed.map((log) =>
      log.status === 'running'
        ? { ...log, status: 'error' as const, message: log.message || 'Carga interrompida antes da conclusão.' }
        : log,
    )
  } catch {
    return []
  }
})())

watch(
  etlLogs,
  (newVal) => {
    try {
      localStorage.setItem('adito_etl_logs', JSON.stringify(newVal))
    } catch {
      // ignora indisponibilidade de storage
    }
  },
  { deep: true },
)

const filteredEtlLogs = computed(() => {
  let logs = etlLogs.value
  if (etlSearchQuery.value.trim()) {
    const q = etlSearchQuery.value.toLowerCase()
    logs = logs.filter(
      (log) =>
        log.message.toLowerCase().includes(q) ||
        new Date(log.timestamp).toLocaleDateString('pt-BR').includes(q),
    )
  }
  return logs
})

const hasRunningEtl = computed(() => etlDispatchLocked.value || etlSyncing.value)

watch(hasRunningEtl, (running) => {
  emit('sync-state-change', running)
})

const syncConfirmMessage = computed(() => {
  const embInfo = props.supportsEmbeddings
    ? `Com o provedor ativo (${props.activeLlmLabel}), o RAG e o índice de valores de cada contexto válido serão reindexados. `
    : `O provedor ativo (${props.activeLlmLabel}) não gera embeddings: os contextos serão recarregados e validados sem indexação vetorial. `
  return (
    'Os contextos do aplicativo e da sua pasta de dados serão recarregados e validados contra o dados.db. ' +
    embInfo +
    'Deseja continuar?'
  )
})

const totalEtlPages = computed(() => Math.ceil(filteredEtlLogs.value.length / etlItemsPerPage.value))

const paginatedEtlLogs = computed(() => {
  const start = (etlCurrentPage.value - 1) * etlItemsPerPage.value
  const end = start + etlItemsPerPage.value
  return filteredEtlLogs.value.slice(start, end)
})

function nextPage() {
  if (etlCurrentPage.value < totalEtlPages.value) etlCurrentPage.value++
}

function prevPage() {
  if (etlCurrentPage.value > 1) etlCurrentPage.value--
}

watch(etlSearchQuery, () => {
  etlCurrentPage.value = 1
})

function isCanceledError(error: unknown): boolean {
  if (!error || typeof error !== 'object') return false
  const e = error as { name?: string; status?: number; response?: { status?: number } }
  return e.name === 'CanceledError' || e.status === 499 || e.response?.status === 499
}

function releaseEtlLock() {
  etlDispatchLocked.value = false
  etlSyncing.value = false
}

function abortSync() {
  confirmCancelOpen.value = false
  activeSyncController?.abort()
}

const contextosCarregados = ref<ContextoCarregado[]>([])
const loadingContextos = ref(false)
const contextosError = ref('')

async function fetchContextos() {
  loadingContextos.value = true
  contextosError.value = ''
  try {
    contextosCarregados.value = await call<ContextoCarregado[]>('admin.contextos')
  } catch (error: unknown) {
    const err = error as { message?: string }
    contextosError.value = err?.message || 'Não foi possível ler os contextos.'
  } finally {
    loadingContextos.value = false
  }
}

function runStateLabel(state: string) {
  if (state === 'success') return { text: 'Indexado', cls: 'text-emerald-600 dark:text-emerald-400' }
  if (state === 'pending') return { text: 'Válido, sem indexação', cls: 'text-amber-600 dark:text-amber-400' }
  return { text: 'Com erro', cls: 'text-red-600 dark:text-red-400' }
}

async function handleSync() {
  if (hasRunningEtl.value) return

  confirmSync.value = false
  syncCancelledNotice.value = ''
  etlDispatchLocked.value = true
  etlSyncing.value = true
  const controller = new AbortController()
  activeSyncController = controller
  try {
    const response = await call<{
      chave_configurada?: boolean
      contextos?: Array<{
        pasta?: string
        slug?: string
        nome?: string
        ativo?: boolean
        indexado?: boolean
        rag_itens?: number
        valores?: number
        erros?: string[]
      }>
    }>('admin.bootstrap', {}, { signal: controller.signal })

    const data = response || {}
    const contextos = data.contextos || []
    const triggeredAt = new Date().toISOString()
    const stages: EtlTriggeredRun[] = contextos.map((ctx) => ({
      dagId: ctx.slug || ctx.pasta || '',
      label: ctx.nome || ctx.pasta || '',
      dagRunId:
        !ctx.ativo || ctx.erros?.length
          ? (ctx.erros || []).join(' ')
          : ctx.indexado
            ? `${ctx.rag_itens ?? 0} itens de RAG, ${ctx.valores ?? 0} valores`
            : props.supportsEmbeddings
              ? `válido; sem indexação (configure ${props.activeLlmLabel} na aba Provedor de IA)`
              : `válido; modo fallback textual (${props.activeLlmLabel} não gera embeddings)`,
      state: ctx.erros?.length || !ctx.ativo ? 'failed' : ctx.indexado ? 'success' : 'pending',
      triggeredAt,
    }))
    const validos = contextos.filter((ctx) => ctx.ativo).length
    const indexados = contextos.filter((ctx) => ctx.ativo && ctx.indexado).length
    const falhou = contextos.some((ctx) => !ctx.ativo || ctx.erros?.length)

    etlLogs.value.unshift({
      id: Date.now(),
      timestamp: triggeredAt,
      message: data.chave_configurada
        ? props.supportsEmbeddings
          ? `${validos} de ${contextos.length} contexto(s) válidos; ${indexados} indexado(s).`
          : `${validos} de ${contextos.length} contexto(s) válidos. ${props.activeLlmLabel} opera em modo fallback textual (sem embeddings).`
        : `${validos} de ${contextos.length} contexto(s) válidos. Configure um provedor de IA na aba Provedor de IA para indexar o RAG.`,
      status: falhou ? 'error' : 'success',
      totalRecords: contextos.length,
      changedRecords: validos,
      runs: stages,
    })
  } catch (error: unknown) {
    if (isCanceledError(error)) {
      syncCancelledNotice.value =
        'Operação cancelada pelo usuário. Os dados já salvos no app.db permaneceram íntegros.'
      etlLogs.value.unshift({
        id: Date.now(),
        timestamp: new Date().toISOString(),
        message: 'Operação cancelada pelo usuário.',
        status: 'cancelled',
        totalRecords: 0,
        changedRecords: 0,
        runs: [],
      })
    } else {
      const err = error as {
        data?: { detail?: string; error?: string }
        response?: { data?: { detail?: string; error?: string } }
        message?: string
      }
      etlLogs.value.unshift({
        id: Date.now(),
        timestamp: new Date().toISOString(),
        message:
          err?.data?.detail ||
          err?.data?.error ||
          err?.response?.data?.detail ||
          err?.response?.data?.error ||
          err?.message ||
          'Falha ao preparar dados',
        status: 'error',
        totalRecords: 0,
        changedRecords: 0,
        runs: [],
      })
    }
  } finally {
    if (activeSyncController === controller) activeSyncController = null
    releaseEtlLock()
    confirmCancelOpen.value = false
    await fetchContextos()
    emit('sync-finished')
  }
}

onMounted(() => {
  void fetchContextos()
})

onBeforeUnmount(() => {
  abortSync()
})

defineExpose({
  isSyncing: hasRunningEtl,
  abortSync,
  reload: fetchContextos,
})
</script>

<template>
  <div class="space-y-6">
    <!-- Base de dados local -->
    <section class="rounded-xl border border-border-subtle bg-surface p-5 shadow-premium">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <Database class="h-5 w-5 text-[var(--brand-primary)] dark:text-[#68d388]" />
          <div>
            <h2 class="font-semibold text-text-primary">Base de dados local</h2>
            <p class="text-xs text-text-secondary">
              <template v-if="formattedBaseSync">
                Última sincronização semanal: <strong class="text-text-primary">{{ formattedBaseSync }}</strong>
              </template>
              <template v-else-if="baseStatus?.desenvolvimento">
                Usando base local do repositório (modo desenvolvimento).
              </template>
              <template v-else>
                Sincronizada semanalmente (SigPesq, Lattes, CNPq e SRC).
              </template>
            </p>
          </div>
        </div>
        <button
          type="button"
          :disabled="verificando"
          class="btn-secondary inline-flex items-center gap-1.5 text-xs disabled:opacity-50"
          @click="checkUpdatesNow"
        >
          <RefreshCw :class="['h-3.5 w-3.5', verificando ? 'animate-spin' : '']" />
          {{ verificando ? 'Verificando…' : 'Verificar atualizações agora' }}
        </button>
      </div>
      <p
        v-if="baseCheckFeedback"
        role="status"
        :class="[
          'mt-3 text-xs',
          baseCheckFeedback.type === 'error' ? 'text-[#C50707] dark:text-red-300' : 'text-text-secondary',
        ]"
      >
        {{ baseCheckFeedback.text }}
      </p>
    </section>

    <!-- Carregar e indexar contextos -->
    <div class="premium-card overflow-hidden">
      <div class="flex flex-col gap-6 p-6 md:flex-row md:items-center md:justify-between md:p-8">
        <div class="flex items-center gap-5">
          <div class="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-accent/20 bg-accent/10">
            <Database class="h-7 w-7 text-accent" stroke-width="1.5" />
          </div>
          <div class="space-y-1">
            <h2 class="text-lg font-semibold text-text-primary">Carregar e indexar contextos</h2>
            <p class="max-w-xl text-sm leading-relaxed text-text-secondary">
              Lê os contextos do app e da sua pasta de dados, confere se as tabelas existem no dados.db e,
              com um provedor com suporte a embeddings configurado, gera o RAG (esquema, regras e exemplos) e o índice de valores de cada um.
            </p>
          </div>
        </div>
        <div class="flex shrink-0 flex-wrap items-center gap-3">
          <button
            type="button"
            :disabled="hasRunningEtl"
            title="Recarregar contextos e indexar RAG e valores"
            :class="[
              'btn-primary flex shrink-0 items-center gap-2.5 px-5 py-3 text-sm',
              hasRunningEtl ? 'cursor-not-allowed opacity-50' : '',
            ]"
            @click="confirmSync = true"
          >
            <Loader2 v-if="hasRunningEtl" class="h-5 w-5 animate-spin" />
            <RefreshCw v-else class="h-5 w-5" stroke-width="2.5" />
            {{ hasRunningEtl ? 'Indexando contextos…' : 'Carregar e indexar contextos' }}
          </button>
          <button
            v-if="hasRunningEtl"
            type="button"
            class="btn-secondary flex items-center gap-1.5 border-amber-400/60 bg-amber-50/70 px-4 py-3 text-sm text-amber-800 hover:bg-amber-100/80 dark:border-amber-500/40 dark:bg-amber-950/40 dark:text-amber-200 dark:hover:bg-amber-950/70"
            @click="confirmCancelOpen = true"
          >
            <X class="h-4 w-4" />
            Cancelar
          </button>
        </div>
      </div>
      <p v-if="hasRunningEtl" class="px-6 pb-6 text-sm text-text-muted md:px-8">
        Pode levar alguns minutos: alguns provedores limitam os pedidos por minuto e o Adito espera quando precisa.
        Se parar no meio, o que já foi indexado fica salvo e a próxima carga continua de onde parou.
      </p>
      <p
        v-else-if="syncCancelledNotice"
        role="status"
        class="mx-6 mb-6 rounded-lg border border-amber-400/50 bg-amber-50/80 px-4 py-3 text-sm text-amber-900 dark:border-amber-500/35 dark:bg-amber-950/35 dark:text-amber-200 md:mx-8"
      >
        {{ syncCancelledNotice }}
      </p>
    </div>

    <!-- Contextos carregados -->
    <div class="premium-card overflow-hidden">
      <div class="flex items-center justify-between gap-4 border-b border-border-subtle bg-surface/20 px-6 py-5 md:px-8">
        <div class="flex items-center gap-3">
          <div class="rounded-lg bg-accent/10 p-2">
            <Database class="h-5 w-5 text-accent" stroke-width="2" />
          </div>
          <h2 class="text-lg font-semibold text-text-primary">Contextos carregados</h2>
        </div>
        <button
          type="button"
          class="flex items-center gap-2 rounded-lg border border-border-subtle px-3 py-1.5 text-sm text-text-secondary transition-colors hover:text-text-primary"
          :disabled="loadingContextos"
          @click="fetchContextos"
        >
          <RefreshCw :class="['h-4 w-4', loadingContextos ? 'animate-spin' : '']" />
          Atualizar
        </button>
      </div>

      <p v-if="contextosError" class="px-6 py-6 text-sm text-red-600 dark:text-red-400 md:px-8">
        {{ contextosError }}
      </p>
      <p
        v-else-if="!loadingContextos && contextosCarregados.length === 0"
        class="px-6 py-6 text-sm text-text-muted md:px-8"
      >
        Nenhum contexto no app ainda. Use "Carregar e indexar contextos".
      </p>
      <ul v-else class="divide-y divide-border-subtle">
        <li v-for="ctx in contextosCarregados" :key="ctx.id" class="flex flex-col gap-3 px-6 py-5 md:px-8">
          <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
            <p class="text-base font-semibold text-text-primary">{{ ctx.nome }}</p>
            <span class="font-mono text-xs text-text-muted">{{ ctx.slug }}</span>
            <span
              :class="[
                'rounded-full px-2.5 py-0.5 text-xs font-semibold',
                ctx.ativo && ctx.erros.length === 0
                  ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300'
                  : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300',
              ]"
            >
              {{ ctx.ativo && ctx.erros.length === 0 ? 'Ativo' : 'Inativo' }}
            </span>
          </div>
          <p v-if="ctx.descricao" class="max-w-3xl text-sm text-text-secondary">{{ ctx.descricao }}</p>
          <div class="flex flex-wrap gap-x-6 gap-y-1 text-sm text-text-secondary">
            <span>
              <b class="font-semibold text-text-primary">{{ ctx.tabelas.length }}</b>
              tabela{{ ctx.tabelas.length === 1 ? '' : 's' }}
            </span>
            <span>
              <b class="font-semibold text-text-primary">{{ ctx.rag_itens.toLocaleString('pt-BR') }}</b> itens de RAG
            </span>
            <span>
              <b class="font-semibold text-text-primary">{{ ctx.valores.toLocaleString('pt-BR') }}</b> valores indexados
            </span>
            <span v-if="ctx.atualizado_em">
              Atualizado em {{ new Date(ctx.atualizado_em).toLocaleString('pt-BR') }}
            </span>
          </div>
          <p v-if="ctx.ativo && ctx.erros.length === 0 && ctx.rag_itens === 0" class="text-xs text-amber-700 dark:text-amber-400">
            Ainda sem RAG vetorial: o chat funciona em modo fallback textual. Para indexação vetorial, configure um provedor com embeddings na aba Provedor de IA e use "Carregar e indexar contextos".
          </p>
          <ul
            v-if="ctx.erros.length"
            class="space-y-1 rounded-lg border border-red-100 bg-red-50/60 px-4 py-3 text-sm text-red-700 dark:border-red-900/40 dark:bg-red-950/30 dark:text-red-300"
          >
            <li v-for="erro in ctx.erros" :key="erro">{{ erro }}</li>
          </ul>
          <details class="text-xs text-text-muted">
            <summary class="cursor-pointer select-none">Tabelas do contexto</summary>
            <p class="mt-2 font-mono leading-relaxed">{{ ctx.tabelas.join(' · ') }}</p>
          </details>
        </li>
      </ul>
    </div>

    <!-- Histórico de carregamento -->
    <div class="premium-card overflow-hidden">
      <div class="flex flex-col gap-4 border-b border-border-subtle bg-surface/20 px-6 py-5 backdrop-blur-sm md:flex-row md:items-center md:justify-between md:px-8">
        <div class="flex items-center gap-3">
          <div class="rounded-lg bg-accent/10 p-2">
            <Clock class="h-5 w-5 text-accent" stroke-width="2" />
          </div>
          <h2 class="text-lg font-semibold text-text-primary">Histórico de carregamento</h2>
        </div>

        <div class="relative w-full max-w-md">
          <Search class="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted" stroke-width="2" />
          <input
            v-model="etlSearchQuery"
            type="text"
            placeholder="Filtrar por mensagem ou data..."
            class="w-full rounded-lg border border-border-subtle bg-surface/30 py-2.5 pl-10 pr-4 text-sm text-text-primary placeholder-text-muted outline-none transition-all focus:border-accent/50 focus:ring-4 focus:ring-accent/5"
          />
        </div>
      </div>

      <div v-if="paginatedEtlLogs.length > 0" class="divide-y divide-gray-100 dark:divide-white/5">
        <div v-for="log in paginatedEtlLogs" :key="log.id">
          <button
            type="button"
            class="flex w-full items-center justify-between px-6 py-4 text-left transition-colors hover:bg-gray-50 dark:hover:bg-white/[0.02]"
            @click="expandedLog = expandedLog === log.id ? null : log.id"
          >
            <div class="flex items-center gap-3">
              <CheckCircle2 v-if="log.status === 'success'" class="h-4 w-4 shrink-0 text-emerald-500" />
              <Loader2 v-else-if="log.status === 'running'" class="h-4 w-4 shrink-0 animate-spin text-amber-500" />
              <AlertTriangle v-else-if="log.status === 'cancelled'" class="h-4 w-4 shrink-0 text-amber-500" />
              <XCircle v-else class="h-4 w-4 shrink-0 text-red-400" />
              <div>
                <p class="text-sm text-slate-700 dark:text-slate-200">{{ log.message }}</p>
                <p class="mt-0.5 text-xs text-slate-400 dark:text-slate-500">
                  {{ new Date(log.timestamp).toLocaleString('pt-BR') }}
                </p>
              </div>
            </div>
            <div class="flex shrink-0 items-center gap-3">
              <span v-if="log.runs.length > 0" class="text-xs text-slate-400 dark:text-slate-500">
                {{ log.changedRecords }} de {{ log.runs.length }} contexto{{ log.runs.length > 1 ? 's' : '' }} válido{{ log.changedRecords === 1 ? '' : 's' }}
              </span>
              <span v-else-if="log.status === 'running'" class="text-xs font-semibold text-amber-600 dark:text-amber-400">
                Em execução
              </span>
              <span v-else-if="log.status === 'cancelled'" class="text-xs font-semibold text-amber-600 dark:text-amber-400">
                Cancelado
              </span>
              <span v-else-if="log.status === 'error'" class="text-xs font-semibold text-red-500">
                Falha na preparação
              </span>
              <ChevronUp v-if="expandedLog === log.id" class="h-4 w-4 text-slate-400" />
              <ChevronDown v-else class="h-4 w-4 text-slate-400" />
            </div>
          </button>

          <Transition
            enter-active-class="transition-all duration-200 ease-out"
            enter-from-class="opacity-0"
            enter-to-class="opacity-100"
          >
            <div
              v-if="expandedLog === log.id"
              class="border-t border-gray-100 bg-gray-50/50 px-6 pb-6 pt-4 dark:border-white/5 dark:bg-slate-900/30"
            >
              <div
                v-if="log.status === 'error'"
                class="rounded border border-red-100 bg-white px-4 py-3 text-sm text-red-600 dark:border-red-900/40 dark:bg-slate-900 dark:text-red-400"
              >
                {{ log.message }}
                <ul v-if="log.runs.length" class="mt-2 space-y-1">
                  <li v-for="(run, i) in log.runs.filter((item) => item.state === 'failed')" :key="run.dagId + i">
                    {{ run.label }} — {{ run.dagRunId }}
                  </li>
                </ul>
              </div>

              <div
                v-else-if="log.status === 'cancelled'"
                class="rounded border border-amber-200 bg-amber-50/70 px-4 py-3 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-200"
              >
                {{ log.message }} Os dados já gravados no app.db permaneceram íntegros.
              </div>

              <template v-else>
                <div v-if="log.runs.length > 0" class="mb-4 space-y-3">
                  <div class="rounded-lg border border-border-subtle bg-white/80 p-4 dark:bg-slate-900/60">
                    <p class="text-sm font-semibold text-slate-900 dark:text-white">
                      {{ log.status === 'running' ? 'Carga em andamento' : 'Carga concluída' }}
                    </p>
                    <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {{
                        log.status === 'running'
                          ? 'O núcleo está validando e indexando os contextos.'
                          : 'Resultado de cada contexto nesta carga.'
                      }}
                    </p>
                  </div>

                  <div
                    v-for="(run, i) in log.runs"
                    :key="run.dagId + i"
                    class="rounded-lg border border-border-subtle bg-white px-4 py-3 dark:bg-slate-900"
                  >
                    <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                      <div>
                        <p class="text-sm font-semibold text-slate-900 dark:text-white">{{ run.label }}</p>
                        <p class="mt-1 font-mono text-xs text-slate-500 dark:text-slate-400">{{ run.dagId }}</p>
                      </div>
                      <span :class="['text-xs font-semibold', runStateLabel(run.state).cls]">
                        {{ runStateLabel(run.state).text }}
                      </span>
                    </div>
                    <div class="mt-3 grid gap-2 text-xs text-slate-500 dark:text-slate-400 md:grid-cols-2">
                      <p>
                        <span class="font-semibold text-slate-700 dark:text-slate-200">Detalhe:</span>
                        <span class="font-mono"> {{ run.dagRunId }}</span>
                      </p>
                      <p>
                        <span class="font-semibold text-slate-700 dark:text-slate-200">Executado em:</span>
                        <span class="font-mono"> {{ run.triggeredAt || '-' }}</span>
                      </p>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </Transition>
        </div>
      </div>

      <div v-else class="flex flex-col items-center justify-center py-12 text-center text-slate-500">
        <Calendar class="mb-3 h-10 w-10 text-slate-300 dark:text-slate-600" />
        <p>Nenhuma carga de contextos encontrada para o filtro aplicado.</p>
      </div>

      <div
        v-if="totalEtlPages > 1"
        class="flex items-center justify-between border-t border-gray-100 px-6 py-4 dark:border-white/5"
      >
        <span class="text-sm text-slate-500">
          Página {{ etlCurrentPage }} de {{ totalEtlPages }} ({{ filteredEtlLogs.length }} registros)
        </span>
        <div class="flex gap-2">
          <button
            type="button"
            :disabled="etlCurrentPage === 1"
            class="flex items-center gap-1 rounded-lg border border-gray-200 px-3 py-1.5 text-sm text-slate-600 transition-colors hover:bg-gray-50 disabled:opacity-50 dark:border-white/10 dark:text-slate-300 dark:hover:bg-white/5"
            @click="prevPage"
          >
            <ChevronLeft class="h-4 w-4" /> Anterior
          </button>
          <button
            type="button"
            :disabled="etlCurrentPage === totalEtlPages"
            class="flex items-center gap-1 rounded-lg border border-gray-200 px-3 py-1.5 text-sm text-slate-600 transition-colors hover:bg-gray-50 disabled:opacity-50 dark:border-white/10 dark:text-slate-300 dark:hover:bg-white/5"
            @click="nextPage"
          >
            Próxima <ChevronRight class="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>

    <ConfirmModal
      :is-open="confirmSync"
      title="Carregar e indexar contextos"
      :message="syncConfirmMessage"
      confirm-text="Carregar e indexar"
      @confirm="handleSync"
      @close="confirmSync = false"
    />

    <ConfirmModal
      :is-open="confirmCancelOpen"
      title="Cancelar carregamento de contextos"
      message="Tem certeza que deseja interromper o carregamento e a indexação de contextos em andamento? Nenhuma nova chamada de embeddings será iniciada e o app.db permanecerá íntegro."
      confirm-text="Sim, cancelar"
      cancel-text="Continuar executando"
      @confirm="abortSync"
      @close="confirmCancelOpen = false"
    />
  </div>
</template>
