<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ArrowLeft, FileText, X } from 'lucide-vue-next'
import ChatReportForm, { type ReportOption } from '@/modules/chat/components/ChatReportForm.vue'
import ChatReportMessage from '@/modules/chat/components/ChatReportMessage.vue'
import type { ChatMessage, ChatReport, FieldFormat } from '@/modules/chat/types'
import { isChatChartType } from '@/modules/chat/utils/chartType'
import { valueKind } from '@/common/utils/valueFormat'

export interface DashboardReportWidgetItem {
  id: string
  title: string
  chartType: string
  sql: string
  rows: Array<Record<string, any>>
}

const props = defineProps<{
  isOpen: boolean
  widgets: DashboardReportWidgetItem[]
  contextoNome?: string | null
}>()

const emit = defineEmits<{
  (e: 'close'): void
}>()

const stage = ref<'form' | 'preview'>('form')
const generatedReport = ref<ChatReport | null>(null)
const reportMessageId = ref('')

const formOptions = computed<ReportOption[]>(() =>
  props.widgets.map(widget => ({
    id: widget.id,
    question: widget.title,
    chartType: isChatChartType(widget.chartType) ? widget.chartType : null,
  }))
)

const reportMessage = computed<ChatMessage | null>(() => {
  if (!generatedReport.value) return null
  return {
    id: reportMessageId.value,
    type: 'ai',
    text: generatedReport.value.title,
    timestamp: generatedReport.value.generatedAt,
    report: generatedReport.value,
  }
})

watch(() => props.isOpen, (open) => {
  if (open) {
    stage.value = 'form'
    generatedReport.value = null
  }
})

const inferFieldFormats = (rows: Array<Record<string, any>>): Record<string, FieldFormat> => {
  const firstRow = rows[0]
  if (!firstRow || typeof firstRow !== 'object') return {}
  const formats: Record<string, FieldFormat> = {}
  for (const column of Object.keys(firstRow)) {
    const kind = valueKind(column)
    if (kind === 'money') formats[column] = 'currency'
    else if (kind === 'percent') formats[column] = 'percent'
  }
  return formats
}

const handleGenerate = (payload: {
  title: string
  sections: Array<{ message_id: string; title: string; chart_type?: string | null }>
}) => {
  const byId = new Map(props.widgets.map(widget => [widget.id, widget]))
  const sections = payload.sections
    .map(section => {
      const widget = byId.get(section.message_id)
      if (!widget) return null
      return {
        sourceMessageId: widget.id,
        title: section.title,
        sql: widget.sql,
        fieldFormats: inferFieldFormats(widget.rows),
        chartType: isChatChartType(section.chart_type) ? section.chart_type : null,
        data: widget.rows,
        error: null,
      }
    })
    .filter((section): section is NonNullable<typeof section> => section !== null)

  reportMessageId.value = `painel-${Date.now().toString(36)}`
  generatedReport.value = {
    title: payload.title,
    contextoNome: props.contextoNome ?? null,
    generatedAt: new Date().toISOString(),
    sections,
    loaded: true,
  }
  stage.value = 'preview'
}

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && props.isOpen) {
    emit('close')
  }
}

onMounted(() => {
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="isOpen"
      class="fixed inset-0 z-[85] flex items-center justify-center bg-black/50 p-4 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label="Gerar relatório do Meu Painel"
      @click.self="emit('close')"
    >
      <div
        v-if="stage === 'form'"
        class="relative max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl"
      >
        <button
          type="button"
          class="absolute right-4 top-4 z-10 cursor-pointer rounded-md p-1.5 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
          aria-label="Fechar relatório"
          @click="emit('close')"
        >
          <X class="h-4 w-4" />
        </button>

        <ChatReportForm
          :options="formOptions"
          default-title="Relatório do Meu Painel"
          @cancel="emit('close')"
          @generate="handleGenerate"
        />
      </div>

      <div
        v-else-if="generatedReport && reportMessage"
        class="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-border-subtle bg-surface shadow-2xl"
      >
        <div class="flex shrink-0 items-center justify-between gap-3 border-b border-border-subtle px-5 py-3.5">
          <div class="flex items-center gap-2.5">
            <button
              type="button"
              class="btn-secondary inline-flex cursor-pointer items-center gap-1.5 px-2.5 py-1.5 text-xs"
              @click="stage = 'form'"
            >
              <ArrowLeft class="h-3.5 w-3.5" aria-hidden="true" />
              <span>Editar seleção</span>
            </button>
            <span class="hidden items-center gap-1.5 text-xs font-medium text-text-muted sm:inline-flex">
              <FileText class="h-3.5 w-3.5 text-accent" aria-hidden="true" />
              Pré-visualização do relatório
            </span>
          </div>
          <button
            type="button"
            class="cursor-pointer rounded-md p-1.5 text-text-muted transition-colors hover:bg-surface-elevated hover:text-text-primary"
            aria-label="Fechar relatório"
            @click="emit('close')"
          >
            <X class="h-4 w-4" />
          </button>
        </div>

        <div class="custom-scrollbar min-h-0 flex-1 overflow-y-auto p-5">
          <ChatReportMessage
            :message="reportMessage"
            :report="generatedReport"
          />
        </div>
      </div>
    </div>
  </Teleport>
</template>
