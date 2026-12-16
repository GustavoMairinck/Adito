<script setup lang="ts">
import { computed, type Component } from 'vue'
import {
  AlertTriangle,
  Award,
  BarChart3,
  BookOpen,
  ChevronRight,
  Compass,
  FolderKanban,
  Globe,
  GraduationCap,
  Landmark,
  Layers,
  Tag,
  Users,
} from 'lucide-vue-next'
import { useRoute } from 'vue-router'

export interface PortalBreadcrumb {
  label: string
  to?: string
}

defineProps<{
  breadcrumbs?: PortalBreadcrumb[]
}>()

const route = useRoute()

type PrimarySection = 'visao-geral' | 'pesquisa' | 'extensao'

interface NavTab {
  key: string
  label: string
  to: string
  testId: string
  icon: Component
  exact?: boolean
}

const PESQUISA_PREFIXES = [
  '/inicio/pesquisa',
  '/inicio/grupos',
  '/inicio/pesquisadores',
  '/inicio/estudantes',
  '/inicio/areas',
  '/inicio/projetos',
  '/inicio/bolsas',
  '/inicio/producoes',
]

const currentPath = computed(() => route?.path || '/inicio')

const activePrimary = computed<PrimarySection>(() => {
  const p = currentPath.value
  if (p === '/inicio/extensao' || p.startsWith('/inicio/extensao/')) return 'extensao'
  if (PESQUISA_PREFIXES.some((prefix) => p === prefix || p.startsWith(`${prefix}/`))) return 'pesquisa'
  return 'visao-geral'
})

const primaryTabs: Array<{ key: PrimarySection; label: string; to: string; testId: string }> = [
  { key: 'visao-geral', label: 'Visão Geral', to: '/inicio', testId: 'inicio-subtab-visao-geral' },
  { key: 'pesquisa', label: 'Pesquisa e Produção', to: '/inicio/pesquisa', testId: 'inicio-subtab-pesquisa' },
  { key: 'extensao', label: 'Extensão e Comunidade', to: '/inicio/extensao', testId: 'inicio-subtab-extensao' },
]

const pesquisaSubTabs: NavTab[] = [
  { key: 'resumo', label: 'Resumo', to: '/inicio/pesquisa', testId: 'portal-subtab-pesq-resumo', icon: BarChart3, exact: true },
  { key: 'grupos', label: 'Grupos', to: '/inicio/grupos', testId: 'portal-tab-grupos', icon: Layers },
  { key: 'pesquisadores', label: 'Pesquisadores', to: '/inicio/pesquisadores', testId: 'portal-tab-pesquisadores', icon: Users },
  { key: 'estudantes', label: 'Estudantes', to: '/inicio/estudantes', testId: 'portal-tab-estudantes', icon: GraduationCap },
  { key: 'areas', label: 'Áreas', to: '/inicio/areas', testId: 'portal-tab-areas', icon: Compass },
  { key: 'projetos', label: 'Projetos', to: '/inicio/projetos', testId: 'portal-tab-projetos', icon: FolderKanban },
  { key: 'bolsas', label: 'Orientações', to: '/inicio/bolsas', testId: 'portal-tab-bolsas', icon: Award },
  { key: 'producoes', label: 'Publicações', to: '/inicio/producoes', testId: 'portal-tab-producoes', icon: BookOpen },
]

const extensaoSubTabs: NavTab[] = [
  { key: 'resumo', label: 'Resumo', to: '/inicio/extensao', testId: 'portal-subtab-ext-resumo', icon: BarChart3, exact: true },
  { key: 'acoes', label: 'Ações', to: '/inicio/extensao/acoes', testId: 'portal-tab-extensao', icon: Layers },
  { key: 'extensionistas', label: 'Extensionistas', to: '/inicio/extensao/extensionistas', testId: 'portal-tab-ext-extensionistas', icon: Users },
  { key: 'temas', label: 'Temas', to: '/inicio/extensao/temas', testId: 'portal-tab-ext-temas', icon: Tag },
  { key: 'comunidade', label: 'Comunidade', to: '/inicio/extensao/comunidade', testId: 'portal-tab-ext-comunidade', icon: Globe },
  { key: 'fomento', label: 'Fomento', to: '/inicio/extensao/fomento', testId: 'portal-tab-ext-fomento', icon: Landmark },
  { key: 'pendencias', label: 'Pendências', to: '/inicio/extensao/pendencias', testId: 'portal-tab-ext-pendencias', icon: AlertTriangle },
]

