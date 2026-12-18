<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch, type CSSProperties } from 'vue'
import { Check, ChevronDown } from 'lucide-vue-next'

export type AppSelectValue = string | number | null

export interface AppSelectOption<T extends AppSelectValue = AppSelectValue> {
  value: T
  label: string
  disabled?: boolean
  title?: string
}

const props = withDefaults(
  defineProps<{
    id?: string
    labelledBy?: string
    ariaLabel?: string
    title?: string
    modelValue: AppSelectValue
    options: AppSelectOption[]
    placeholder?: string
    disabled?: boolean
    size?: 'default' | 'compact' | 'xs'
    triggerClass?: string
  }>(),
  {
    placeholder: 'Selecione...',
    disabled: false,
    size: 'default',
    triggerClass: '',
  }
)

const emit = defineEmits<{
  'update:modelValue': [value: AppSelectValue]
  change: [value: AppSelectValue]
}>()

const rootRef = ref<HTMLElement | null>(null)
const triggerRef = ref<HTMLButtonElement | null>(null)
const listRef = ref<HTMLUListElement | null>(null)
const open = ref(false)
const highlightedIndex = ref(-1)
const menuStyle = ref<CSSProperties>({})
let listenersAttached = false

const selectedIndex = computed(() =>
  props.options.findIndex((opt) => opt.value === props.modelValue)
)

const selectedOption = computed<AppSelectOption | null>(() =>
  selectedIndex.value >= 0 ? props.options[selectedIndex.value] : null
)

const displayLabel = computed(() => selectedOption.value?.label ?? props.placeholder)
const isPlaceholder = computed(() => !selectedOption.value)

const uid = `app-select-${Math.random().toString(36).slice(2, 9)}`
const listboxId = computed(() => `${props.id || uid}-listbox`)
const optionId = (idx: number) => `${listboxId.value}-opt-${idx}`
const activeDescendantId = computed(() =>
  open.value && highlightedIndex.value >= 0 ? optionId(highlightedIndex.value) : undefined
)

const sizeClasses = computed(() => {
  if (props.size === 'xs') return 'min-h-[28px] px-2 py-1 text-xs rounded-md gap-1.5'
  if (props.size === 'compact') return 'min-h-[34px] px-2.5 py-1.5 text-xs rounded-lg gap-2'
  return 'min-h-[42px] px-3 py-2 text-sm rounded-lg gap-2.5'
})

function findEnabledIndex(start: number, step: 1 | -1): number {
  const total = props.options.length
  if (!total) return -1
  let idx = start
  for (let i = 0; i < total; i++) {
    const wrapped = ((idx % total) + total) % total
    if (!props.options[wrapped]?.disabled) return wrapped
    idx += step
  }
  return -1
}

function updateMenuPosition() {
  if (!triggerRef.value || typeof window === 'undefined') return
  const rect = triggerRef.value.getBoundingClientRect()
  const viewportWidth = window.innerWidth
  const viewportHeight = window.innerHeight
  const margin = 8
  const gap = 6
  const maxMenuHeight = 256
  const estimatedHeight = Math.min(
    maxMenuHeight,
    listRef.value?.offsetHeight || props.options.length * 36 + 16
  )

  const minWidth = Math.max(rect.width, props.size === 'xs' ? 136 : 160)
  const width = Math.min(minWidth, Math.max(120, viewportWidth - margin * 2))
  let left = rect.left
  if (left + width > viewportWidth - margin) {
    left = Math.max(margin, rect.right - width)
  }
  if (left < margin) left = margin

  const spaceBelow = viewportHeight - rect.bottom - margin
  const spaceAbove = rect.top - margin
  const flipUp = spaceBelow < estimatedHeight && spaceAbove > spaceBelow

  if (flipUp) {
    menuStyle.value = {
      position: 'fixed',
      left: `${Math.round(left)}px`,
      bottom: `${Math.round(viewportHeight - rect.top + gap)}px`,
      width: `${Math.round(width)}px`,
      maxHeight: `${Math.min(maxMenuHeight, Math.max(120, Math.floor(spaceAbove - gap)))}px`,
    }
  } else {
    menuStyle.value = {
      position: 'fixed',
      left: `${Math.round(left)}px`,
      top: `${Math.round(rect.bottom + gap)}px`,
      width: `${Math.round(width)}px`,
      maxHeight: `${Math.min(maxMenuHeight, Math.max(120, Math.floor(spaceBelow - gap)))}px`,
    }
  }
}

