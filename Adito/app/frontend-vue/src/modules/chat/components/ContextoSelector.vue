<script setup lang="ts">
import { computed } from 'vue'
import { Database, Lock } from 'lucide-vue-next'
import AppSelect from '@/common/components/AppSelect.vue'
import { useContextos } from '@/common/composables/useContextos'

/**
 * Conversa nova: escolhe o contexto de dados. Conversa existente: mostra o contexto fixo dela.
 */
const props = defineProps<{
  conversationContextoId?: string | null
  isNewConversation: boolean
}>()

const { contextos, selectedId, select, nameOf, loaded } = useContextos()

const fixedName = computed(() => nameOf(props.conversationContextoId) || 'Contexto removido')
const singleContexto = computed(() => (contextos.value.length === 1 ? contextos.value[0] : null))
const contextoOptions = computed(() => contextos.value.map((c) => ({ value: c.id, label: c.name })))
</script>

<template>
  <div class="mx-auto flex w-full min-w-0 max-w-6xl flex-wrap items-center gap-2 px-4 pt-2 sm:px-6 md:px-7 text-xs text-text-secondary">
    <Database class="h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] dark:text-[#68d388]" />

    <template v-if="isNewConversation">
      <template v-if="loaded && contextos.length === 0">
        <span class="text-amber-700 dark:text-amber-300">Nenhum contexto carregado.</span>
        <RouterLink
          to="/configuracoes?aba=contextos"
          class="font-semibold text-[var(--brand-primary)] underline-offset-2 hover:underline dark:text-[#68d388]"
        >
          Carregar dados em Configurações
        </RouterLink>
      </template>

      <template v-else-if="singleContexto">
        <span class="inline-flex items-center gap-1.5 rounded-full border border-border-subtle bg-surface px-2.5 py-0.5 font-medium text-text-primary">
          {{ singleContexto.name }}
        </span>
      </template>

      <template v-else>
        <label id="chat-contexto-label" for="chat-contexto-select" class="shrink-0">Contexto de dados:</label>
        <div class="min-w-[180px] max-w-xs">
          <AppSelect
            id="chat-contexto-select"
            labelled-by="chat-contexto-label"
            aria-label="Contexto de dados"
            size="compact"
            placeholder="Escolha um contexto"
            :model-value="selectedId ?? ''"
            :options="contextoOptions"
            @update:model-value="select($event ? String($event) : null)"
          />
        </div>
      </template>
    </template>

    <template v-else>
      <Lock class="h-3 w-3 shrink-0 text-text-muted" />
      <span>Contexto desta conversa: <strong class="font-semibold text-text-primary">{{ fixedName }}</strong></span>
    </template>
  </div>
</template>
