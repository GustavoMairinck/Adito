import { computed, shallowRef } from 'vue'
import { call, stream } from '@/common/api/core'
import type { ChatMessage, TraceStreamEvent, TraceStreamEventName } from '@/modules/chat/types'
import { chartKeys, isTimeKey } from '@/common/utils/chartKeys'
import { columnLabel } from '@/common/utils/friendlyNames'
import { normalizeTrace } from '@/modules/chat/utils/trace'
import { isChatChartType } from '@/modules/chat/utils/chartType'

function parseNumeric(value: unknown) {
  if (value === null || value === undefined || value === '') return null

  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null
  }

  const parsed = Number(String(value).trim())
  return Number.isFinite(parsed) ? parsed : null
}

const URL_KEY_RE = /^(link|url)(_|$)|_(link|url)$/i
const HTTP_VALUE_RE = /^https?:\/\//i

function isUrlDimension(key: string, rows: Array<Record<string, any>>): boolean {
  if (URL_KEY_RE.test(key)) return true
  return rows.some(row => typeof row[key] === 'string' && HTTP_VALUE_RE.test(row[key].trim()))
}

function buildCategory(row: Record<string, any>, dimensionKeys: string[], fallback: string) {
  const values = dimensionKeys
    .map(key => row[key])
    .filter(value => value !== null && value !== undefined && String(value).trim() !== '')

  return values.length ? values.map(String).join(' · ') : fallback
}

/**
 * Seleciona apenas as dimensões necessárias para identificar cada categoria no gráfico:
 * - exclui colunas de URL (ex.: link_lattes);
 * - ignora dimensões constantes quando há outra coluna que varia;
 * - usa só a 1ª dimensão se ela já identifica todas as linhas sem repetição;
 * - acrescenta no máximo 1 dimensão extra quando houver repetição (ex.: Campus · Ano ou homônimos).
 */
function selectCategoryKeys(rows: Array<Record<string, any>>, dimensionKeys: string[]): string[] {
  if (dimensionKeys.length <= 1) return dimensionKeys

  const nonUrl = dimensionKeys.filter(key => !isUrlDimension(key, rows))
  const candidates = nonUrl.length > 0 ? nonUrl : [dimensionKeys[0]]
  if (candidates.length <= 1) return candidates

  const varying = rows.length > 1
    ? candidates.filter(key => {
        const distinct = new Set(
          rows.map(row => row[key]).filter(v => v !== null && v !== undefined && String(v).trim() !== '').map(String),
        )
        return distinct.size > 1
      })
    : candidates
  const ordered = varying.length > 0 ? varying : [candidates[0]]

  const selected: string[] = [ordered[0]]
  if (rows.length <= 1 || ordered.length === 1) return selected

  const isUnique = (keys: string[]) => {
    const seen = new Set(rows.map((row, idx) => buildCategory(row, keys, `Item ${idx + 1}`)))
    return seen.size === rows.length
  }

  if (isUnique(selected)) return selected

  for (let i = 1; i < ordered.length && selected.length < 2; i++) {
    selected.push(ordered[i])
    if (isUnique(selected)) break
  }

  return selected
}

function temporalSortValue(raw: unknown): string | number | null {
  if (raw === null || raw === undefined) return null
  const text = String(raw).trim()
  if (!text) return null

  // Ano numérico puro (ex.: 2024) ou número simples (mês 1..12)
  if (/^\d{1,4}$/.test(text)) {
    return Number(text)
  }
  // ISO YYYY-MM-DD ou YYYY-MM
  const iso = text.match(/^(\d{4})-(\d{2})(?:-(\d{2}))?/)
  if (iso) {
    return `${iso[1]}-${iso[2]}-${iso[3] || '01'}`
  }
  // DD/MM/YYYY
  const brDate = text.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
  if (brDate) {
    return `${brDate[3]}-${brDate[2]}-${brDate[1]}`
  }
  // MM/YYYY
  const brMonth = text.match(/^(\d{2})\/(\d{4})$/)
  if (brMonth) {
    return `${brMonth[2]}-${brMonth[1]}-01`
  }
  // Trimestre / Semestre (ex.: 2024-Q1, 2024.1, 2024/1)
  const period = text.match(/^(\d{4})[-/. ]?[QqTtSs]?(\d{1,2})$/)
  if (period) {
    return `${period[1]}-${period[2].padStart(2, '0')}`
  }
  return null
}