function handleOutsideClick(event: MouseEvent) {
  if (!open.value) return
  const target = event.target as Node | null
  if (target && (rootRef.value?.contains(target) || listRef.value?.contains(target))) return
  closeMenu()
}

function handleViewportChange(event?: Event) {
  if (!open.value || !triggerRef.value) return
  if (event?.target && listRef.value?.contains(event.target as Node)) return
  const rect = triggerRef.value.getBoundingClientRect()
  if (rect.bottom < 0 || rect.top > window.innerHeight) {
    closeMenu()
    return
  }
  updateMenuPosition()
}

function attachListeners() {
  if (listenersAttached || typeof document === 'undefined' || typeof window === 'undefined') return
  document.addEventListener('mousedown', handleOutsideClick)
  window.addEventListener('resize', handleViewportChange)
  window.addEventListener('scroll', handleViewportChange, true)
  listenersAttached = true
}

function detachListeners() {
  if (!listenersAttached || typeof document === 'undefined' || typeof window === 'undefined') return
  document.removeEventListener('mousedown', handleOutsideClick)
  window.removeEventListener('resize', handleViewportChange)
  window.removeEventListener('scroll', handleViewportChange, true)
  listenersAttached = false
}

function openMenu() {
  if (props.disabled) return
  open.value = true
  highlightedIndex.value =
    selectedIndex.value >= 0 && !props.options[selectedIndex.value]?.disabled
      ? selectedIndex.value
      : findEnabledIndex(0, 1)
  updateMenuPosition()
  nextTick(() => {
    updateMenuPosition()
    const activeEl = listRef.value?.querySelector<HTMLElement>('[data-highlighted="true"]')
    activeEl?.scrollIntoView?.({ block: 'nearest' })
  })
}

function closeMenu(restoreFocus = false) {
  open.value = false
  if (restoreFocus) {
    nextTick(() => triggerRef.value?.focus())
  }
}

function toggleMenu() {
  if (open.value) closeMenu()
  else openMenu()
}

function selectOption(opt: AppSelectOption) {
  if (opt.disabled) return
  const changed = opt.value !== props.modelValue
  emit('update:modelValue', opt.value)
  if (changed) emit('change', opt.value)
  closeMenu(true)
}

function onKeydown(event: KeyboardEvent) {
  if (props.disabled) return
  const total = props.options.length
  if (!total) return

  if (!open.value) {
    if (
      event.key === 'ArrowDown' ||
      event.key === 'ArrowUp' ||
      event.key === 'Enter' ||
      event.key === ' '
    ) {
      event.preventDefault()
      openMenu()
    }
    return
  }

  if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    closeMenu(true)
    return
  }
  if (event.key === 'Tab') {
    closeMenu(false)
    return
  }
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    highlightedIndex.value = findEnabledIndex(highlightedIndex.value + 1, 1)
    nextTick(() => {
      listRef.value?.querySelector<HTMLElement>('[data-highlighted="true"]')?.scrollIntoView?.({ block: 'nearest' })
    })
    return
  }
  if (event.key === 'ArrowUp') {
    event.preventDefault()
    highlightedIndex.value = findEnabledIndex(
      highlightedIndex.value <= 0 ? total - 1 : highlightedIndex.value - 1,
      -1
    )
    nextTick(() => {
      listRef.value?.querySelector<HTMLElement>('[data-highlighted="true"]')?.scrollIntoView?.({ block: 'nearest' })
    })
    return
  }
  if (event.key === 'Home') {
    event.preventDefault()
    highlightedIndex.value = findEnabledIndex(0, 1)
    return
  }
  if (event.key === 'End') {
    event.preventDefault()
    highlightedIndex.value = findEnabledIndex(total - 1, -1)
    return
  }
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault()
    const target = props.options[highlightedIndex.value]
    if (target && !target.disabled) selectOption(target)
  }
}

