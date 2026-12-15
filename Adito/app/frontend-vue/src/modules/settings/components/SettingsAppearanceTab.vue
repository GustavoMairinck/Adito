<script setup lang="ts">
import { onMounted } from 'vue'
import { RotateCcw, Type } from 'lucide-vue-next'
import { initializeFontScale, useFontScale } from '@/common/composables/useFontScale'

const {
  fontScale,
  currentOption,
  canDecrease,
  canIncrease,
  setFontScale,
  stepFontScale,
  resetFontScale,
  options: fontScaleOptions,
} = useFontScale()

onMounted(() => {
  initializeFontScale()
})
</script>

<template>
  <div class="space-y-6" data-testid="settings-appearance-tab">
    <section class="premium-card overflow-hidden">
      <div class="flex items-center gap-3 border-b border-border-subtle bg-surface/20 px-6 py-5 md:px-8">
        <div class="rounded-lg bg-accent/10 p-2">
          <Type class="h-5 w-5 text-accent" stroke-width="2" />
        </div>
        <div>
          <h2 class="text-lg font-semibold text-text-primary">Tamanho da fonte</h2>
          <p class="mt-0.5 text-xs text-text-secondary">
            Ajuste o tamanho do texto em todo o aplicativo. Aplicado na hora e salvo automaticamente.
          </p>
        </div>
      </div>

      <div class="space-y-4 px-6 py-5 md:px-8">
        <div class="flex min-h-[36px] flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <span data-testid="font-scale-current-label" class="text-sm font-semibold text-text-primary">
              {{ currentOption.label }}
            </span>
            <span class="rounded-full border border-border-subtle bg-surface-elevated px-2.5 py-0.5 font-mono text-xs font-medium text-text-secondary tabular-nums">
              {{ currentOption.scaleLabel }}
            </span>
            <span class="text-xs text-text-muted">
              {{ currentOption.hint }}
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <button
              v-if="fontScale !== 'padrao'"
              type="button"
              data-testid="font-scale-reset"
              class="inline-flex items-center gap-1.5 rounded-full border border-border-subtle bg-surface px-3 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:border-border-standard hover:bg-surface-elevated hover:text-text-primary"
              @click="resetFontScale"
            >
              <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
              Restaurar padrão
            </button>

            <div class="inline-flex items-center gap-1 rounded-full border border-border-subtle bg-surface-elevated/60 p-1">
              <button
                type="button"
                data-testid="font-scale-decrease"
                aria-label="Diminuir tamanho da fonte"
                :disabled="!canDecrease"
                class="flex h-7 min-w-[34px] items-center justify-center rounded-full px-2.5 text-xs font-semibold text-text-primary transition-colors hover:bg-surface disabled:opacity-40"
                @click="stepFontScale(-1)"
              >
                A-
              </button>
              <button
                type="button"
                data-testid="font-scale-increase"
                aria-label="Aumentar tamanho da fonte"
                :disabled="!canIncrease"
                class="flex h-7 min-w-[34px] items-center justify-center rounded-full px-2.5 text-xs font-semibold text-text-primary transition-colors hover:bg-surface disabled:opacity-40"
                @click="stepFontScale(1)"
              >
                A+
              </button>
            </div>
          </div>
        </div>

        <div
          role="radiogroup"
          aria-label="Tamanho da fonte"
          class="grid grid-cols-2 gap-1.5 rounded-2xl border border-border-subtle bg-surface-elevated/55 p-1.5 sm:grid-cols-5"
        >
          <button
            v-for="opt in fontScaleOptions"
            :key="opt.value"
            type="button"
            role="radio"
            :aria-checked="fontScale === opt.value"
            :aria-label="`${opt.label} (${opt.scaleLabel})`"
            :data-testid="`font-scale-${opt.value}`"
            :class="[
              'flex min-w-0 flex-col items-center justify-between gap-1.5 rounded-xl px-2.5 py-3 text-center transition-colors',
              fontScale === opt.value
                ? 'border border-[var(--brand-primary)] bg-[var(--accent-light)] text-text-primary shadow-xs dark:border-[#68d388]'
                : 'border border-transparent text-text-secondary hover:bg-surface hover:text-text-primary',
            ]"
            @click="setFontScale(opt.value)"
          >
            <span
              aria-hidden="true"
              class="flex h-8 items-end justify-center font-semibold leading-none tracking-tight"
              :style="{ fontSize: `${opt.previewSizePx}px` }"
            >
              Aa
            </span>
            <span class="text-[12px] font-medium leading-tight">
              {{ opt.label }}
            </span>
          </button>
        </div>

        <div
          data-testid="font-scale-preview"
          class="flex flex-col items-center justify-center rounded-2xl border border-border-subtle bg-surface-elevated/60 px-6 py-5 text-center"
        >
          <p class="text-xs font-semibold uppercase tracking-wider text-text-muted">
            Pré-visualização ao vivo
          </p>
          <p class="mt-1.5 max-w-xl text-sm font-medium text-text-primary">
            Explore projetos de pesquisa, ações de extensão e bolsas do IFES Campus Serra.
          </p>
          <p class="mt-1 max-w-xl text-xs text-text-secondary">
            Somente o tamanho dos textos muda — margens, bordas e proporções da tela permanecem estáveis.
          </p>
        </div>
      </div>
    </section>
  </div>
</template>
