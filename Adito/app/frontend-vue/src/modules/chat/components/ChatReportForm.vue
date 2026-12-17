<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ArrowDown, ArrowUp, Check, FileText, GripVertical, Loader2, Sparkles } from 'lucide-vue-next'
import { REPORT_MAX_SECTIONS } from '@/modules/chat/utils/report'

export interface ReportOption {
  id: string
  question: string
  chartType?: string | null
}

const props = defineProps<{
  options: ReportOption[]
  defaultTitle: string
  saving?: boolean
  error?: string
}>()

const emit = defineEmits<{
  (e: 'cancel'): void
  (e: 'generate', payload: { title: string; sections: Array<{ message_id: string; title: string; chart_type?: string | null }> }): void
}>()

const title = ref(props.defaultTitle)
// Ordem inicial: a da conversa. Cada seção começa com a pergunta como título (editável).
const items = ref(props.options.map(option => ({
  id: option.id,
  question: option.question,
  title: option.question,
  chartType: option.chartType ?? null,
  checked: true,
})))

// FR08: o tipo de gráfico é o que está na tela ao gerar. Se ele mudar com o formulário aberto
// (ou surgir uma resposta nova), atualiza sem perder marcação, títulos e ordem já editados.
watch(() => props.options, (options) => {
  const byId = new Map(options.map(option => [option.id, option]))
  const kept = items.value
    .filter(item => byId.has(item.id))
    .map(item => ({ ...item, chartType: byId.get(item.id)!.chartType ?? null }))
  const known = new Set(kept.map(item => item.id))
  const added = options
    .filter(option => !known.has(option.id))
    .map(option => ({ id: option.id, question: option.question, title: option.question, chartType: option.chartType ?? null, checked: true }))
  items.value = [...kept, ...added]
}, { deep: true })

const checkedCount = computed(() => items.value.filter(item => item.checked).length)
const emptySectionTitle = computed(() => items.value.some(item => item.checked && !item.title.trim()))
const blockedReason = computed(() => {
  if (!title.value.trim()) return 'Dê um título ao relatório.'
  if (checkedCount.value === 0) return 'Marque ao menos uma seção.'
  if (checkedCount.value > REPORT_MAX_SECTIONS) return `O relatório aceita no máximo ${REPORT_MAX_SECTIONS} seções.`
  if (emptySectionTitle.value) return 'Toda seção marcada precisa de um título.'
  return ''
})

const move = (index: number, delta: number) => {
  const target = index + delta
  if (target < 0 || target >= items.value.length) return
  const next = [...items.value]
  ;[next[index], next[target]] = [next[target], next[index]]
  items.value = next
}

// Reordenação por arraste livre com Pointer Events: card flutuante elevado + slot tracejado verde (sem fantasma do navegador).
const listRef = ref<HTMLOListElement | null>(null)
const draggingId = ref<string | null>(null)
const floatingStyle = ref<{ top: string; left: string; width: string } | null>(null)
let dragCleanup: (() => void) | null = null

const draggingItem = computed(() =>
  draggingId.value ? items.value.find(item => item.id === draggingId.value) ?? null : null
)

const stopPointerDrag = () => {
  dragCleanup?.()
  dragCleanup = null
  draggingId.value = null
  floatingStyle.value = null
}

const startPointerDrag = (event: PointerEvent, id: string) => {
  if (event.button !== 0) return
  stopPointerDrag()

  const rowEl = (event.currentTarget as HTMLElement | null)?.closest('li')
  if (!rowEl) return
  const rect = rowEl.getBoundingClientRect()
  const offsetY = event.clientY - rect.top

  draggingId.value = id
  floatingStyle.value = {
    top: `${rect.top}px`,
    left: `${rect.left}px`,
    width: `${rect.width}px`,
  }
  document.body.style.userSelect = 'none'
  document.body.style.cursor = 'grabbing'

  const onPointerMove = (moveEvent: PointerEvent) => {
    if (!draggingId.value) return
    floatingStyle.value = {
      top: `${moveEvent.clientY - offsetY}px`,
      left: `${rect.left}px`,
      width: `${rect.width}px`,
    }

    const listEl = listRef.value
    if (!listEl) return
    const rows = Array.from(listEl.querySelectorAll<HTMLLIElement>('li[data-section-id]'))
    for (const candidate of rows) {
      const targetId = candidate.dataset.sectionId
      if (!targetId || targetId === draggingId.value) continue
      const bounds = candidate.getBoundingClientRect()
      if (moveEvent.clientY >= bounds.top && moveEvent.clientY <= bounds.bottom) {
        const fromIndex = items.value.findIndex(item => item.id === draggingId.value)
        const toIndex = items.value.findIndex(item => item.id === targetId)
        if (fromIndex !== -1 && toIndex !== -1 && fromIndex !== toIndex) {
          const next = [...items.value]
          const [moved] = next.splice(fromIndex, 1)
          next.splice(toIndex, 0, moved)
          items.value = next
        }
        break
      }
    }
  }

  const onPointerUp = () => {
    stopPointerDrag()
  }

  dragCleanup = () => {
    window.removeEventListener('pointermove', onPointerMove)
    window.removeEventListener('pointerup', onPointerUp)
    window.removeEventListener('pointercancel', onPointerUp)
    document.body.style.userSelect = ''
    document.body.style.cursor = ''
  }

  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)
  window.addEventListener('pointercancel', onPointerUp)
}

