<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  FlaskConical,
  Handshake,
  Users,
  BookOpen,
  Award,
  GraduationCap,
  ArrowRight
} from 'lucide-vue-next'
import BrandIcon from '@/common/components/BrandIcon.vue'
import type { ExportFormat } from '@/common/utils/exportData'
import type { ChatMessage, Conversation } from '@/modules/chat/types'
import ChatMessageBubble from '@/modules/chat/components/ChatMessageBubble.vue'
import ChatReportMessage from '@/modules/chat/components/ChatReportMessage.vue'
import type { ChatChartType } from '@/modules/chat/utils/chartType'

interface StarterCategory {
  key: string
  label: string
  subtitle?: string
  questions: string[]
}

const props = withDefaults(
  defineProps<{
    messages: ChatMessage[]
    currentConversation?: Conversation
    loading: boolean
    healthOnline: boolean | null
    starterCategories: StarterCategory[]
    llmConfigured?: boolean
  }>(),
  {
    llmConfigured: true,
  },
)

const emit = defineEmits<{
  (e: 'toggle-sql', id: string): void
  (e: 'pin', message: ChatMessage): void
  (e: 'export', payload: { message: ChatMessage; format: ExportFormat }): void
  (e: 'suggest', question: string): void
  (e: 'chart-type', payload: { id: string; type: ChatChartType }): void
}>()

const categoryIcons: Record<string, unknown> = {
  pesquisa: FlaskConical,
  extensao: Handshake,
  grupos: Users,
  producao: BookOpen,
  editais: Award,
  pesquisadores: GraduationCap,
}

const selected = ref<string | null>(null)

const activeMessages = computed(() =>
  props.messages.filter((message) => message.id !== 'welcome'),
)

const showWelcome = computed(() => activeMessages.value.length === 0 && !props.loading)

const selectedCategory = () =>
  props.starterCategories.find(c => c.key === selected.value) ?? null

function select(key: string) {
  selected.value = selected.value === key ? null : key
}
</script>