const activeSubTabs = computed<NavTab[]>(() => {
  if (activePrimary.value === 'pesquisa') return pesquisaSubTabs
  if (activePrimary.value === 'extensao') return extensaoSubTabs
  return []
})

function isSubTabActive(tab: NavTab): boolean {
  const p = currentPath.value
  if (tab.exact) return p === tab.to
  return p === tab.to || p.startsWith(`${tab.to}/`)
}
</script>

<template>
  <div class="space-y-3">
    <!-- 1º Nível: 3 grandes frentes (Visão Geral · Pesquisa e Produção · Extensão e Comunidade) -->
    <nav
      aria-label="Seções principais do Início"
      data-testid="inicio-portal-tabs"
      class="flex w-fit max-w-full flex-wrap items-center gap-1 rounded-lg border border-border-standard/70 bg-surface p-1 shadow-xs"
    >
      <RouterLink
        v-for="tab in primaryTabs"
        :key="tab.key"
        :to="tab.to"
        :data-testid="tab.testId"
        :aria-current="activePrimary === tab.key ? 'page' : undefined"
        :class="[
          'rounded-md px-3 py-1.5 text-xs transition-colors duration-150 sm:text-sm',
          activePrimary === tab.key
            ? 'bg-accent font-semibold text-white shadow-xs'
            : 'font-medium text-text-secondary hover:bg-accent-light/70 hover:text-text-primary',
        ]"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>

    <!-- 2º Nível: sub-abas da frente ativa (estilo underline minimalista, sem caixa) -->
    <nav
      v-if="activeSubTabs.length"
      :aria-label="activePrimary === 'pesquisa' ? 'Módulos de Pesquisa e Produção' : 'Módulos de Extensão e Comunidade'"
      data-testid="inicio-portal-subtabs"
      class="flex items-center gap-1 overflow-x-auto overflow-y-hidden border-b border-border-subtle"
    >
      <RouterLink
        v-for="sub in activeSubTabs"
        :key="sub.key"
        :to="sub.to"
        :data-testid="sub.testId"
        :aria-current="isSubTabActive(sub) ? 'page' : undefined"
        :class="[
          'inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2 text-xs font-medium whitespace-nowrap transition-colors duration-150 sm:text-sm',
          isSubTabActive(sub)
            ? 'border-accent font-semibold text-accent'
            : 'border-transparent text-text-secondary hover:border-border-standard hover:text-text-primary',
        ]"
      >
        <component :is="sub.icon" class="h-3.5 w-3.5 shrink-0" stroke-width="2" />
        <span>{{ sub.label }}</span>
      </RouterLink>
    </nav>

    <!-- Breadcrumbs (quando em página de detalhe) -->
    <nav
      v-if="breadcrumbs && breadcrumbs.length"
      aria-label="Navegação estrutural"
      data-testid="inicio-breadcrumbs"
      class="flex flex-wrap items-center gap-1.5 px-1 text-xs text-text-secondary"
    >
      <template v-for="(crumb, idx) in breadcrumbs" :key="idx">
        <ChevronRight v-if="idx > 0" class="h-3.5 w-3.5 shrink-0 opacity-60" />
        <RouterLink
          v-if="crumb.to"
          :to="crumb.to"
          class="font-medium text-text-secondary transition-colors hover:text-accent"
        >
          {{ crumb.label }}
        </RouterLink>
        <span v-else class="font-semibold text-text-primary">
          {{ crumb.label }}
        </span>
      </template>
    </nav>
  </div>
</template>
