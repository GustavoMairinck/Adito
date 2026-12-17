<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import SidebarNav from '@/common/components/navigation/SidebarNav.vue'
import { CheckCircle2, Menu, RefreshCw, X } from 'lucide-vue-next'

import BrandIcon from '@/common/components/BrandIcon.vue'
import PrimeiroUsoDados from '@/common/components/feedback/PrimeiroUsoDados.vue'
import { CONTAGEM_REINICIO_SEGUNDOS, useAtualizacoes } from '@/common/composables/useAtualizacoes'

const isSidebarOpen = ref(false)
const mainRef = ref<HTMLElement | null>(null)
const route = useRoute()

/** Rotas que gerenciam a própria rolagem interna (ex.: Chat) não devem rolar o `<main>`. */
const lockMainScroll = computed(() => ['/chat', '/explorar'].includes(route.path))

function resetMainScroll() {
  if (mainRef.value) {
    mainRef.value.scrollTop = 0
    mainRef.value.scrollLeft = 0
  }
  if (typeof window !== 'undefined') {
    window.scrollTo(0, 0)
  }
}

watch(
  () => [route.path, route.query.aba],
  () => {
    resetMainScroll()
    void nextTick(resetMainScroll)
  },
)

// Monitora atualizações ao abrir, a cada 30 min e ao retornar foco (cooldown 15 min).
const {
  app,
  precisaPrimeiraCarga,
  segundosParaReinicio,
  toastDadosAtualizados,
  iniciarMonitoramento,
  pararMonitoramento,
  reiniciarAgora,
  adiarReinicio,
  fecharToastDados,
} = useAtualizacoes()

const modalReinicioAberto = computed(() => Boolean(app.value && segundosParaReinicio.value !== null))
const progressoContagemPct = computed(() => {
  if (segundosParaReinicio.value === null) return 0
  return Math.max(0, Math.min(100, (segundosParaReinicio.value / CONTAGEM_REINICIO_SEGUNDOS) * 100))
})

function aoTeclarReinicio(ev: KeyboardEvent) {
  if (ev.key === 'Escape' && modalReinicioAberto.value) {
    ev.preventDefault()
    ev.stopPropagation()
    ev.stopImmediatePropagation()
    adiarReinicio()
  }
}

onMounted(() => {
  iniciarMonitoramento()
  window.addEventListener('keydown', aoTeclarReinicio, true)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', aoTeclarReinicio, true)
  pararMonitoramento()
})