<template>
  <div class="relative flex h-full flex-1 flex-col overflow-hidden transition-colors bg-transparent">
    <div
      v-if="activeMessages.length > 0"
      class="hidden md:flex lg:hidden sticky top-0 z-20 items-center justify-between border-b border-border-subtle bg-surface/92 px-4 py-3 backdrop-blur-md shadow-sm"
    >
      <div class="flex items-center gap-2 overflow-hidden">
        <BrandIcon alt="" class="h-4 w-4" />
        <h2 class="truncate text-xs font-semibold text-primary">{{ currentConversation?.title }}</h2>
      </div>
    </div>

    <div
      data-testid="chat-scroll-container"
      class="flex-1 min-w-0 overflow-y-auto overflow-x-hidden px-3 py-4 min-h-[300px] bg-transparent sm:px-5 md:px-6 md:py-6 scroll-fade-mask"
    >
      <div
        v-if="showWelcome"
        class="mx-auto flex min-h-full max-w-2xl flex-col items-center gap-8 pt-6 sm:pt-12 pb-8 text-center"
      >
        <div class="flex max-w-lg flex-col items-center gap-4">
          <div class="flex items-center gap-2 text-accent">
            <BrandIcon alt="" class="h-11 w-11" />
            <span class="adito-wordmark text-4xl">Adito</span>
          </div>
          <h1 class="text-2xl font-semibold leading-tight text-text-primary sm:text-3xl">
            Explore a pesquisa e a extensão do Campus Serra
          </h1>
          <p class="text-sm leading-relaxed text-text-secondary">
            Pergunte sobre os dados ou escolha uma área para começar.
          </p>
        </div>

        <!-- Category grid -->
        <div class="flex w-full flex-wrap justify-center gap-3">
          <button
            v-for="category in starterCategories"
            :key="category.key"
            :aria-pressed="selected === category.key"
            :class="[
              'adito-topic group flex w-[calc((100%_-_0.75rem)/2)] flex-col items-center justify-center gap-3 px-3.5 py-5 sm:w-[calc((100%_-_1.5rem)/3)]'
            ]"
            @click="select(category.key)"
          >
            <div
              :class="[
                'adito-topic-icon flex h-10 w-10 items-center justify-center rounded-lg border transition-colors duration-200',
                selected === category.key
                  ? 'border-[var(--brand-primary)]/30 bg-[var(--brand-primary)]/15'
                  : 'border-[var(--brand-primary)]/12 bg-[var(--brand-primary)]/8 group-hover:border-[var(--brand-primary)]/25 group-hover:bg-[var(--brand-primary)]/12'
              ]"
            >
              <component
                :is="categoryIcons[category.key]"
                :class="[
                  'h-4.5 w-4.5 transition-colors duration-200',
                  selected === category.key
                    ? 'text-[var(--brand-primary)] dark:text-[#68d388]'
                    : 'text-text-secondary group-hover:text-[var(--brand-primary)] dark:group-hover:text-[#68d388]'
                ]"
                stroke-width="1.75"
              />
            </div>
            <div class="flex flex-col items-center gap-0.5">
              <span class="text-sm font-semibold leading-tight">{{ category.label }}</span>
              <span
                v-if="category.subtitle"
                class="text-xs text-text-muted leading-relaxed"
              >
                {{ category.subtitle }}
              </span>
            </div>
          </button>
        </div>

        <!-- Questions panel -->
        <transition
          enter-active-class="transition-all duration-200 ease-out"
          enter-from-class="opacity-0 translate-y-2"
          enter-to-class="opacity-100 translate-y-0"
          leave-active-class="transition-all duration-150 ease-in"
          leave-from-class="opacity-100 translate-y-0"
          leave-to-class="opacity-0 translate-y-2"
        >
          <div
            v-if="selectedCategory()"
            class="w-full rounded-xl border border-[var(--border-subtle)] bg-[#FFFFFF] dark:bg-[var(--bg-surface)] overflow-hidden shadow-xs"
          >
            <div class="flex items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-app)]/60 px-4 py-3 text-left">
              <span class="text-xs font-semibold uppercase tracking-widest text-[var(--brand-primary)] dark:text-[#68d388]">
                {{ selectedCategory()?.label }}
              </span>
              <span v-if="selectedCategory()?.subtitle" class="text-[11px] text-text-muted">
                {{ selectedCategory()?.subtitle }}
              </span>
            </div>
            <div class="divide-y divide-[var(--border-subtle)]">
              <button
                v-for="question in selectedCategory()?.questions"
                :key="question"
                type="button"
                :disabled="!llmConfigured"
                class="group flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-[var(--accent-light)]/60 disabled:opacity-50 disabled:hover:bg-transparent"
                @click="emit('suggest', question)"
              >
                <span class="text-sm text-text-secondary group-hover:text-[var(--neutral-dark)] transition-colors">
                  {{ question }}
                </span>
                <ArrowRight class="h-3.5 w-3.5 shrink-0 text-[var(--brand-primary)] opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100 transition-opacity" stroke-width="2" />
              </button>
            </div>
          </div>
        </transition>
      </div>

      <div
        data-testid="chat-messages-container"
        class="mx-auto flex w-full min-w-0 max-w-6xl flex-col space-y-6 md:space-y-8"
      >
        <template
          v-for="message in activeMessages"
          :key="message.id"
        >
          <ChatReportMessage v-if="message.report" :message="message" :report="message.report" />
          <ChatMessageBubble
            v-else
            :message="message"
            @toggle-sql="emit('toggle-sql', $event)"
            @pin="emit('pin', $event)"
            @export="emit('export', $event)"
            @suggest="emit('suggest', $event)"
            @chart-type="emit('chart-type', $event)"
          />
        </template>
        <slot name="after-messages" />
      </div>

      <div id="chat-bottom-anchor" />
    </div>
  </div>
</template>

<style scoped>
.scroll-fade-mask {
  mask-image: linear-gradient(
    to bottom,
    transparent 0%,
    black 40px,
    black calc(100% - 40px),
    transparent 100%
  );
  -webkit-mask-image: linear-gradient(
    to bottom,
    transparent 0%,
    black 40px,
    black calc(100% - 40px),
    transparent 100%
  );
}
</style>
