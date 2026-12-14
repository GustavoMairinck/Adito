<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { getVersion } from '@tauri-apps/api/app'
import { Activity, AlertTriangle, Brain, RotateCcw, Server, Type } from 'lucide-vue-next'
import { call } from '@/common/api/core'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import { initializeFontScale, useFontScale } from '@/common/composables/useFontScale'
import { formatBaseVersion } from '@/modules/chat/utils/historyGroups'

const props = defineProps<{
  configured: boolean
  activeProviderLabel: string
  activeModel: string
  activeIsLocal: boolean
}>()

const {
  status: baseStatus,
  app: appUpdate,
  dadosNovos,
  autoAtualizar,
  setAutoAtualizar,
} = useAtualizacoes()

const {
  fontScale,
  currentOption,
  canDecrease,
  canIncrease,
  setFontScale,
  stepFontScale,
  resetFontScale,
  options: fontScaleOptions,
} = useFontScale()

function handleAutoUpdateToggle(event: Event) {
  const checked = (event.target as HTMLInputElement).checked
  setAutoAtualizar(checked)
}

interface SystemServiceItem {
  name: string
  status: 'online' | 'offline'
  url: string
  latency: string
}

/** Busca semântica local: modelo de embedding na máquina e vetores que vêm no dados.db. */
interface BuscaSemantica {
  modelo: string
  modelo_pronto: boolean
  modelo_erro: string | null
  valores_disponiveis: boolean
  valores: number
  motivo: string | null
}

const services = ref<SystemServiceItem[]>([])
const backendVersion = ref<string>('...')
const tauriAppVersion = ref<string | null>(null)
const buscaSemantica = ref<BuscaSemantica | null>(null)
const loadingSystem = ref(true)
let sysPolling: number | null = null
let pollingInFlight = false

const displayAppVersion = computed(() => {
  const version = tauriAppVersion.value || backendVersion.value
  return /^\d/.test(version) ? `v${version}` : version
})
const semanticSearchLabel = computed(() => {
  const emb = buscaSemantica.value
  if (!emb) return '—'
  if (emb.modelo_erro) return 'Indisponível'
  if (!emb.valores_disponiveis) return 'Desligada (sem vetores no dados.db)'
  return `${emb.modelo} (${emb.valores.toLocaleString('pt-BR')} valores)`
})
const formattedBaseSync = computed(() => formatBaseVersion(baseStatus.value?.versao))

const baseVersionLabel = computed(() => {
  if (formattedBaseSync.value) return formattedBaseSync.value
  if (baseStatus.value?.desenvolvimento) return 'Modo desenvolvimento'
  return 'Não instalada'
})

const updateStatus = computed(() => {
  if (appUpdate.value || dadosNovos.value) {
    const detalhes: string[] = []
    if (appUpdate.value) detalhes.push(`app v${appUpdate.value.version}`)
    if (dadosNovos.value) {
      detalhes.push(`dados ${formatBaseVersion(dadosNovos.value.versao) || dadosNovos.value.versao}`)
    }
    return {
      kind: 'available' as const,
      label: `Nova versão disponível (${detalhes.join(' · ')})`,
    }
  }
  if (baseStatus.value?.desenvolvimento) {
    return { kind: 'dev' as const, label: 'Modo desenvolvimento' }
  }
  return { kind: 'up_to_date' as const, label: 'Atualizado' }
})

async function fetchSystemStatus() {
  if (pollingInFlight) return
  pollingInFlight = true
  try {
    const res = await call<{
      services?: Array<{ name: string; status: 'online' | 'offline'; url: string; latency_ms?: number | null }>
      systemStats?: { version?: string }
      embeddings?: BuscaSemantica
    }>('admin.system_status')
    if (res) {
      services.value = (res.services || []).map((s) => ({
        name: s.name,
        status: s.status,
        url: s.url,
        latency: s.latency_ms != null ? `${s.latency_ms}ms` : '-',
      }))
      if (res.systemStats?.version) {
        backendVersion.value = res.systemStats.version
      }
      if (res.embeddings && typeof res.embeddings.valores_disponiveis === 'boolean') {
        buscaSemantica.value = res.embeddings
      }
    }
  } catch (error) {
    console.error('Erro ao buscar status do sistema:', error)
  } finally {
    pollingInFlight = false
    loadingSystem.value = false
  }
}

async function resolveAppVersion() {
  try {
    const v = await getVersion()
    if (v) tauriAppVersion.value = v
  } catch {
    // Em navegador/Vitest sem runtime Tauri, mantém fallback de admin.system_status.
  }
}

onMounted(() => {
  initializeFontScale()
  void resolveAppVersion()
  void fetchSystemStatus()
  sysPolling = window.setInterval(() => {
    if (typeof document !== 'undefined' && document.hidden) return
    void fetchSystemStatus()
  }, 10000)
})

