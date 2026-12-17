import type { FieldFormat } from '@/modules/chat/types'
import { isTimeKey } from '@/common/utils/chartKeys'

/** Formatação de valores das respostas (tabela, cartão, eixos e tooltips), em pt-BR. */
export const fmt = (n: number, dec = 1) =>
  new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: dec }).format(n)

export const formatNumber = (value: number) => {
  if (value === undefined || value === null || Number.isNaN(value)) return '0'
  const abs = Math.abs(value)
  if (abs >= 1_000_000_000) return `${fmt(value / 1_000_000_000)}B`
  if (abs >= 1_000_000)     return `${fmt(value / 1_000_000)}M`
  if (abs >= 1_000)         return `${fmt(value / 1_000)}K`
  return fmt(value, 2)
}

export function formatDateValue(value: unknown) {
  if (value === null || value === undefined || value === '') return '—'
  const text = String(value)
  const datePart = text.split('T')[0]
  if (/^\d{4}-\d{2}-\d{2}$/.test(datePart)) {
    const [year, month, day] = datePart.split('-')
    return `${day}/${month}/${year}`
  }
  return text
}

const FRIENDLY_ENUM_VALUES: Record<string, string> = {
  INFERIDO_DE_ORIENTACAO: 'Inferido de orientação',
  CADASTRO_COMPLETO_SIGPESQ: 'Cadastro completo (SigPesq)',
  PESQUISA_APLICADA: 'Pesquisa aplicada',
  PESQUISA_BASICA: 'Pesquisa básica',
  APROVACAO_SOLICITADA: 'Aprovação solicitada',
  APROVADO: 'Aprovado',
  RECUSADO: 'Recusado',
  SALVO: 'Salvo',
}

function formatFriendlyEnum(value: unknown): string | null {
  if (typeof value !== 'string') return null
  return FRIENDLY_ENUM_VALUES[value.trim().toUpperCase()] ?? null
}

export function formatFieldValue(fieldFormats: Record<string, FieldFormat | string> | undefined, key: string | number, value: unknown) {
  if (value === null || value === undefined || value === '') return '—'

  const rawFormat = fieldFormats?.[String(key)]
  const format = String(rawFormat || '').replace(/^FieldFormat\./, '').toLowerCase() as FieldFormat | ''

  if (format === 'date') return formatDateValue(value)
  // Auto-detecta datas ISO (YYYY-MM-DD ou ISO datetime), mesmo quando a LLM marcou a coluna SQLite como "text".
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2}.*)?$/.test(value.trim())) {
    return formatDateValue(value.trim())
  }
  const friendlyEnum = formatFriendlyEnum(value)
  if (friendlyEnum) return friendlyEnum
  if (format === 'text') return String(value)
  // Ano, mês, trimestre… são rótulos, não quantidades: "2024", nunca "2.024".
  if (format !== 'currency' && format !== 'decimal' && format !== 'percent' && isTimeKey(String(key))) return String(value)

  const numericValue = Number(value)

  if (format === 'currency') {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(numericValue)
  }
  if (format === 'integer') {
    return new Intl.NumberFormat('pt-BR', { useGrouping: true, maximumFractionDigits: 0 }).format(numericValue)
  }
  if (format === 'percent') {
    return `${new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(numericValue)}%`
  }
  if (format === 'decimal') {
    return new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(numericValue)
  }

  // Sem formato definido: tenta auto-detectar pelo valor
  if (!Number.isFinite(numericValue)) return String(value)

  // Número inteiro
  if (Number.isInteger(numericValue)) {
    return new Intl.NumberFormat('pt-BR').format(numericValue)
  }
  // Número com decimais — formata com separadores pt-BR
  return new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(numericValue)
}

/** Escapa caracteres HTML antes de interpolar textos em tooltips customizados do ApexCharts. */
export function escapeTooltipHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

/** Transforma aliases técnicos/SQL (ex.: `total_producoes`, `series-1`) em rótulo legível para gráficos. */
export function formatSeriesLabel(raw: unknown): string {
  const text = String(raw ?? '').trim()
  if (!text) return ''
  const seriesMatch = /^series[-_\s]?(\d+)$/i.exec(text)
  if (seriesMatch) return `Série ${seriesMatch[1]}`
  const spaced = text
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
  if (!spaced) return ''
  return spaced.charAt(0).toUpperCase() + spaced.slice(1)
}
