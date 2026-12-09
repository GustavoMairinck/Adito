<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertCircle,
  FlaskConical,
  Handshake,
  Home,
  Info,
  LayoutGrid,
  RefreshCw,
} from 'lucide-vue-next'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import { useAuth } from '@/modules/auth/composables/useAuth'
import InicioExtensaoTab from '../components/InicioExtensaoTab.vue'
import InicioFiltersBar from '../components/InicioFiltersBar.vue'
import InicioPesquisaTab from '../components/InicioPesquisaTab.vue'
import InicioVisaoGeralTab from '../components/InicioVisaoGeralTab.vue'
import { parseInicioTab, useInicioData } from '../composables/useInicioData'
import type { InicioFiltersState, InicioTabKey } from '../types'

const route = useRoute()
const router = useRouter()
const { user } = useAuth()
const { dadosReloadSeq } = useAtualizacoes()
const manualReloadSeq = ref(0)
const effectiveReloadSeq = computed(() => dadosReloadSeq.value + manualReloadSeq.value)

const llmConfigured = computed(() => Boolean(user.value?.llm_configured))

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
} = useInicioData(parseInicioTab(route?.query?.aba))

const tabs: Array<{ key: InicioTabKey; label: string; subtitle: string; icon: typeof LayoutGrid }> = [
  { key: 'visao-geral', label: 'Visão Geral', subtitle: 'Panorama das 4 bases', icon: LayoutGrid },
  { key: 'pesquisa', label: 'Pesquisa e Produção', subtitle: 'Projetos · Bolsas · Produção · Grupos', icon: FlaskConical },
  { key: 'extensao', label: 'Extensão e Comunidade', subtitle: 'Ações · Público · Equipe · Fomento', icon: Handshake },
]

onMounted(() => {
  void init()
})

watch(
  () => route.query?.aba,
  (aba) => {
    const parsed = parseInicioTab(aba)
    if (parsed !== activeTab.value) {
      activeTab.value = parsed
      void fetchActiveTab()
    }
  },
)

function selectTab(tab: InicioTabKey) {
  if (activeTab.value === tab) return
  activeTab.value = tab
  const nextQuery = { ...(route.query || {}) }
  if (tab === 'visao-geral') {
    delete nextQuery.aba
  } else {
    nextQuery.aba = tab
  }
  void router.replace({ path: '/inicio', query: nextQuery })
  void fetchActiveTab()
}

function handleFilterPatch(patch: Partial<InicioFiltersState>) {
  Object.assign(filters, patch)
  void fetchActiveTab()
}

function handleResetFilters() {
  resetFilters()
  void fetchActiveTab()
}

function handleRefresh() {
  manualReloadSeq.value += 1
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
  <div class="min-h-screen bg-primary p-4 text-text-primary md:p-8">
    <div class="mx-auto max-w-6xl space-y-6">
      <!-- Cabeçalho -->
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="space-y-1.5">
          <h1 class="flex items-center gap-3 text-3xl font-bold tracking-[-0.03em] text-text-primary">
            <Home class="h-8 w-8 text-accent" stroke-width="1.75" />
            Início
          </h1>
          <p class="max-w-3xl text-sm text-text-secondary">
            Painel institucional de <strong>Pesquisa e Produção</strong> e <strong>Extensão e Comunidade</strong> do <strong>IFES Campus Serra</strong> alimentado localmente pela base do Adito — consulte indicadores, busque registros e exporte tabelas sem precisar de chave de API.
          </p>
        </div>

        <button
          type="button"
          data-testid="inicio-atualizar-btn"
          :disabled="loadingTab"
          class="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-3 py-2 text-xs font-medium text-text-secondary shadow-xs transition-colors hover:bg-surface-elevated hover:text-text-primary disabled:opacity-50"
          @click="handleRefresh"
        >
          <RefreshCw :class="['h-3.5 w-3.5', { 'animate-spin': loadingTab }]" />
          Atualizar
        </button>
      </header>

      <!-- Navegação de sub-abas -->
      <div
        role="tablist"
        aria-label="Seções do painel Início"
        class="flex w-fit max-w-full flex-wrap items-center gap-1 rounded-lg border border-border-subtle bg-surface-elevated/60 p-1"
      >
        <button
          v-for="tab in tabs"
          :key="tab.key"
          type="button"
          role="tab"
          :aria-selected="activeTab === tab.key"
          :data-testid="`inicio-subtab-${tab.key}`"
          :class="[
            'flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-all duration-150',
            activeTab === tab.key
              ? 'border border-border-subtle bg-surface text-text-primary shadow-xs'
              : 'border border-transparent text-text-secondary hover:bg-surface/50 hover:text-text-primary',
          ]"
          @click="selectTab(tab.key)"
        >
          <component :is="tab.icon" class="h-4 w-4" stroke-width="2" />
          <span>{{ tab.label }}</span>
        </button>
      </div>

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

      <!-- Conteúdo das sub-abas -->
      <InicioVisaoGeralTab
        v-if="activeTab === 'visao-geral'"
        :data="visaoGeral"
        :loading="loadingTab"
        :campus-label="campusLabel"
        :ano="filters.ano"
        :llm-configured="llmConfigured"
        @select-tab="selectTab"
      />

      <InicioPesquisaTab
        v-else-if="activeTab === 'pesquisa'"
        :data="pesquisa"
        :loading="loadingTab"
        :filters="filters"
        :campus-label="campusLabel"
        :llm-configured="llmConfigured"
        :reload-seq="effectiveReloadSeq"
      />

      <InicioExtensaoTab
        v-else
        :data="extensao"
        :loading="loadingTab"
        :filters="filters"
        :campus-label="campusLabel"
        :llm-configured="llmConfigured"
        :reload-seq="effectiveReloadSeq"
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
