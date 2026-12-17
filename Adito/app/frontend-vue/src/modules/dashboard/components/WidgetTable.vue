<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowDown, ArrowUp, ArrowUpDown } from 'lucide-vue-next'
import { columnLabel } from '@/common/utils/friendlyNames'
import { formatValue, valueKind } from '@/common/utils/valueFormat'

interface Props {
  data: Array<Record<string, unknown>>
}

const props = defineProps<Props>()

const sortKey = ref<string | null>(null)
const sortDir = ref<'asc' | 'desc' | null>(null)

const keys = computed(() => (props.data && props.data.length > 0 ? Object.keys(props.data[0]) : []))

const isEmptyVal = (value: unknown) => value === null || value === undefined || String(value).trim() === ''

const toggleSort = (key: string) => {
  if (sortKey.value !== key) {
    sortKey.value = key
    sortDir.value = 'asc'
    return
  }
  if (sortDir.value === 'asc') {
    sortDir.value = 'desc'
    return
  }
  sortKey.value = null
  sortDir.value = null
}

const resetSort = () => {
  sortKey.value = null
  sortDir.value = null
}

const sortedData = computed(() => {
  if (!props.data || props.data.length === 0) return []
  if (!sortKey.value || !sortDir.value) return props.data

  const key = sortKey.value
  const dir = sortDir.value === 'asc' ? 1 : -1

  return [...props.data].sort((a, b) => {
    const av = a[key]
    const bv = b[key]
    const aEmpty = isEmptyVal(av)
    const bEmpty = isEmptyVal(bv)
    if (aEmpty && bEmpty) return 0
    if (aEmpty) return 1
    if (bEmpty) return -1

    const numA = typeof av === 'number' ? av : Number(String(av).replace(',', '.'))
    const numB = typeof bv === 'number' ? bv : Number(String(bv).replace(',', '.'))
    if (Number.isFinite(numA) && Number.isFinite(numB) && String(av).trim() !== '' && String(bv).trim() !== '') {
      return (numA - numB) * dir
    }

    return String(av).localeCompare(String(bv), 'pt-BR', { numeric: true, sensitivity: 'base' }) * dir
  })
})

const ariaSortFor = (key: string): 'ascending' | 'descending' | 'none' => {
  if (sortKey.value !== key || !sortDir.value) return 'none'
  return sortDir.value === 'asc' ? 'ascending' : 'descending'
}

// Só dinheiro e percentual ganham formato; nulos viram "—"; demais valores aparecem como vieram.
const cell = (key: string, value: unknown) => {
  if (isEmptyVal(value)) return '—'
  const kind = valueKind(key)
  return kind === 'number' ? value : formatValue(value, kind, true)
}
</script>

<template>
  <div v-if="!data || data.length === 0" class="flex h-full flex-col items-center justify-center py-8 text-text-muted">
    <p class="text-sm italic">Sem dados disponíveis</p>
  </div>

  <div v-else class="flex h-full min-h-0 w-full flex-col">
    <!-- Sem pt acima do thead e com fundo 100% opaco: impede texto rolando de passar por cima/trás do cabeçalho -->
    <div class="custom-scrollbar min-h-0 flex-1 overflow-auto px-3 pb-2 pt-0">
      <table class="w-full border-separate border-spacing-0 text-sm">
        <thead class="sticky top-0 z-20 bg-surface-elevated">
          <tr>
            <th
              v-for="key in keys"
              :key="key"
              :aria-sort="ariaSortFor(key)"
              class="bg-surface-elevated px-3 py-2.5 text-left text-xs font-semibold tracking-wide text-text-primary whitespace-nowrap shadow-[inset_0_-1px_0_var(--border-subtle)]"
            >
              <button
                type="button"
                class="inline-flex cursor-pointer items-center gap-1.5 text-left transition-colors hover:text-[var(--brand-primary)] dark:hover:text-[#68d388]"
                :title="`Ordenar por ${columnLabel(key)}`"
                @click="toggleSort(key)"
              >
                <span>{{ columnLabel(key) }}</span>
                <ArrowUp v-if="sortKey === key && sortDir === 'asc'" class="h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" />
                <ArrowDown v-else-if="sortKey === key && sortDir === 'desc'" class="h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" />
                <ArrowUpDown v-else class="h-3 w-3 shrink-0 opacity-40" />
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(row, i) in sortedData"
            :key="i"
            class="transition-colors hover:bg-surface-elevated/45"
          >
            <td
              v-for="key in keys"
              :key="key"
              class="border-b border-border-subtle/60 px-3 py-2 text-text-secondary font-medium align-top break-words"
            >
              {{ cell(key, row[key]) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="sortKey" class="flex shrink-0 items-center justify-end border-t border-border-subtle/60 px-3 py-1 text-xs text-text-muted">
      <button
        type="button"
        class="cursor-pointer font-medium text-[var(--brand-primary)] hover:underline dark:text-[#68d388]"
        @click="resetSort"
      >
        Redefinir ordenação
      </button>
    </div>
  </div>
</template>
