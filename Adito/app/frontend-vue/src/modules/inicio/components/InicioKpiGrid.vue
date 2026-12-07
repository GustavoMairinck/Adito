<script setup lang="ts">
import type { Component } from 'vue'

export interface InicioKpiItem {
  key: string
  title: string
  value: string
  subtitle?: string
  badge?: string
  icon: Component
}

defineProps<{
  items: InicioKpiItem[]
  loading?: boolean
}>()
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <article
      v-for="item in items"
      :key="item.key"
      class="flex flex-col justify-between rounded-xl border border-border-subtle bg-surface p-4 shadow-premium transition-colors"
    >
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0">
          <p class="text-xs font-medium uppercase tracking-[0.04em] text-text-secondary">
            {{ item.title }}
          </p>
          <p
            class="mt-1.5 text-2xl font-bold tracking-[-0.02em] text-text-primary"
            :data-testid="`kpi-${item.key}`"
          >
            {{ loading ? '…' : item.value }}
          </p>
        </div>
        <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent-light text-accent">
          <component :is="item.icon" class="h-4.5 w-4.5" stroke-width="1.9" />
        </div>
      </div>

      <div v-if="item.subtitle || item.badge" class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p v-if="item.subtitle" class="text-xs text-text-secondary">
          {{ item.subtitle }}
        </p>
        <span
          v-if="item.badge"
          class="rounded-full border border-border-subtle bg-surface-elevated/80 px-2 py-0.5 text-[11px] font-medium text-text-secondary"
        >
          {{ item.badge }}
        </span>
      </div>
    </article>
  </div>
</template>
