<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { AlertCircle, Home, Info, RefreshCw } from 'lucide-vue-next'
import { useAuth } from '@/modules/auth/composables/useAuth'
import InicioExtensaoTab from '../components/InicioExtensaoTab.vue'
import InicioFiltersBar from '../components/InicioFiltersBar.vue'
import InicioPesquisaTab from '../components/InicioPesquisaTab.vue'
import InicioPortalNav from '../components/InicioPortalNav.vue'
import InicioVisaoGeralTab from '../components/InicioVisaoGeralTab.vue'
import { parseInicioTab, useInicioData } from '../composables/useInicioData'
import type { InicioFiltersState, InicioTabKey } from '../types'

const props = withDefaults(
  defineProps<{
    initialTab?: InicioTabKey
  }>(),
  {
    initialTab: undefined,
  },
)

const route = useRoute()
const router = useRouter()
const { user } = useAuth()

const llmConfigured = computed(() => Boolean(user.value?.llm_configured))

function resolveTab(): InicioTabKey {
  if (props.initialTab) return props.initialTab
  return parseInicioTab(route?.query?.aba)
}

const {
  activeTab,
  filtrosDisponiveis,
  filters,
  visaoGeral,
  pesquisa,
  extensao,
  loadingTab,
  errorTab,
  hasCustomFilters,
  init,
  fetchActiveTab,
  resetFilters,
} = useInicioData(resolveTab())

onMounted(() => {
  // Retrocompatibilidade para links ?aba=pesquisa ou ?aba=extensao em /inicio
  if (route?.path === '/inicio' && (route?.query?.aba === 'pesquisa' || route?.query?.aba === 'extensao')) {
    const dest = route.query.aba === 'pesquisa' ? '/inicio/pesquisa' : '/inicio/extensao'
    void router.replace({ path: dest })
  }
  void init()
})

watch(
  () => [props.initialTab, route?.query?.aba],
  () => {
    const next = resolveTab()
    if (next !== activeTab.value) {
      activeTab.value = next
      void fetchActiveTab()
    }
  },
)

function handleFilterPatch(patch: Partial<InicioFiltersState>) {
  Object.assign(filters, patch)
  void fetchActiveTab()
}

function handleResetFilters() {
  resetFilters()
  void fetchActiveTab()
}

function handleRefresh() {
  void init()
}

const campusLabel = 'Campus Serra'

const activeAvisos = computed<string[]>(() => {
  if (activeTab.value === 'visao-geral') return visaoGeral.value?.avisos ?? []
  if (activeTab.value === 'pesquisa') return pesquisa.value?.avisos ?? []
  return extensao.value?.avisos ?? []
})
</script>

<template>
  <div class="min-h-full bg-primary p-4 text-text-primary md:p-8">
    <div class="mx-auto max-w-6xl space-y-6">
      <!-- Cabeçalho fixo -->
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="space-y-1.5">
          <h1 class="flex items-center gap-3 text-3xl font-bold tracking-[-0.03em] text-text-primary">
            <Home class="h-8 w-8 text-accent" stroke-width="1.75" />
            Início
          </h1>
          <p class="max-w-3xl text-sm text-text-secondary">
            Indicadores de <strong>Pesquisa</strong> e <strong>Extensão</strong> do
            <strong data-testid="inicio-escopo-campus">IFES Campus Serra</strong>.
          </p>
        </div>

        <button
          type="button"
          data-testid="inicio-atualizar-btn"
          :disabled="loadingTab"
          title="Recarregar indicadores e dados da base"
          class="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3.5 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] disabled:opacity-50"
          @click="handleRefresh"
        >
          <RefreshCw :class="['h-3.5 w-3.5', { 'animate-spin': loadingTab }]" />
          Atualizar dados
        </button>
      </header>

      <!-- Navegação em 2 níveis -->
      <InicioPortalNav />

      <!-- Barra de filtros -->
      <InicioFiltersBar
        :active-tab="activeTab"
        :filters="filters"
        :available="filtrosDisponiveis"
        :has-custom-filters="hasCustomFilters"
        :disabled="loadingTab"
        @update:filter="handleFilterPatch"
        @reset="handleResetFilters"
      />

      <!-- Erro de carregamento -->
      <div
        v-if="errorTab"
        role="alert"
        data-testid="inicio-erro-banner"
        class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-300/70 bg-red-50/75 px-4 py-3 text-sm text-red-900 dark:border-red-500/40 dark:bg-red-950/35 dark:text-red-200"
      >
        <div class="flex items-center gap-2">
          <AlertCircle class="h-4.5 w-4.5 shrink-0" />
          <span>{{ errorTab }}</span>
        </div>
        <button
          type="button"
          class="rounded-lg border border-current/25 px-3 py-1 text-xs font-semibold hover:bg-black/5 dark:hover:bg-white/10"
          @click="fetchActiveTab"
        >
          Tentar novamente
        </button>
      </div>

      <!-- Conteúdo das 3 frentes -->
      <InicioVisaoGeralTab
        v-if="activeTab === 'visao-geral'"
        :data="visaoGeral"
        :loading="loadingTab"
        :campus-label="campusLabel"
        :ano="filters.ano"
        :llm-configured="llmConfigured"
      />

      <InicioPesquisaTab
        v-else-if="activeTab === 'pesquisa'"
        :data="pesquisa"
        :loading="loadingTab"
        :filters="filters"
        :campus-label="campusLabel"
        :llm-configured="llmConfigured"
      />

      <InicioExtensaoTab
        v-else
        :data="extensao"
        :loading="loadingTab"
        :filters="filters"
        :campus-label="campusLabel"
        :llm-configured="llmConfigured"
      />

      <!-- Notas técnicas discretas sobre limites da base -->
      <footer
        v-if="activeAvisos.length"
        class="flex items-start gap-2.5 rounded-xl border border-border-subtle bg-surface-elevated/45 px-4 py-3 text-xs text-text-secondary"
      >
        <Info class="mt-0.5 h-4 w-4 shrink-0 text-text-secondary" />
        <ul class="space-y-1">
          <li v-for="(aviso, idx) in activeAvisos" :key="idx">{{ aviso }}</li>
        </ul>
      </footer>
    </div>
  </div>
</template>
