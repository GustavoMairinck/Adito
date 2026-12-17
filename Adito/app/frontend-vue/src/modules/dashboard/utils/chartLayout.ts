import type { AppSelectOption } from '@/common/components/AppSelect.vue'
import type { FontScale } from '@/common/composables/useFontScale'

export const MIN_CATEGORIES_FOR_PIE_OTHERS = 7

/**
 * Altura de linha da grade (`grid-layout-plus`) escalada conforme o tamanho da fonte
 * para que header, gráfico e rodapé nunca estourem os limites do card.
 */
export const GRID_ROW_HEIGHT_BY_FONT_SCALE: Record<FontScale, number> = {
  'muito-pequeno': 28,
  pequeno: 30,
  padrao: 32,
  grande: 38,
  'muito-grande': 44,
}

export function gridRowHeightForFontScale(scale: FontScale): number {
  return GRID_ROW_HEIGHT_BY_FONT_SCALE[scale] ?? 32
}

/**
 * Quebra um rótulo de eixo em múltiplas linhas preservando 100% do texto (sem reticências).
 * ApexCharts renderiza `string[]` como `<tspan>` empilhados no eixo X/Y.
 */
export function wrapAxisLabel(label: string, maxCharsPerLine: number): string | string[] {
  const normalized = String(label ?? '').trim().replace(/\s+/g, ' ')
  const limit = Math.max(8, Math.floor(maxCharsPerLine))
  if (!normalized || normalized.length <= limit) return normalized

  const words = normalized.split(' ')
  const lines: string[] = []
  let current = ''

  const pushLongWord = (word: string) => {
    for (let i = 0; i < word.length; i += limit) {
      lines.push(word.slice(i, i + limit))
    }
  }

  for (const word of words) {
    if (!current) {
      if (word.length > limit) {
        pushLongWord(word)
      } else {
        current = word
      }
      continue
    }

    if (`${current} ${word}`.length <= limit) {
      current = `${current} ${word}`
    } else {
      lines.push(current)
      if (word.length > limit) {
        pushLongWord(word)
        current = ''
      } else {
        current = word
      }
    }
  }

  if (current) lines.push(current)
  return lines.length === 1 ? lines[0] : lines
}

export interface VerticalXAxisLayout {
  rotate: number
  rotateAlways: boolean
  maxHeight: number
  bottomPadding: number
  fontSizePx: number
  formattedCategories: Array<string | string[]>
}

/**
 * Calcula disposição do eixo X (colunas, linhas, área) para que todos os rótulos
 * apareçam por inteiro, sem cortes nem sobreposições, respeitando largura real e escala de fonte.
 */
export function computeVerticalXAxisLayout(
  categories: string[],
  chartWidthPx: number,
  chartFontScale: number,
): VerticalXAxisLayout {
  const safeCount = Math.max(1, categories.length)
  const safeWidth = Math.max(260, chartWidthPx || 520)
  const scale = Math.max(0.85, chartFontScale || 1)
  const baseFontPx = safeCount > 14 ? 9.5 : 10.5
  const effectiveFontPx = baseFontPx * scale
  const avgCharPx = effectiveFontPx * 0.62

  const plotWidth = Math.max(180, safeWidth - Math.round(72 * scale))
  const slotWidth = plotWidth / safeCount
  const maxLabelLen = categories.reduce((max, c) => Math.max(max, String(c ?? '').trim().length), 0)
  const maxCharsSingleLine = Math.max(4, Math.floor((slotWidth - 8) / avgCharPx))

  // Caso 1: todos os rótulos cabem inteiros em uma linha reta.
  if (maxLabelLen <= maxCharsSingleLine) {
    return {
      rotate: 0,
      rotateAlways: false,
      maxHeight: Math.round(48 * scale),
      bottomPadding: Math.round(8 * scale),
      fontSizePx: baseFontPx,
      formattedCategories: categories.map((c) => String(c ?? '').trim()),
    }
  }

  // Caso 2: espaço por coluna permite quebrar em múltiplas linhas horizontais (sem inclinar).
  if (slotWidth >= Math.round(68 * scale) && safeCount <= 9) {
    const charsPerLine = Math.max(10, Math.min(22, Math.floor((slotWidth - 6) / avgCharPx)))
    const wrapped = categories.map((c) => wrapAxisLabel(c, charsPerLine))
    const maxLines = wrapped.reduce((max, item) => Math.max(max, Array.isArray(item) ? item.length : 1), 1)

    if (maxLines <= 3) {
      const lineHeight = Math.ceil(effectiveFontPx * 1.45)
      return {
        rotate: 0,
        rotateAlways: false,
        maxHeight: Math.max(Math.round(64 * scale), maxLines * lineHeight + Math.round(28 * scale)),
        bottomPadding: Math.round((8 + (maxLines - 1) * 4) * scale),
        fontSizePx: baseFontPx,
        formattedCategories: wrapped,
      }
    }
  }

  // Caso 3: muitas categorias ou rótulos extensos — inclinação suave preservando texto completo.
  const angleRad = (35 * Math.PI) / 180
  const maxDisplayLen = Math.min(maxLabelLen, 42)
  const projectedHeight = Math.ceil(maxDisplayLen * avgCharPx * Math.sin(angleRad) + effectiveFontPx * 2.2)
  const maxHeight = Math.max(Math.round(76 * scale), Math.min(Math.round(180 * scale), projectedHeight + 18))

  return {
    rotate: -35,
    rotateAlways: true,
    maxHeight,
    bottomPadding: Math.round(14 * scale),
    fontSizePx: baseFontPx,
    formattedCategories: categories.map((c) => String(c ?? '').trim()),
  }
}

