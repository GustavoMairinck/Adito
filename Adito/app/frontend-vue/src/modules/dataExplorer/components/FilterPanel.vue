<script setup lang="ts">
import { computed } from 'vue'
import { Search, X } from 'lucide-vue-next'
import AppSelect from '@/common/components/AppSelect.vue'
import type { DataColumn } from '../types'

const props = defineProps<{ columns: DataColumn[]; search: string; column: string; value: string }>()
defineEmits<{
  'update:search': [value: string]
  'update:column': [value: string]
  'update:value': [value: string]
  clear: []
}>()

const columnOptions = computed(() => [
  { value: '', label: 'Selecione uma coluna' },
  ...props.columns.map((item) => ({ value: item.name, label: item.name })),
])

const inputClass = 'w-full rounded-lg border border-border-standard bg-surface px-3 py-2 text-sm text-primary outline-none focus:border-accent focus:ring-1 focus:ring-accent disabled:opacity-50'
</script>

<template>
  <div class="flex flex-wrap items-end gap-3 border-b border-border-subtle p-4">
    <div class="min-w-48 flex-1">
      <label for="explorer-search" class="mb-1.5 block text-xs font-medium text-text-secondary">
        Buscar nos registros
      </label>
      <div class="relative">
        <Search
          :size="16"
          class="pointer-events-none absolute left-3 top-2.5 text-text-muted"
          aria-hidden="true"
        />
        <input
          id="explorer-search"
          :value="search"
          type="search"
          maxlength="200"
          placeholder="Digite um termo…"
          :class="[inputClass, 'pl-9']"
          @input="$emit('update:search', ($event.target as HTMLInputElement).value)"
        />
      </div>
    </div>
    <div class="min-w-40 flex-1">
      <label id="explorer-filter-column-label" for="explorer-filter-column" class="mb-1.5 block text-xs font-medium text-text-secondary">
        Filtrar por coluna
      </label>
      <AppSelect
        id="explorer-filter-column"
        labelled-by="explorer-filter-column-label"
        :model-value="column"
        :options="columnOptions"
        @update:model-value="$emit('update:column', String($event ?? ''))"
      />
    </div>
    <div class="min-w-40 flex-1">
      <label for="explorer-filter-value" class="mb-1.5 block text-xs font-medium text-text-secondary">
        Valor exato
      </label>
      <input
        id="explorer-filter-value"
        :value="value"
        :disabled="!column"
        maxlength="200"
        placeholder="Informe o valor"
        :class="inputClass"
        @input="$emit('update:value', ($event.target as HTMLInputElement).value)"
      />
    </div>
    <button
      v-if="search || column || value"
      class="btn-secondary flex items-center gap-1.5"
      @click="$emit('clear')"
    >
      <X :size="14" aria-hidden="true" />
      Limpar
    </button>
  </div>
</template>
