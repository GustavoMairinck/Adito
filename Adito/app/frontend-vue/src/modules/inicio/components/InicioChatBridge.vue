<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, MessageSquare, Settings, Sparkles } from 'lucide-vue-next'
import type { InicioChatSuggestion } from '../types'

const props = defineProps<{
  title: string
  description?: string
  suggestions: InicioChatSuggestion[]
  llmConfigured: boolean
}>()

const router = useRouter()
const pendingQuery = ref<string | null>(null)

function openChat(query?: string, autoSend = false) {
  if (!props.llmConfigured) {
    pendingQuery.value = query || 'Quero fazer uma pergunta personalizada sobre os dados'
    return
  }
  if (query) {
    void router.push({
      path: '/chat',
      query: autoSend ? { q: query, enviar: '1' } : { q: query },
      state: { initialQuery: query, autoSend },
    })
  } else {
    void router.push({
      path: '/chat',
      query: { novo: '1' },
      state: { newChat: true },
    })
  }
}

function openChatAnyway() {
  const q = pendingQuery.value
  pendingQuery.value = null
  if (q && q !== 'Quero fazer uma pergunta personalizada sobre os dados') {
    void router.push({ path: '/chat', query: { q }, state: { initialQuery: q } })
  } else {
    void router.push({ path: '/chat', query: { novo: '1' }, state: { newChat: true } })
  }
}

function goToProviderSettings() {
  pendingQuery.value = null
  void router.push({ path: '/configuracoes', query: { aba: 'ia' } })
}
</script>

<template>
  <section
    aria-label="Perguntar no Chat com IA"
    class="rounded-xl border border-border-subtle bg-surface p-5 shadow-premium"
  >
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div class="space-y-1">
        <div class="flex items-center gap-2">
          <Sparkles class="h-4.5 w-4.5 text-accent" />
          <h3 class="text-base font-semibold text-text-primary">{{ title }}</h3>
        </div>
        <p v-if="description" class="text-sm text-text-secondary">{{ description }}</p>
      </div>

      <button
        type="button"
        data-testid="inicio-abrir-chat"
        class="inline-flex items-center gap-2 rounded-lg bg-accent px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-accent-hover"
        @click="openChat()"
      >
        <MessageSquare class="h-4 w-4" />
        Perguntar no Chat
        <ArrowRight class="h-3.5 w-3.5" />
      </button>
    </div>

    <div v-if="suggestions.length" class="mt-4 flex flex-wrap gap-2">
      <button
        v-for="item in suggestions"
        :key="item.query"
        type="button"
        class="rounded-lg border border-border-subtle bg-surface-elevated/60 px-3 py-1.5 text-left text-xs font-medium text-text-primary transition-colors hover:border-[var(--brand-primary)]/40 hover:bg-surface-elevated"
        @click="openChat(item.query, true)"
      >
        {{ item.label }}
      </button>
    </div>

    <div
      v-if="pendingQuery && !llmConfigured"
      data-testid="inicio-chat-sem-ia-aviso"
      role="status"
      class="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border-subtle bg-surface-elevated px-4 py-3 text-xs text-text-primary"
    >
      <div class="space-y-0.5">
        <p class="font-semibold">
          O Chat com IA precisa de um provedor configurado.
        </p>
        <p class="opacity-85">
          Você pode continuar explorando todos os indicadores e gráficos aqui em Início sem chave de API, ou configurar um provedor (nuvem ou Ollama local) em Configurações.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          data-testid="inicio-ir-configuracoes-ia"
          class="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 font-semibold text-white transition-colors hover:bg-accent-hover"
          @click="goToProviderSettings"
        >
          <Settings class="h-3.5 w-3.5" />
          Configurar Provedor de IA
        </button>
        <button
          type="button"
          class="rounded-lg border border-current/25 px-3 py-1.5 font-medium transition-colors hover:bg-black/5 dark:hover:bg-white/10"
          @click="openChatAnyway"
        >
          Abrir Chat
        </button>
      </div>
    </div>
  </section>
</template>