export interface HorizontalYAxisLayout {
  maxWidth: number
  leftPadding: number
  fontSizePx: number
  formattedCategories: Array<string | string[]>
}

/**
 * Calcula largura e quebra de linhas para rótulos do eixo Y em barras horizontais,
 * evitando cortes à esquerda e preservando área útil para as barras.
 */
export function computeHorizontalYAxisLayout(
  categories: string[],
  chartWidthPx: number,
  chartFontScale: number,
): HorizontalYAxisLayout {
  const safeWidth = Math.max(280, chartWidthPx || 520)
  const scale = Math.max(0.85, chartFontScale || 1)
  const baseFontPx = 10.5
  const effectiveFontPx = baseFontPx * scale
  const avgCharPx = effectiveFontPx * 0.62

  const maxLabelLen = categories.reduce((max, c) => Math.max(max, String(c ?? '').trim().length), 0)
  const desiredWidth = Math.ceil(maxLabelLen * avgCharPx + 24)
  const upperCap = Math.min(Math.round(280 * scale), Math.round(safeWidth * 0.44))
  const lowerCap = Math.min(upperCap, Math.round(110 * scale))
  const maxWidth = Math.max(lowerCap, Math.min(upperCap, desiredWidth))
  const charsPerLine = Math.max(12, Math.floor((maxWidth - 16) / avgCharPx))

  return {
    maxWidth,
    leftPadding: Math.round(12 * scale),
    fontSizePx: baseFontPx,
    formattedCategories: categories.map((c) => wrapAxisLabel(c, charsPerLine)),
  }
}

/**
 * Regra unificada com o Chat: só agrupa em "Outros" em gráficos de Pizza com categorias suficientes
 * (>= 7), não temporais, e pelo menos 2 fatias pequenas (< 5% do maior valor).
 */
export function shouldGroupPieOthers(
  points: Array<{ total: number }>,
  isTemporal: boolean,
): boolean {
  if (isTemporal || points.length < MIN_CATEGORIES_FOR_PIE_OTHERS) return false
  const maxTotal = Math.max(...points.map((p) => p.total))
  if (maxTotal <= 0) return false
  const threshold = maxTotal * 0.05
  const smallCount = points.filter((p) => p.total < threshold).length
  const largeCount = points.length - smallCount
  return smallCount >= 2 && largeCount >= 1
}

/**
 * Gera opções de recorte (Top N) ocultando limites inúteis para a quantidade de registros.
 * Retorna lista com apenas 1 opção ("Todas") quando não há recorte útil aplicável.
 */