function toggleSidebar() {
  isSidebarOpen.value = !isSidebarOpen.value
}
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-primary text-primary">
    <header class="md:hidden fixed top-0 left-0 right-0 z-50 flex h-16 items-center justify-between border-b border-border-subtle bg-surface/95 px-5 backdrop-blur-md">
      <div class="flex items-center gap-2">
        <BrandIcon class="h-8 w-8" />
        <h1 class="text-xl font-semibold tracking-[-0.04em] text-primary">Adito</h1>
      </div>

      <button
        aria-label="Abrir menu de navegação"
        :aria-expanded="isSidebarOpen"
        @click="toggleSidebar"
        class="rounded-lg border border-border-subtle bg-surface-elevated/90 p-2.5 text-text-secondary transition-colors hover:bg-surface-elevated hover:text-primary"
      >
        <Menu class="h-6 w-6" />
      </button>
    </header>

    <SidebarNav v-model:isOpen="isSidebarOpen" />

    <main
      ref="mainRef"
      :class="[
        'min-w-0 flex-1 overflow-x-hidden pt-16 md:pt-0',
        lockMainScroll ? 'overflow-hidden' : 'overflow-y-auto',
      ]"
    >
      <!-- O Explorar dados fica na memória enquanto o app está aberto: abas SQL, resultados e o gráfico montado voltam como estavam (#184). -->
      <RouterView v-slot="{ Component }">
        <KeepAlive include="ExplorarDadosView">
          <component :is="Component" />
        </KeepAlive>
      </RouterView>
    </main>

    <div
      v-if="isSidebarOpen"
      class="md:hidden fixed inset-0 z-[55] bg-black/45 backdrop-blur-sm transition-opacity duration-300"
      @click="isSidebarOpen = false"
    />

    <PrimeiroUsoDados v-if="precisaPrimeiraCarga" />

    <transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0"
      enter-to-class="opacity-100"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="modalReinicioAberto && app"
        class="fixed inset-0 z-[90] flex items-center justify-center p-4"
      >
        <div
          class="absolute inset-0 bg-black/50 backdrop-blur-[1px]"
          @click="adiarReinicio"
        />

        <div
          role="dialog"
          aria-modal="true"
          aria-live="polite"
          aria-label="Reinício automático para atualização"
          data-testid="banner-reinicio-atualizacao"
          class="relative w-full max-w-md overflow-hidden rounded-2xl border border-border-subtle bg-surface p-6 text-left text-sm text-text-primary shadow-[rgba(0,0,0,0.16)_0px_0px_0px_1px,rgba(0,0,0,0.16)_0px_16px_40px] dark:border-white/[0.12]"
        >
          <button
            type="button"
            aria-label="Fechar"
            class="absolute right-4 top-4 rounded-lg p-1.5 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
            @click="adiarReinicio"
          >
            <X class="h-4 w-4" />
          </button>

          <div class="flex items-center gap-3.5 pr-6">
            <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-light)] text-base font-bold tabular-nums text-[var(--brand-primary)] dark:bg-[#2B7A42]/25 dark:text-[#68d388]">
              {{ segundosParaReinicio }}s
            </div>
            <div class="min-w-0">
              <h3 class="text-base font-semibold tracking-tight text-text-primary">
                Nova versão v{{ app.version }} pronta
              </h3>
              <p class="mt-0.5 flex items-center gap-1.5 text-xs text-text-muted">
                <RefreshCw class="h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" />
                <span>Atualização baixada em segundo plano</span>
              </p>
            </div>
          </div>

          <p class="mt-3.5 text-sm leading-relaxed text-text-secondary">
            O Adito está reiniciando em <strong class="tabular-nums text-text-primary">{{ segundosParaReinicio }}s</strong> para concluir a atualização. Suas conversas e painéis são preservados.
          </p>

          <div class="mt-4">
            <div class="h-2 w-full overflow-hidden rounded-full bg-surface-elevated">
              <div
                class="h-full rounded-full bg-[var(--brand-primary)] transition-all duration-1000 ease-linear dark:bg-[#68d388]"
                :style="{ width: `${progressoContagemPct}%` }"
              />
            </div>
            <div class="mt-1.5 flex items-center justify-between text-xs text-text-muted">
              <span>Você pode cancelar a qualquer momento</span>
              <span class="tabular-nums font-medium">{{ segundosParaReinicio }} / {{ CONTAGEM_REINICIO_SEGUNDOS }}s</span>
            </div>
          </div>

          <div class="mt-5 flex items-center gap-3">
            <button
              type="button"
              class="flex-1 cursor-pointer rounded-xl border border-border-standard bg-surface px-4 py-2.5 text-sm font-medium text-text-primary transition-colors hover:bg-surface-elevated focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)]"
              @click="adiarReinicio"
            >
              Adiar
            </button>
            <button
              type="button"
              class="flex flex-1 cursor-pointer items-center justify-center rounded-xl bg-[var(--brand-primary)] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--brand-primary)] focus-visible:ring-offset-2"
              @click="reiniciarAgora"
            >
              Reiniciar agora
            </button>
          </div>
        </div>
      </div>
    </transition>

    <div
      v-if="toastDadosAtualizados"
      class="pointer-events-none fixed bottom-4 right-4 z-[65] flex max-w-md flex-col items-end gap-2.5 px-4"
    >
      <div
        role="status"
        aria-live="polite"
        data-testid="toast-dados-atualizados"
        class="pointer-events-auto flex items-center gap-2.5 rounded-xl border border-emerald-300/70 bg-surface px-3.5 py-2.5 text-xs font-medium text-text-primary shadow-premium dark:border-emerald-500/35"
      >
        <CheckCircle2 class="h-4 w-4 shrink-0 text-emerald-600 dark:text-[#68d388]" />
        <span>{{ toastDadosAtualizados }}</span>
        <button
          type="button"
          aria-label="Fechar aviso de dados atualizados"
          class="ml-1 rounded p-0.5 text-text-muted transition-colors hover:text-text-primary"
          @click="fecharToastDados"
        >
          <X class="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  </div>
</template>