onBeforeUnmount(() => {
  if (sysPolling !== null) {
    clearInterval(sysPolling)
    sysPolling = null
  }
})

defineExpose({
  reload: fetchSystemStatus,
})
</script>

<template>
  <div class="space-y-6">
    <!-- Aparência e Leitura -->
    <section class="premium-card overflow-hidden">
      <div class="flex items-center gap-3 border-b border-border-subtle bg-surface/20 px-6 py-5 md:px-8">
        <div class="rounded-lg bg-accent/10 p-2">
          <Type class="h-5 w-5 text-accent" stroke-width="2" />
        </div>
        <div>
          <h2 class="text-lg font-semibold text-text-primary">Aparência e Leitura</h2>
          <p class="mt-0.5 text-xs text-text-secondary">
            Ajuste o tamanho do texto em todo o aplicativo. Aplicado na hora e salvo automaticamente.
          </p>
        </div>
      </div>

      <div class="space-y-4 px-6 py-5 md:px-8">
        <div class="flex min-h-[36px] flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <span data-testid="font-scale-current-label" class="text-sm font-semibold text-text-primary">
              {{ currentOption.label }}
            </span>
            <span class="rounded-full border border-border-subtle bg-surface-elevated px-2.5 py-0.5 font-mono text-xs font-medium text-text-secondary tabular-nums">
              {{ currentOption.scaleLabel }}
            </span>
            <span class="text-xs text-text-muted">
              {{ currentOption.hint }}
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <button
              v-if="fontScale !== 'padrao'"
              type="button"
              data-testid="font-scale-reset"
              class="inline-flex items-center gap-1.5 rounded-full border border-border-subtle bg-surface px-3 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:border-border-standard hover:bg-surface-elevated hover:text-text-primary"
              @click="resetFontScale"
            >
              <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
              Restaurar padrão
            </button>

            <div class="inline-flex items-center gap-1 rounded-full border border-border-subtle bg-surface-elevated/60 p-1">
              <button
                type="button"
                data-testid="font-scale-decrease"
                aria-label="Diminuir tamanho da fonte"
                :disabled="!canDecrease"
                class="flex h-7 min-w-[34px] items-center justify-center rounded-full px-2.5 text-xs font-semibold text-text-primary transition-colors hover:bg-surface disabled:opacity-40"
                @click="stepFontScale(-1)"
              >
                A-
              </button>
              <button
                type="button"
                data-testid="font-scale-increase"
                aria-label="Aumentar tamanho da fonte"
                :disabled="!canIncrease"
                class="flex h-7 min-w-[34px] items-center justify-center rounded-full px-2.5 text-xs font-semibold text-text-primary transition-colors hover:bg-surface disabled:opacity-40"
                @click="stepFontScale(1)"
              >
                A+
              </button>
            </div>
          </div>
        </div>

        <div
          role="radiogroup"
          aria-label="Tamanho da fonte"
          class="grid grid-cols-2 gap-1.5 rounded-2xl border border-border-subtle bg-surface-elevated/55 p-1.5 sm:grid-cols-5"
        >
          <button
            v-for="opt in fontScaleOptions"
            :key="opt.value"
            type="button"
            role="radio"
            :aria-checked="fontScale === opt.value"
            :aria-label="`${opt.label} (${opt.scaleLabel})`"
            :data-testid="`font-scale-${opt.value}`"
            :class="[
              'flex min-w-0 flex-col items-center justify-between gap-1.5 rounded-xl px-2.5 py-3 text-center transition-colors',
              fontScale === opt.value
                ? 'border border-[var(--brand-primary)] bg-[var(--accent-light)] text-text-primary shadow-xs dark:border-[#68d388]'
                : 'border border-transparent text-text-secondary hover:bg-surface hover:text-text-primary',
            ]"
            @click="setFontScale(opt.value)"
          >
            <span
              aria-hidden="true"
              class="flex h-8 items-end justify-center font-semibold leading-none tracking-tight"
              :style="{ fontSize: `${opt.previewSizePx}px` }"
            >
              Aa
            </span>
            <span class="text-[12px] font-medium leading-tight">
              {{ opt.label }}
            </span>
          </button>
        </div>

        <div
          data-testid="font-scale-preview"
          class="flex flex-col items-center justify-center rounded-2xl border border-border-subtle bg-surface-elevated/60 px-6 py-5 text-center"
        >
          <p class="text-xs font-semibold uppercase tracking-wider text-text-muted">
            Pré-visualização ao vivo
          </p>
          <p class="mt-1.5 max-w-xl text-sm font-medium text-text-primary">
            Explore projetos de pesquisa, ações de extensão e bolsas do IFES Campus Serra.
          </p>
          <p class="mt-1 max-w-xl text-xs text-text-secondary">
            Somente o tamanho dos textos muda — margens, bordas e proporções da tela permanecem estáveis.
          </p>
        </div>
      </div>
    </section>

    <!-- Status do Ecossistema -->
    <div class="premium-card overflow-hidden">
      <div class="flex items-center gap-3 border-b border-border-subtle bg-surface/20 px-6 py-5 md:px-8">
        <div class="rounded-lg bg-accent/10 p-2">
          <Activity class="h-5 w-5 text-accent" stroke-width="2" />
        </div>
        <h2 class="text-lg font-semibold text-text-primary">Status do Ecossistema</h2>
      </div>
      <div v-if="!loadingSystem && services.length === 0" class="px-6 py-6 text-sm text-text-muted md:px-8">
        Nenhum serviço reportado pelo núcleo local.
      </div>
      <div v-else class="divide-y divide-border-subtle">
        <div
          v-for="svc in services"
          :key="svc.name"
          class="group flex items-center justify-between px-6 py-5 transition-colors hover:bg-surface/10 md:px-8"
        >
          <div class="flex items-center gap-4">
            <span class="flex h-2.5 w-2.5">
              <span
                :class="[
                  'inline-flex h-2.5 w-2.5 rounded-full',
                  svc.status === 'online' ? 'bg-emerald-500' : 'bg-red-500',
                ]"
              />
            </span>
            <div>
              <p class="text-sm font-semibold text-text-primary transition-colors group-hover:text-accent">
                {{ svc.name }}
              </p>
              <p class="mt-0.5 font-mono text-xs text-text-muted">{{ svc.url }}</p>
            </div>
          </div>
          <div class="flex items-center gap-6">
            <span class="font-mono text-xs text-text-muted">{{ svc.latency }}</span>
            <span
              :class="[
                'text-xs font-bold uppercase tracking-wider',
                svc.status === 'online' ? 'text-emerald-500' : 'text-red-500',
              ]"
            >
              {{ svc.status === 'online' ? 'Operacional' : 'Indisponível' }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Versão do Sistema + IA em Operação -->
    <div class="grid gap-6 xl:grid-cols-2">
      <!-- Card Versão do Sistema -->
      <div class="premium-card flex flex-col justify-between p-6">
        <div>
          <div class="mb-5 flex items-center justify-between gap-3">
            <div class="flex h-12 w-12 items-center justify-center rounded-full border border-[var(--brand-primary)]/20 bg-[var(--brand-primary)]/10">
              <Server class="h-6 w-6 text-[var(--brand-primary)] dark:text-[#68d388]" stroke-width="1.75" />
            </div>
            <span
              :class="[
                'rounded-full border px-2.5 py-0.5 text-xs font-semibold',
                updateStatus.kind === 'up_to_date'
                  ? 'border-emerald-300/70 bg-emerald-100 text-emerald-800 dark:border-emerald-500/35 dark:bg-emerald-950/70 dark:text-emerald-300'
                  : updateStatus.kind === 'available'
                    ? 'border-amber-300/80 bg-amber-100 text-amber-800 dark:border-amber-500/40 dark:bg-amber-950/80 dark:text-amber-300'
                    : 'border-border-subtle bg-surface-elevated text-text-secondary',
              ]"
            >
              {{ updateStatus.kind === 'up_to_date' ? 'Atualizado' : updateStatus.kind === 'available' ? 'Atualização disponível' : 'Desenvolvimento' }}
            </span>
          </div>

          <p class="mb-2 text-xs font-bold uppercase tracking-[0.2em] text-text-muted">Versão do Sistema</p>
          <p class="mb-5 text-2xl font-semibold text-text-primary">{{ displayAppVersion }}</p>

          <div class="space-y-2.5 border-t border-border-subtle pt-4">
            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="text-text-secondary">Base de dados (dados.db)</span>
              <span class="font-mono text-text-primary">{{ baseVersionLabel }}</span>
            </div>
            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="text-text-secondary">Situação</span>
              <span class="text-right text-text-primary">{{ updateStatus.label }}</span>
            </div>
          </div>
        </div>

        <!-- Atualização automática (opt-in) -->
        <div class="mt-5 border-t border-border-subtle pt-4">
          <div class="flex items-start justify-between gap-4">
            <div class="space-y-1">
              <label for="auto-update-toggle" class="cursor-pointer text-sm font-medium text-text-primary">
                Atualização automática (app e dados)
              </label>
              <p id="auto-update-desc" class="text-xs text-text-secondary">
                Quando ativada, o Adito verifica novas versões em segundo plano, baixa o executável sem interromper
                perguntas ativas no chat (exibindo contagem de 10 segundos com opção de adiar) e atualiza o banco
                <code class="font-mono">dados.db</code> recarregando as telas abertas automaticamente, já com os vetores de busca
                gerados na publicação. Desligada por padrão (modo assistido na barra lateral).
              </p>
            </div>

            <label class="relative mt-0.5 inline-flex h-6 w-11 shrink-0 cursor-pointer items-center">
              <input
                id="auto-update-toggle"
                type="checkbox"
                role="switch"
                aria-describedby="auto-update-desc"
                :aria-checked="autoAtualizar"
                :checked="autoAtualizar"
                class="peer absolute inset-0 z-10 h-full w-full cursor-pointer opacity-0"
                @change="handleAutoUpdateToggle"
              />
              <span
                aria-hidden="true"
                class="pointer-events-none h-6 w-11 rounded-full border border-border-subtle bg-surface-elevated transition-colors peer-checked:border-[var(--brand-primary)] peer-checked:bg-[var(--brand-primary)] peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--brand-primary)]/40 dark:peer-checked:border-[#68d388] dark:peer-checked:bg-[#2f9e59]"
              />
              <span
                aria-hidden="true"
                class="pointer-events-none absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform peer-checked:translate-x-5"
              />
            </label>
          </div>
        </div>
      </div>

      <!-- Card IA em Operação -->
      <div class="premium-card p-6">
        <div class="mb-5 flex items-center justify-between gap-3">
          <div class="flex h-12 w-12 items-center justify-center rounded-full border border-[var(--brand-primary)]/20 bg-[var(--brand-primary)]/10">
            <Brain class="h-6 w-6 text-[var(--brand-primary)] dark:text-[#68d388]" stroke-width="1.75" />
          </div>
          <span
            :class="[
              'rounded-full border px-2.5 py-0.5 text-xs font-semibold',
              props.configured
                ? 'border-emerald-300/70 bg-emerald-100 text-emerald-800 dark:border-emerald-500/35 dark:bg-emerald-950/70 dark:text-emerald-300'
                : 'border-amber-300/80 bg-amber-100 text-amber-800 dark:border-amber-500/40 dark:bg-amber-950/80 dark:text-amber-300',
            ]"
          >
            {{ props.configured ? 'Configurada' : 'Não configurada' }}
          </span>
        </div>

        <p class="mb-2 text-xs font-bold uppercase tracking-[0.2em] text-text-muted">IA em Operação</p>
        <p class="mb-5 text-2xl font-semibold text-text-primary">
          {{ props.configured ? props.activeProviderLabel : 'Não configurada' }}
        </p>

        <div class="space-y-2.5 border-t border-border-subtle pt-4">
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="text-text-secondary">Provedor ativo</span>
            <span class="text-text-primary">{{ props.configured ? props.activeProviderLabel : 'Nenhum' }}</span>
          </div>
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="text-text-secondary">Modelo ativo</span>
            <span class="font-mono text-text-primary">{{ props.configured && props.activeModel ? props.activeModel : '—' }}</span>
          </div>
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="text-text-secondary">Modo de execução</span>
            <span class="text-text-primary">
              {{ props.configured ? (props.activeIsLocal ? 'Local' : 'Nuvem (BYOK)') : '—' }}
            </span>
          </div>
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="text-text-secondary">Busca semântica local</span>
            <span class="text-right font-mono text-text-primary">{{ semanticSearchLabel }}</span>
          </div>
        </div>

        <div
          v-if="buscaSemantica && !buscaSemantica.valores_disponiveis"
          role="status"
          class="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-300/70 bg-amber-50/80 px-3.5 py-2.5 text-xs text-amber-900 dark:border-amber-500/35 dark:bg-amber-950/35 dark:text-amber-200"
        >
          <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p class="font-semibold">Busca semântica de valores desligada</p>
            <p class="mt-0.5 opacity-90">
              {{ buscaSemantica.motivo }} O chat segue funcionando com sinônimos e valores idênticos do banco.
              Atualize o dados.db para receber os vetores do modelo {{ buscaSemantica.modelo }}.
            </p>
          </div>
        </div>
        <div
          v-if="buscaSemantica && buscaSemantica.modelo_erro"
          role="status"
          class="mt-3 flex items-start gap-2.5 rounded-lg border border-amber-300/70 bg-amber-50/80 px-3.5 py-2.5 text-xs text-amber-900 dark:border-amber-500/35 dark:bg-amber-950/35 dark:text-amber-200"
        >
          <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" />
          <p>Modelo de embedding local indisponível: {{ buscaSemantica.modelo_erro }}</p>
        </div>
      </div>
    </div>
  </div>
</template>
