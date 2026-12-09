<script setup lang="ts">
import { computed } from 'vue'
import { Filter, MapPin, RotateCcw } from 'lucide-vue-next'
import AppSelect, { type AppSelectOption, type AppSelectValue } from '@/common/components/AppSelect.vue'
import type { InicioFiltersState, InicioFiltrosDisponiveis, InicioTabKey } from '../types'
import { formatDomainLabel } from '../utils/chartOptions'

const props = defineProps<{
  activeTab: InicioTabKey
  filters: InicioFiltersState
  available: InicioFiltrosDisponiveis
  hasCustomFilters: boolean
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:filter': [patch: Partial<InicioFiltersState>]
  reset: []
}>()

const anoOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todos os anos' },
  ...props.available.anos.map((a) => ({ value: String(a), label: String(a) })),
])

const pesquisaAreaOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todas as grandes áreas' },
  ...props.available.pesquisa.grandes_areas.map((a) => ({ value: a, label: a })),
])

const naturezaProjetoOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todas as naturezas' },
  ...props.available.pesquisa.naturezas_projeto.map((n) => ({ value: n, label: formatDomainLabel(n) })),
])

const programaFomentoOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todos os programas' },
  ...props.available.pesquisa.programas_fomento.map((p) => ({ value: p, label: formatDomainLabel(p) })),
])

const extensaoAreaOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todas as grandes áreas' },
  ...props.available.extensao.grandes_areas.map((a) => ({ value: a, label: a })),
])

const extensaoNaturezaOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todas as naturezas' },
  ...props.available.extensao.naturezas.map((n) => ({ value: n, label: n })),
])

const extensaoTipoOptions = computed<AppSelectOption[]>(() => [
  { value: '', label: 'Todos os tipos de ação' },
  ...props.available.extensao.tipos_acao.map((t) => ({ value: t, label: t })),
])

function onAnoChange(val: AppSelectValue) {
  const num = val !== null && val !== '' ? Number(val) : null
  emit('update:filter', { ano: Number.isFinite(num) ? num : null })
}
</script>

<template>
  <section
    aria-label="Filtros do painel Início"
    class="rounded-xl border border-border-subtle bg-surface p-4 shadow-premium"
  >
    <div class="flex flex-wrap items-center gap-3">
      <div class="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.06em] text-text-secondary">
        <Filter class="h-3.5 w-3.5 text-accent" />
        <span>Filtros</span>
      </div>

      <div
        data-testid="inicio-escopo-campus"
        class="inline-flex items-center gap-1.5 rounded-lg border border-accent/25 bg-accent-light px-3 py-1.5 text-xs font-semibold text-accent"
      >
        <MapPin class="h-3.5 w-3.5 shrink-0" />
        <span>Campus Serra</span>
      </div>

      <div class="min-w-[150px] flex-1 sm:flex-none">
        <AppSelect
          id="inicio-filtro-ano"
          aria-label="Filtrar por ano"
          size="compact"
          :model-value="filters.ano !== null ? String(filters.ano) : ''"
          :options="anoOptions"
          :disabled="disabled"
          @update:model-value="onAnoChange"
        />
      </div>

      <template v-if="activeTab === 'pesquisa'">
        <div class="min-w-[200px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-pesq-area"
            aria-label="Filtrar pesquisa por grande área"
            size="compact"
            :model-value="filters.pesquisaGrandeArea"
            :options="pesquisaAreaOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { pesquisaGrandeArea: v ? String(v) : '' })"
          />
        </div>
        <div class="min-w-[180px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-pesq-natureza"
            aria-label="Filtrar projetos por natureza"
            size="compact"
            :model-value="filters.naturezaProjeto"
            :options="naturezaProjetoOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { naturezaProjeto: v ? String(v) : '' })"
          />
        </div>
        <div class="min-w-[170px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-pesq-programa"
            aria-label="Filtrar bolsas por programa de fomento"
            size="compact"
            :model-value="filters.programaFomento"
            :options="programaFomentoOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { programaFomento: v ? String(v) : '' })"
          />
        </div>
      </template>

      <template v-else-if="activeTab === 'extensao'">
        <div class="min-w-[180px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-ext-natureza"
            aria-label="Filtrar ações por natureza"
            size="compact"
            :model-value="filters.naturezaExtensao"
            :options="extensaoNaturezaOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { naturezaExtensao: v ? String(v) : '' })"
          />
        </div>
        <div class="min-w-[180px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-ext-tipo"
            aria-label="Filtrar ações por tipo"
            size="compact"
            :model-value="filters.tipoAcao"
            :options="extensaoTipoOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { tipoAcao: v ? String(v) : '' })"
          />
        </div>
        <div class="min-w-[200px] flex-1 sm:flex-none">
          <AppSelect
            id="inicio-filtro-ext-area"
            aria-label="Filtrar extensão por grande área"
            size="compact"
            :model-value="filters.extensaoGrandeArea"
            :options="extensaoAreaOptions"
            :disabled="disabled"
            @update:model-value="(v) => emit('update:filter', { extensaoGrandeArea: v ? String(v) : '' })"
          />
        </div>
      </template>

      <button
        v-if="hasCustomFilters"
        type="button"
        data-testid="inicio-limpar-filtros"
        class="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-border-subtle px-3 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:bg-surface-elevated hover:text-text-primary"
        @click="emit('reset')"
      >
        <RotateCcw class="h-3.5 w-3.5" />
        Limpar filtros
      </button>
    </div>
  </section>
</template>