watch(open, (isOpen) => {
  if (isOpen) {
    attachListeners()
  } else {
    detachListeners()
  }
})

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled) open.value = false
  }
)

onBeforeUnmount(() => {
  detachListeners()
})
</script>

<template>
  <div ref="rootRef" class="relative inline-block w-full" @keydown="onKeydown">
    <button
      :id="id"
      ref="triggerRef"
      type="button"
      role="combobox"
      :aria-labelledby="labelledBy"
      :aria-label="ariaLabel"
      :title="title"
      :aria-expanded="open"
      aria-haspopup="listbox"
      :aria-controls="listboxId"
      :aria-activedescendant="activeDescendantId"
      :disabled="disabled"
      :class="[
        'flex w-full items-center justify-between border text-left transition-all duration-150',
        'bg-surface text-text-primary shadow-card',
        'focus:outline-none focus:border-[var(--brand-primary)] focus:ring-2 focus:ring-[var(--brand-primary)]/20 dark:focus:border-[#68d388] dark:focus:ring-[#68d388]/20',
        sizeClasses,
        open
          ? 'border-[var(--brand-primary)] ring-2 ring-[var(--brand-primary)]/20 dark:border-[#68d388] dark:ring-[#68d388]/20'
          : 'border-border-subtle hover:border-[var(--brand-primary)]/50 dark:hover:border-[#68d388]/50',
        disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer',
        triggerClass,
      ]"
      @click="toggleMenu"
    >
      <span
        :class="[
          'min-w-0 truncate leading-tight',
          isPlaceholder ? 'text-text-muted' : 'font-medium text-text-primary',
        ]"
      >
        {{ displayLabel }}
      </span>
      <ChevronDown
        :class="[
          'shrink-0 text-text-muted transition-transform duration-150',
          size === 'xs' ? 'h-3.5 w-3.5' : 'h-4 w-4',
          open ? 'rotate-180 text-[var(--brand-primary)] dark:text-[#68d388]' : '',
        ]"
        aria-hidden="true"
      />
    </button>

    <Teleport to="body">
      <Transition
        enter-active-class="transition duration-150 ease-out"
        enter-from-class="opacity-0 -translate-y-1 scale-[0.99]"
        enter-to-class="opacity-100 translate-y-0 scale-100"
        leave-active-class="transition duration-100 ease-in"
        leave-from-class="opacity-100 translate-y-0 scale-100"
        leave-to-class="opacity-0 -translate-y-1 scale-[0.99]"
      >
        <ul
          v-if="open"
          :id="listboxId"
          ref="listRef"
          role="listbox"
          :aria-labelledby="labelledBy"
          :aria-label="ariaLabel"
          :style="menuStyle"
          class="z-[120] overflow-y-auto rounded-xl border border-border-standard/80 bg-surface p-1.5 shadow-elevated focus:outline-none"
        >
          <li
            v-for="(opt, idx) in options"
            :id="optionId(idx)"
            :key="`${String(opt.value)}-${idx}`"
            role="option"
            :title="opt.title || opt.label"
            :aria-selected="opt.value === modelValue"
            :aria-disabled="opt.disabled ? 'true' : undefined"
            :data-highlighted="idx === highlightedIndex"
            :data-value="opt.value === null ? '' : String(opt.value)"
            :class="[
              'flex items-center justify-between gap-2 rounded-lg px-2.5 py-2 transition-colors duration-100',
              size === 'xs' ? 'text-xs py-1.5' : 'text-sm',
              opt.disabled
                ? 'cursor-not-allowed opacity-45'
                : 'cursor-pointer',
              opt.value === modelValue
                ? 'bg-[var(--conv-selected)] font-semibold text-[var(--brand-dark)] dark:text-[#F0F4F1]'
                : idx === highlightedIndex
                  ? 'bg-[var(--conv-hover)] text-text-primary'
                  : 'text-text-primary hover:bg-[var(--conv-hover)]',
            ]"
            @mouseenter="!opt.disabled && (highlightedIndex = idx)"
            @mousedown.prevent="selectOption(opt)"
          >
            <span class="min-w-0 truncate">{{ opt.label }}</span>
            <Check
              v-if="opt.value === modelValue"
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