export function buildWidgetLimitOptions(totalRows: number, currentLimit: number): AppSelectOption[] {
  const presets = [5, 10, 15]
  const allLabel = totalRows > 0 ? `Todas (${totalRows})` : 'Todas as linhas'
  const options: AppSelectOption[] = [{ value: 0, label: allLabel }]
  const seen = new Set<number>([0])

  for (const n of presets) {
    if (totalRows > n || (currentLimit === n && n > 0)) {
      options.push({ value: n, label: `Top ${n}` })
      seen.add(n)
    }
  }

  if (currentLimit > 0 && !seen.has(currentLimit)) {
    options.push({ value: currentLimit, label: `Top ${currentLimit}` })
  }

  return options
}

/** Opções do dropdown de tipo de visualização de um card no Meu Painel. */
export function buildWidgetTypeOptions(canPie: boolean): AppSelectOption[] {
  return [
    { value: 'bar', label: 'Barras verticais' },
    { value: 'horizontal_bar', label: 'Barras horizontais' },
    { value: 'line', label: 'Linhas' },
    { value: 'area', label: 'Área' },
    {
      value: 'pie',
      label: 'Pizza',
      disabled: !canPie,
      title: canPie
        ? 'Gráfico de pizza'
        : 'Pizza indisponível: exige uma única série numérica com valores positivos',
    },
    { value: 'table', label: 'Tabela' },
  ]
}

/** Traduz mensagens técnicas (ex.: sqlite3.OperationalError) para linguagem clara ao usuário. */
export function friendlyWidgetErrorMessage(rawError: string | null | undefined): string {
  const text = String(rawError ?? '').trim()
  if (!text) return 'Não foi possível executar esta análise com a base de dados atual.'
  if (/no such column/i.test(text)) {
    return 'Um campo usado nesta análise foi renomeado ou não existe mais na base de dados atual.'
  }
  if (/no such table/i.test(text)) {
    return 'A tabela usada nesta análise foi alterada ou removida na base de dados atual.'
  }
  if (/syntax error/i.test(text)) {
    return 'A consulta salva possui um formato incompatível com a versão atual do aplicativo.'
  }
  if (/ambiguous column/i.test(text)) {
    return 'Um campo usado na consulta ficou ambíguo após a atualização da base de dados.'
  }
  if (/locked|busy|timeout/i.test(text)) {
    return 'A base de dados estava ocupada ao carregar este card. Tente atualizar novamente.'
  }
  // Se já vier em português sem jargão SQL/Python, mantém a mensagem.
  if (!/(sqlite3|operationalerror|traceback|syntaxerror|exception)/i.test(text)) {
    return text
  }
  return 'A estrutura dos dados mudou desde que este card foi salvo e a consulta não pôde ser executada.'
}

/**
 * Calcula altura de grade (`h`) proporcional à quantidade de linhas de uma tabela ou ficha,
 * evitando excesso de espaço em branco quando uma tabela pequena é expandida para largura total.
 */
export function computeTableGridHeight(
  rowCount: number,
  isSingleRecordCard = false,
): number {
  if (isSingleRecordCard) return 11
  if (rowCount <= 0) return 7
  if (rowCount <= 2) return 7
  if (rowCount <= 4) return 8
  if (rowCount <= 7) return 10
  if (rowCount <= 12) return 12
  return 14
}

export interface GridLayoutBox {
  i: string
  x: number
  y: number
  w: number
  h: number
  minW?: number
}

/**
 * Quando um card divide a mesma linha horizontal com outro card imediatamente à direita
 * (fechando 12 colunas), ajusta a largura e a posição X do vizinho automaticamente para não deixar espaço em branco.
 */
export function adjustRowNeighborWidth<T extends GridLayoutBox>(
  items: T[],
  resizedId: string,
  prevW: number,
  nextW: number,
): boolean {
  if (prevW === nextW) return false
  const target = items.find((item) => item.i === resizedId)
  if (!target) return false

  const oldRight = target.x + prevW
  const neighbor = items.find(
    (item) =>
      item.i !== resizedId &&
      item.y === target.y &&
      item.x === oldRight &&
      oldRight + item.w === 12,
  )
  if (!neighbor) return false

  const newNeighborX = target.x + nextW
  const newNeighborW = 12 - newNeighborX
  const minNeighborW = neighbor.minW ?? 4
  if (newNeighborW < minNeighborW) return false

  neighbor.x = newNeighborX
  neighbor.w = newNeighborW
  return true
}
