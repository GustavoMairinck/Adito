import { formatSeriesLabel } from '@/modules/chat/utils/format'

const ENUM_LABELS: Record<string, string> = {
  PESQUISA_APLICADA: 'Pesquisa aplicada',
  PESQUISA_BASICA: 'Pesquisa básica',
  APROVADO: 'Aprovado',
  RECUSADO: 'Recusado',
  SALVO: 'Salvo',
  APROVACAO_SOLICITADA: 'Aprovação solicitada',
  ARTIGO_OU_EVENTO: 'Artigos e congressos',
  LIVRO_OU_CAPITULO: 'Livros e capítulos',
  PATENTE_REGISTRO: 'Patentes e registros',
  TECNICA_ARTISTICA: 'Produção técnica/artística',
  ARTIGO_PERIODICO: 'Artigo em periódico',
  CAPITULO_LIVRO: 'Capítulo de livro',
  LIVRO_PUBLICADO: 'Livro publicado',
  PATENTE: 'Patente',
  PROGRAMA_COMPUTADOR: 'Programa de computador',
  SOFTWARE_SEM_PATENTE: 'Software sem patente',
  PRODUCAO_ARTISTICA_CULTURAL: 'Produção artística/cultural',
  TRABALHO_TECNICO: 'Trabalho técnico',
  TRABALHO_COMPLETO_CONGRESSO: 'Trabalho em congresso',
  RESUMO_CONGRESSO: 'Resumo em congresso',
  RESUMO_EXPANDIDO_CONGRESSO: 'Resumo expandido',
  OUTRA: 'Outra',
  OUTRO: 'Outro',
  CADASTRO_COMPLETO_SIGPESQ: 'Cadastro completo',
  INFERIDO_DE_ORIENTACAO: 'Inferido de orientação',
  CERTIFICADO: 'Certificado',
  CERTIFICADO_NAO_ATUALIZADO: 'Certificado (não atualizado)',
  EM_PREENCHIMENTO: 'Em preenchimento',
  EXCLUIDO: 'Excluído',
  BOLSISTA: 'Bolsista',
  VOLUNTARIO: 'Voluntário',
}

const UPPERCASE_SIGLAS = new Set([
  'pibic',
  'pibiti',
  'pivic',
  'piviti',
  'pibid',
  'finep',
  'jtc',
  'propos',
  'cnpq',
  'fapes',
  'capes',
])

export function formatDomainLabel(raw: unknown): string {
  if (raw === null || raw === undefined || raw === '') return '—'
  const text = String(raw).trim()
  if (!text) return '—'
  if (ENUM_LABELS[text]) return ENUM_LABELS[text]
  if (UPPERCASE_SIGLAS.has(text.toLowerCase())) {
    return text.toUpperCase()
  }
  if (text.includes('_') && text === text.toLowerCase()) {
    return text.toUpperCase().replace(/_/g, '-')
  }
  if (text.includes('_') && text === text.toUpperCase()) {
    return formatSeriesLabel(text)
  }
  return text
}

export function formatInt(value: number | null | undefined): string {
  const n = Number(value ?? 0)
  if (!Number.isFinite(n)) return '0'
  return new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(n)
}

export function isBeforeMinYear(ano: number | null, minYear: number | null | undefined): boolean {
  return ano != null && minYear != null && ano < minYear
}

export function formatMissingBeforeYear(minYear: number): string {
  return `Sem registro por ano antes de ${minYear}`
}

export function formatBrl(value: number | null | undefined): string {
  const n = Number(value ?? 0)
  if (!Number.isFinite(n)) return 'R$ 0,00'
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(n)
}

export function formatCompactBrl(value: number | null | undefined): string {
  const n = Number(value ?? 0)
  if (!Number.isFinite(n)) return 'R$ 0'
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(2).replace('.', ',')}M`
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(1).replace('.', ',')} mil`
  return formatBrl(n)
}