function sortTemporalRows(rows: Array<Record<string, any>>, timeKey: string): Array<Record<string, any>> {
  return [...rows].sort((a, b) => {
    const va = temporalSortValue(a[timeKey])
    const vb = temporalSortValue(b[timeKey])
    if (va === null && vb === null) return 0
    if (va === null) return 1
    if (vb === null) return -1
    if (typeof va === 'number' && typeof vb === 'number') return va - vb
    return String(va).localeCompare(String(vb), 'pt-BR', { numeric: true })
  })
}

const YEAR_KEY_RE = /^(ano|anos|year)$/i
const YEAR_PREFIX_SUFFIX_RE = /^(ano|year)_|_(ano|year)$/i

function isYearKey(key: string): boolean {
  return YEAR_KEY_RE.test(key) || YEAR_PREFIX_SUFFIX_RE.test(key)
}

export function buildChart(data?: Array<Record<string, any>>) {
  if (!data || data.length === 0) {
    return null
  }

  // Mesma regra do Meu painel: ano, mês e colunas de texto viram o eixo; o resto, séries.
  const { dimensionKeys, metricKeys } = chartKeys(data)
  if (metricKeys.length === 0) return null

  const categoryKeys = selectCategoryKeys(data, dimensionKeys)
  const isTemporal = categoryKeys.length === 1 && isTimeKey(categoryKeys[0])
  const isYearAxis = categoryKeys.length === 1 && isYearKey(categoryKeys[0])
  let orderedData = isTemporal ? sortTemporalRows(data, categoryKeys[0]) : data
  let excludedTemporalNote: string | undefined

  // Apenas em agrupamentos por ano: remove registros sem ano informado (null, 'Sem Ano', 'Não Informado')
  // da linha do tempo para não distorcer a escala/tendência — os valores continuam completos na tabela abaixo.
  if (isYearAxis) {
    const timeKey = categoryKeys[0]
    const validRows = orderedData.filter(row => temporalSortValue(row[timeKey]) !== null)
    const missingCount = orderedData.length - validRows.length
    if (missingCount > 0 && validRows.length >= 2) {
      orderedData = validRows
      excludedTemporalNote = 'Registros sem ano informado foram mantidos apenas na tabela abaixo.'
    }
  }

  const xAxisLabel = categoryKeys.map(columnLabel).join(' · ')

  return {
    categories: orderedData.map((row, index) => buildCategory(row, categoryKeys, `Item ${index + 1}`)),
    series: metricKeys.map(key => ({
      name: columnLabel(key),
      data: orderedData.map(row => parseNumeric(row[key]) || 0)
    })),
    ...(xAxisLabel ? { xAxisLabel } : {}),
    ...(isTemporal ? { isTemporal: true } : {}),
    ...(excludedTemporalNote ? { excludedTemporalNote } : {}),
  }
}

export function isScalarResultData(data?: Array<Record<string, any>>) {
  return !!(data && data.length === 1 && Object.keys(data[0]).length === 1)
}

const TRACE_EVENTS = new Set<TraceStreamEventName>([
  'step_start',
  'step_detail',
  'step_code',
  'step_complete',
  'step_error',
])

interface StreamHandlers {
  onToken?: (token: string) => void
  onStatus?: (message: string, payload?: Record<string, any>) => void
  onTraceEvent?: (event: TraceStreamEvent) => void
  onResult?: (message: ChatMessage) => void
}

function mapResponseToMessage(data: any): ChatMessage {
  const isScalarResult = isScalarResultData(data.data)

  return {
    id: data.message_id || `${Date.now() + 1}`,
    type: 'ai',
    text: data.type === 'fallback' ? '' : (data.text || data.answer || 'Nao consegui processar sua pergunta.'),
    timestamp: new Date().toISOString(),
    conversationId: data.conversation_id,
    userMessageId: data.user_message_id,
    sql: data.sql,
    table: data.data,
    isScalarResult,
    chart: !isScalarResult ? buildChart(data.data) : null,
    isFallback: data.type === 'fallback',
    isChat: data.type === 'chat',
    fallbackScore: data.score,
    fallbackMessage: data.message,
    explanation: data.explanation,
    suggestions: data.suggestions,
    related_attributes: data.related_attributes,
    fieldFormats: data.field_formats,
    caveats: Array.isArray(data.caveats) ? data.caveats.filter((c: unknown): c is string => typeof c === 'string' && c.trim().length > 0) : [],
    trace: normalizeTrace(data.trace),
    suggestedChartType: isChatChartType(data.chart_type) ? data.chart_type : undefined,
  }
}

