<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Check, ChevronDown } from 'lucide-vue-next'

/**
 * Dropdown no mesmo desenho do seletor de provedor de Configurações.
 * A lista abre num `Teleport` para não ser cortada por cartões com `overflow-hidden`.
 */
export interface ExplorerOption {
  value: string
  label: string
  description?: string
  disabled?: boolean
}

const props = withDefaults(defineProps<{
  id: string
  labelledBy?: string
  modelValue: string
  options: ExplorerOption[]
  placeholder?: string
  size?: 'md' | 'sm'
}>(), { placeholder: 'Selecione', size: 'md' })

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const triggerRef = ref<HTMLButtonElement | null>(null)
const listRef = ref<HTMLUListElement | null>(null)
const open = ref(false)
const highlighted = ref(0)
const menuStyle = ref<Record<string, string>>({})

const selected = computed(() => props.options.find(option => option.value === props.modelValue))
const optionId = (index: number) => `${props.id}-option-${index}`

function position() {
  const rect = triggerRef.value?.getBoundingClientRect()
  if (!rect) return
  const below = window.innerHeight - rect.bottom
  const up = below < 220 && rect.top > below
  menuStyle.value = {
    position: 'fixed',
    left: `${rect.left}px`,
    minWidth: `${rect.width}px`,
    maxWidth: `${Math.max(rect.width, 420)}px`,
    maxHeight: `${Math.min(320, (up ? rect.top : below) - 16)}px`,
    ...(up ? { bottom: `${window.innerHeight - rect.top + 6}px` } : { top: `${rect.bottom + 6}px` })
  }
}

function scrollToHighlighted() {
  nextTick(() => listRef.value?.querySelector('[data-highlighted="true"]')?.scrollIntoView({ block: 'nearest' }))
}

function openMenu() {
  if (!props.options.length) return
  position()
  open.value = true
  highlighted.value = Math.max(0, props.options.findIndex(option => option.value === props.modelValue))
  scrollToHighlighted()
}

function close(focus = false) {
  open.value = false
  if (focus) nextTick(() => triggerRef.value?.focus())
}

function choose(option?: ExplorerOption) {
  if (!option || option.disabled) return
  emit('update:modelValue', option.value)
  close(true)
}

function move(step: 1 | -1) {
  const total = props.options.length
  for (let i = 1; i <= total; i++) {
    const next = (highlighted.value + step * i + total) % total
    if (!props.options[next].disabled) {
      highlighted.value = next
      break
    }
  }
  scrollToHighlighted()
}

function onKeydown(event: KeyboardEvent) {
  if (!open.value) {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(event.key)) {
      event.preventDefault()
      openMenu()
    }
    return
  }
  if (event.key === 'Escape') {
    event.preventDefault()
    close(true)
  } else if (event.key === 'Tab') {
    close()
  } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    move(event.key === 'ArrowDown' ? 1 : -1)
  } else if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault()
    choose(props.options[highlighted.value])
  }
}

function onOutside(event: Event) {
  const target = event.target as Node
  if (!triggerRef.value?.contains(target) && !listRef.value?.contains(target)) close()
}

function onViewport(event: Event) {
  if (!listRef.value?.contains(event.target as Node)) position()
}

function listen(on: boolean) {
  const method = on ? 'addEventListener' : 'removeEventListener'
  document[method]('mousedown', onOutside)
  window[method]('resize', onViewport)
  window[method]('scroll', onViewport, true)
}

watch(open, listen)
onBeforeUnmount(() => listen(false))
</script>

<template>
  <div class="relative min-w-0" @keydown="onKeydown">
    <button
      :id="id"
      ref="triggerRef"
      type="button"
      role="combobox"
      :aria-labelledby="labelledBy"
      :aria-expanded="open"
      aria-haspopup="listbox"
      :aria-controls="`${id}-listbox`"
      :aria-activedescendant="open ? optionId(highlighted) : undefined"
      :class="[
        'flex w-full items-center justify-between gap-2 rounded-lg border bg-surface text-left text-text-primary shadow-card transition-all duration-150 focus:outline-none',
        size === 'sm' ? 'min-h-[32px] px-2.5 py-1 text-xs' : 'min-h-[42px] px-3 py-2 text-sm',
        open
          ? 'border-[var(--brand-primary)] ring-2 ring-[var(--brand-primary)]/20 dark:border-[#68d388] dark:ring-[#68d388]/20'
          : 'border-border-subtle hover:border-[var(--brand-primary)]/50 focus-visible:border-[var(--brand-primary)] focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]/20 dark:hover:border-[#68d388]/50 dark:focus-visible:border-[#68d388]',
      ]"
      @click="open ? close() : openMenu()"
    >
      <span class="flex min-w-0 items-baseline gap-2">
        <span :class="['truncate', selected ? 'font-medium' : 'text-text-muted']">
          {{ selected?.label ?? placeholder }}
        </span>
        <span v-if="selected?.description && size === 'md'" class="shrink-0 truncate text-[11px] text-text-muted">
          {{ selected.description }}
        </span>
      </span>
      <ChevronDown
        :class="['h-4 w-4 shrink-0 text-text-muted transition-transform duration-150', open ? 'rotate-180 text-[var(--brand-primary)] dark:text-[#68d388]' : '']"
        aria-hidden="true"
      />
    </button>

    <Teleport to="body">
      <Transition
        enter-active-class="transition duration-150 ease-out"
        enter-from-class="opacity-0 -translate-y-1"
        leave-active-class="transition duration-100 ease-in"
        leave-to-class="opacity-0 -translate-y-1"
      >
        <ul
          v-if="open"
          :id="`${id}-listbox`"
          ref="listRef"
          role="listbox"
          :aria-labelledby="labelledBy"
          :style="menuStyle"
          class="z-[200] overflow-y-auto rounded-xl border border-border-standard/80 bg-surface p-1.5 shadow-elevated"
        >
          <li
            v-for="(option, index) in options"
            :id="optionId(index)"
            :key="option.value"
            role="option"
            :aria-selected="option.value === modelValue"
            :aria-disabled="option.disabled || undefined"
            :data-highlighted="index === highlighted"
            :class="[
              'flex items-center justify-between gap-3 rounded-lg px-2.5 transition-colors duration-100',
              size === 'sm' ? 'py-1.5 text-xs' : 'py-2 text-sm',
              option.disabled ? 'cursor-not-allowed opacity-50'
              : option.value === modelValue ? 'cursor-pointer bg-[var(--conv-selected)]'
                : index === highlighted ? 'cursor-pointer bg-[var(--conv-hover)]' : 'cursor-pointer',
            ]"
            @mouseenter="!option.disabled && (highlighted = index)"
            @mousedown.prevent="choose(option)"
          >
            <span class="flex min-w-0 flex-col">
              <span
                :class="['truncate leading-tight text-text-primary', option.value === modelValue ? 'font-semibold' : 'font-medium']"
              >
                {{ option.label }}
              </span>
              <span v-if="option.description" class="truncate text-[11px] leading-tight text-text-muted">
                {{ option.description }}
              </span>
            </span>
            <Check
              v-if="option.value === modelValue"
              class="h-4 w-4 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]"
              stroke-width="2.5"
              aria-hidden="true"
            />
          </li>
        </ul>
      </Transition>
    </Teleport>
  </div>
</template>