onBeforeUnmount(() => {
  stopPointerDrag()
})

const generate = () => {
  if (blockedReason.value || props.saving) return
  emit('generate', {
    title: title.value.trim(),
    sections: items.value
      .filter(item => item.checked)
      .map(item => ({ message_id: item.id, title: item.title.trim(), chart_type: item.chartType })),
  })
}
</script>

<template>
  <section
    class="w-full max-w-2xl rounded-2xl border border-border-subtle bg-surface p-5 shadow-premium"
    aria-label="Criar relatório"
    data-testid="report-form"
  >
    <h2 class="flex items-center gap-2 text-sm font-semibold text-primary dark:text-white">
      <FileText class="h-4 w-4 text-accent" />
      O que você quer no relatório?
    </h2>

    <label for="report-title" class="mt-4 block text-xs font-medium text-text-secondary">Título do relatório</label>
    <input
      id="report-title"
      v-model="title"
      maxlength="200"
      class="mt-1.5 w-full rounded-lg border border-border-standard bg-surface px-3 py-2 text-sm text-primary outline-none focus:border-accent focus:ring-1 focus:ring-accent"
    >

    <div class="mt-4 flex items-center justify-between text-xs text-text-secondary">
      <span>Marque as opções que viram seções e ajuste a ordem e os títulos.</span>
      <span class="font-semibold" aria-live="polite">{{ checkedCount }} de {{ items.length }}</span>
    </div>

    <ol ref="listRef" class="mt-2 space-y-2">
      <li
        v-for="(item, index) in items"
        :key="item.id"
        :data-section-id="item.id"
        :class="[
          'group relative flex items-center gap-2.5 rounded-xl border p-2.5 transition-all',
          draggingId === item.id
            ? 'border-2 border-dashed border-[var(--brand-primary)] bg-[var(--accent-light)]/50 dark:border-[#68d388] dark:bg-[#2B7A42]/15'
            : 'border-border-subtle bg-surface-elevated/40 hover:border-border-standard dark:border-white/[0.06]'
        ]"
      >
        <div
          v-if="draggingId === item.id"
          class="pointer-events-none absolute inset-0 flex items-center justify-center text-xs font-semibold text-[var(--brand-primary)] dark:text-[#68d388]"
        >
          Soltar nesta posição
        </div>

        <span
          :class="[
            'flex shrink-0 cursor-grab items-center justify-center rounded-md p-1 text-text-muted/60 transition-colors hover:bg-surface hover:text-text-primary active:cursor-grabbing',
            draggingId === item.id ? 'invisible' : ''
          ]"
          title="Arraste para reordenar"
          aria-hidden="true"
          @pointerdown.prevent="startPointerDrag($event, item.id)"
        >
          <GripVertical class="h-4 w-4" />
        </span>

        <label
          :for="`report-section-${item.id}`"
          :class="[
            'relative flex h-5 w-5 shrink-0 cursor-pointer items-center justify-center',
            draggingId === item.id ? 'invisible' : ''
          ]"
          :title="item.checked ? 'Desmarcar seção' : 'Incluir seção'"
        >
          <input
            :id="`report-section-${item.id}`"
            v-model="item.checked"
            type="checkbox"
            class="peer absolute inset-0 z-10 h-full w-full cursor-pointer opacity-0"
            :aria-label="`Incluir a seção: ${item.question}`"
          >
          <span
            :class="[
              'pointer-events-none flex h-5 w-5 items-center justify-center rounded-md border-2 transition-all duration-150 peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--brand-primary)]/35',
              item.checked
                ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white shadow-xs dark:border-[#4ade80] dark:bg-[#2B7A42]'
                : 'border-border-standard bg-surface text-transparent peer-hover:border-[var(--brand-primary)]/60'
            ]"
          >
            <Check class="h-3.5 w-3.5 stroke-[2.75]" aria-hidden="true" />
          </span>
        </label>

        <div :class="['min-w-0 flex-1', draggingId === item.id ? 'invisible' : '']">
          <input
            v-model="item.title"
            maxlength="300"
            :disabled="!item.checked"
            :aria-label="`Título da seção ${index + 1}`"
            :class="[
              'w-full rounded-lg border bg-surface px-2.5 py-1.5 text-sm text-primary outline-none transition-colors focus:border-accent focus:ring-1 focus:ring-accent disabled:opacity-50',
              item.checked && !item.title.trim() ? 'border-error' : 'border-border-subtle'
            ]"
          >
          <p v-if="item.title.trim() !== item.question" class="mt-1 truncate text-xs text-text-muted" :title="item.question">
            Pergunta: {{ item.question }}
          </p>
        </div>

        <div :class="['flex shrink-0 items-center gap-1', draggingId === item.id ? 'invisible' : '']">
          <button
            type="button"
            class="cursor-pointer rounded-md border border-border-subtle bg-surface p-1.5 text-text-secondary transition-colors hover:border-[var(--brand-primary)]/45 hover:bg-[var(--accent-light)] hover:text-[var(--brand-primary)] disabled:cursor-not-allowed disabled:opacity-30 dark:hover:bg-[#2B7A42]/25 dark:hover:text-[#68d388]"
            :disabled="index === 0"
            :aria-label="`Subir a seção ${index + 1}`"
            title="Subir seção"
            @click="move(index, -1)"
          >
            <ArrowUp class="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            class="cursor-pointer rounded-md border border-border-subtle bg-surface p-1.5 text-text-secondary transition-colors hover:border-[var(--brand-primary)]/45 hover:bg-[var(--accent-light)] hover:text-[var(--brand-primary)] disabled:cursor-not-allowed disabled:opacity-30 dark:hover:bg-[#2B7A42]/25 dark:hover:text-[#68d388]"
            :disabled="index === items.length - 1"
            :aria-label="`Descer a seção ${index + 1}`"
            title="Descer seção"
            @click="move(index, 1)"
          >
            <ArrowDown class="h-3.5 w-3.5" />
          </button>
        </div>
      </li>
    </ol>

    <!-- Card elevado acompanhando o cursor durante o arraste -->
    <Teleport to="body">
      <div
        v-if="draggingItem && floatingStyle"
        :style="floatingStyle"
        class="pointer-events-none fixed z-[140] flex scale-[1.015] items-center gap-2.5 rounded-xl border-2 border-[var(--brand-primary)] bg-surface p-2.5 shadow-2xl dark:border-[#68d388]"
        aria-hidden="true"
      >
        <span class="flex shrink-0 items-center justify-center rounded-md p-1 text-[var(--brand-primary)] dark:text-[#68d388]">
          <GripVertical class="h-4 w-4" />
        </span>
        <span
          :class="[
            'flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2',
            draggingItem.checked
              ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white dark:border-[#4ade80] dark:bg-[#2B7A42]'
              : 'border-border-standard bg-surface text-transparent'
          ]"
        >
          <Check class="h-3.5 w-3.5 stroke-[2.75]" />
        </span>
        <div class="min-w-0 flex-1 truncate rounded-lg border border-[var(--brand-primary)]/35 bg-surface px-2.5 py-1.5 text-sm font-medium text-primary">
          {{ draggingItem.title || draggingItem.question }}
        </div>
        <div class="flex shrink-0 items-center gap-1 opacity-60">
          <span class="rounded-md border border-border-subtle bg-surface p-1.5 text-text-secondary">
            <ArrowUp class="h-3.5 w-3.5" />
          </span>
          <span class="rounded-md border border-border-subtle bg-surface p-1.5 text-text-secondary">
            <ArrowDown class="h-3.5 w-3.5" />
          </span>
        </div>
      </div>
    </Teleport>

    <p v-if="blockedReason" class="mt-3 text-xs text-text-muted">{{ blockedReason }}</p>
    <p v-if="error" role="alert" class="mt-3 text-xs text-error">{{ error }}</p>

    <div class="mt-4 flex items-center justify-between gap-3">
      <button
        type="button"
        class="btn-secondary cursor-pointer px-4 py-2 text-sm font-medium"
        @click="emit('cancel')"
      >
        Cancelar
      </button>
      <button
        type="button"
        class="flex cursor-pointer items-center gap-2 rounded-lg bg-[var(--brand-primary)] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] disabled:cursor-not-allowed disabled:opacity-50"
        :disabled="!!blockedReason || saving"
        @click="generate"
      >
        <Loader2 v-if="saving" class="h-4 w-4 animate-spin" />
        <Sparkles v-else class="h-4 w-4" />
        Gerar relatório
      </button>
    </div>
  </section>
</template>