const activeControllers = shallowRef<Record<string, AbortController>>({})
let ephemeralStreamSeq = 0

function isCanceledError(error: any, signal: AbortSignal): boolean {
  return (
    signal.aborted
    || error?.name === 'CanceledError'
    || error?.status === 499
  )
}

export function migrateChatStreamKey(oldId: string, newId: string): void {
  if (!oldId || !newId || oldId === newId) return
  const current = activeControllers.value[oldId]
  if (!current) return
  const next = { ...activeControllers.value }
  delete next[oldId]
  next[newId] = current
  activeControllers.value = next
}

export function cancelChatStream(conversationId?: string | null): boolean {
  if (!conversationId) return false
  const controller = activeControllers.value[conversationId]
  if (!controller) return false
  const next = { ...activeControllers.value }
  delete next[conversationId]
  activeControllers.value = next
  controller.abort()
  return true
}

export function isChatConversationLoading(conversationId?: string | null): boolean {
  return !!(conversationId && activeControllers.value[conversationId])
}

export function resetChatApiForTests(): void {
  activeControllers.value = {}
  ephemeralStreamSeq = 0
}

export function useChatApi() {
  const activeConversationIds = computed(() => Object.keys(activeControllers.value))
  const isLoading = computed(() => activeConversationIds.value.length > 0)

  const isConversationLoading = isChatConversationLoading

  const checkHealth = async (): Promise<boolean> => {
    try {
      const data = await call('health')
      return !!data
    } catch {
      return false
    }
  }

  const askQuestionStream = async (
    questionText: string,
    conversationId?: string | null,
    handlers: StreamHandlers = {},
    contextoId?: string | null
  ): Promise<ChatMessage> => {
    let streamKey = conversationId || `__ephemeral_${++ephemeralStreamSeq}`
    const controller = new AbortController()
    activeControllers.value = { ...activeControllers.value, [streamKey]: controller }

    try {
      const payload: Record<string, any> = { question: questionText }
      if (conversationId) {
        payload.conversation_id = conversationId
      }
      if (contextoId && (!conversationId || conversationId.startsWith('local-'))) {
        // Conversa nova: o backend fixa este contexto nela.
        payload.contexto_id = contextoId
      }

      let lastResult: ChatMessage | null = null
      let streamError: string | null = null

      const maybeMigrateKey = (rawConversationId: unknown) => {
        if (streamKey.startsWith('local-') && rawConversationId) {
          const serverId = String(rawConversationId)
          migrateChatStreamKey(streamKey, serverId)
          streamKey = serverId
        }
      }

      await stream(
        'chat.stream',
        payload,
        (event, data) => {
          // Depois de um erro ou cancelamento, o resto do stream é ignorado.
          if (streamError || controller.signal.aborted) return
          if (event === 'token') {
            handlers.onToken?.(data.text || '')
          } else if (event === 'status') {
            maybeMigrateKey(data?.conversation_id)
            handlers.onStatus?.(data.message || 'Processando...', data)
          } else if (TRACE_EVENTS.has(event as TraceStreamEventName)) {
            handlers.onTraceEvent?.({ event: event as TraceStreamEventName, data: data || {} })
          } else if (event === 'error') {
            streamError = data.message || 'erro desconhecido'
          } else if (event === 'result') {
            maybeMigrateKey(data?.conversation_id)
            lastResult = mapResponseToMessage(data)
            handlers.onResult?.(lastResult)
          }
        },
        { signal: controller.signal },
      )
      if (streamError) throw new Error(streamError)

      if (lastResult) return lastResult
      throw new Error('stream finalizado sem resultado')
    } catch (error: any) {
      if (isCanceledError(error, controller.signal)) {
        return {
          id: `${Date.now() + 1}`,
          type: 'ai',
          text: '',
          timestamp: new Date().toISOString(),
          interrupted: true,
        }
      }
      return {
        id: `${Date.now() + 1}`,
        type: 'ai',
        text: error?.message || 'Erro ao processar sua pergunta. Tente novamente.',
        timestamp: new Date().toISOString(),
        error: true
      }
    } finally {
      if (activeControllers.value[streamKey] === controller) {
        const next = { ...activeControllers.value }
        delete next[streamKey]
        activeControllers.value = next
      }
    }
  }

  return {
    askQuestionStream,
    cancelStream: cancelChatStream,
    migrateStreamKey: migrateChatStreamKey,
    checkHealth,
    isLoading,
    isConversationLoading,
    activeConversationIds,
  }
}
