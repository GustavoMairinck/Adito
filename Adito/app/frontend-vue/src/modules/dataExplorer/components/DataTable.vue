<script setup lang="ts">
import { ref, watch } from 'vue'
import { ArrowDown, ArrowUp, Database } from 'lucide-vue-next'
import type { DataColumn, DataValue } from '../types'
import { formatDateValue } from '@/modules/chat/utils/format'

const props = defineProps<{
  rows: Record<string, DataValue>[]
  columns: DataColumn[]
  /** Sem `sort`, o cabeçalho não ordena (resultado de SQL, que já vem na ordem da consulta). */
  sort?: string
  direction?: 'asc' | 'desc'
}>()

defineEmits<{ sort: [column: string] }>()

// Célula de texto cortada abre com um clique (ou Enter) e fecha com outro; trocar de página recolhe tudo.
const expanded = ref(new Set<string>())
watch(() => props.rows, () => { expanded.value = new Set() })
function toggleCell(key: string) {
  const next = new Set(expanded.value)
  if (!next.delete(key)) next.add(key)
  expanded.value = next
}

const formatValue = (value: DataValue) => {
  if (value === null) return '—'
  if (typeof value === 'boolean') return value ? 'Sim' : 'Não'
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2}.*)?$/.test(value.trim())) {
    return formatDateValue(value.trim())
  }
  return String(value)
}
</script>

<template>
  <div v-if="!rows.length" class="flex flex-col items-center gap-3 px-6 py-20 text-center text-text-muted">
    <Database :size="36" :stroke-width="1.5" aria-hidden="true" />
    <p class="font-medium text-primary">
      Nenhum registro encontrado
    </p>
    <p class="text-sm">
      Altere a busca para consultar outros registros.
    </p>
  </div>
  <!-- Altura que cabe na janela com o cabeçalho e a paginação: a página não rola junto; overscroll-contain impede que a rolagem passe para fora no fim. -->
  <div v-else class="max-h-[max(16rem,calc(100vh-29rem))] overflow-auto overscroll-contain xl:max-h-[max(16rem,calc(100vh-26rem))]">
    <table class="w-full min-w-max border-separate border-spacing-0 text-sm">
      <caption class="sr-only">
        Registros da tabela selecionada.
      </caption>
      <thead>
        <tr>
          <th
            v-for="(column, index) in columns"
            :key="column.name"
            scope="col"
            :aria-sort="sort === column.name ? (direction === 'asc' ? 'ascending' : 'descending') : undefined"
            :class="[
              'sticky top-0 z-10 border-b border-border-subtle bg-surface-elevated p-0 text-left text-xs font-semibold uppercase tracking-wide text-text-secondary',
              index === 0 ? 'left-0 z-20 border-r' : '',
            ]"
          >
            <button
              v-if="sort !== undefined"
              type="button"
              :class="[
                'group flex w-full items-center gap-1.5 whitespace-nowrap px-4 py-3 transition-colors hover:bg-[var(--conv-hover)] hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--brand-primary)]/40',
                sort === column.name ? 'text-[var(--brand-primary)] dark:text-[#68d388]' : '',
              ]"
              :title="`Ordenar por ${column.label ?? column.name}: um clique crescente, dois decrescente, três volta à ordem padrão`"
              @click="$emit('sort', column.name)"
            >
              {{ column.label ?? column.name }}
              <ArrowUp v-if="sort === column.name && direction === 'asc'" :size="13" aria-hidden="true" />
              <ArrowDown v-else-if="sort === column.name" :size="13" aria-hidden="true" />
              <ArrowUp v-else :size="13" class="opacity-0 transition-opacity group-hover:opacity-50" aria-hidden="true" />
            </button>
            <span v-else class="block whitespace-nowrap px-4 py-3">{{ column.label ?? column.name }}</span>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, rowIndex) in rows" :key="rowIndex" class="group">
          <td
            v-for="(column, index) in columns"
            :key="column.name"
            :title="formatValue(row[column.name] ?? null)"
            :tabindex="typeof row[column.name] === 'string' ? 0 : undefined"
            :aria-expanded="typeof row[column.name] === 'string' ? expanded.has(`${rowIndex}:${column.name}`) : undefined"
            :class="[
              'max-w-xs border-b border-border-subtle bg-surface px-4 py-2.5 transition-colors group-hover:bg-surface-elevated',
              expanded.has(`${rowIndex}:${column.name}`) ? 'whitespace-normal break-words' : 'truncate whitespace-nowrap',
              typeof row[column.name] === 'string' ? 'cursor-pointer' : '',
              index === 0 ? 'sticky left-0 z-[1] border-r font-medium text-text-primary' : '',
              typeof row[column.name] === 'number' ? 'text-right font-mono tabular-nums' : index ? 'text-text-secondary' : '',
            ]"
            @click="typeof row[column.name] === 'string' && toggleCell(`${rowIndex}:${column.name}`)"
            @keydown.enter="typeof row[column.name] === 'string' && toggleCell(`${rowIndex}:${column.name}`)"
          >
            {{ formatValue(row[column.name] ?? null) }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
