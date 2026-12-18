import { describe, expect, it } from 'vitest'
import {
  adjustRowNeighborWidth,
  buildWidgetLimitOptions,
  buildWidgetTypeOptions,
  computeHorizontalYAxisLayout,
  computeTableGridHeight,
  computeVerticalXAxisLayout,
  friendlyWidgetErrorMessage,
  gridRowHeightForFontScale,
  shouldGroupPieOthers,
  wrapAxisLabel,
} from '@/modules/dashboard/utils/chartLayout'

describe('modules/dashboard/utils/chartLayout', () => {
  it('escala rowHeight da grade proporcionalmente à escala de fonte', () => {
    expect(gridRowHeightForFontScale('muito-pequeno')).toBeLessThan(gridRowHeightForFontScale('pequeno'))
    expect(gridRowHeightForFontScale('pequeno')).toBeLessThan(gridRowHeightForFontScale('padrao'))
    expect(gridRowHeightForFontScale('padrao')).toBeLessThan(gridRowHeightForFontScale('grande'))
    expect(gridRowHeightForFontScale('grande')).toBeLessThan(gridRowHeightForFontScale('muito-grande'))
  })

  it('wrapAxisLabel preserva 100% do texto sem reticências', () => {
    expect(wrapAxisLabel('Engenharias', 16)).toBe('Engenharias')
    const wrapped = wrapAxisLabel('Ciências Exatas e da Terra', 16)
    expect(Array.isArray(wrapped)).toBe(true)
    expect((wrapped as string[]).join(' ')).toBe('Ciências Exatas e da Terra')
    expect(JSON.stringify(wrapped)).not.toContain('...')
  })

  it('computeVerticalXAxisLayout adapta entre 1 linha, múltiplas linhas e rotação suave sem cortar', () => {
    const years = computeVerticalXAxisLayout(['2021', '2022', '2023', '2024'], 520, 1.06)
    expect(years.rotate).toBe(0)
    expect(years.rotateAlways).toBe(false)
    expect(years.formattedCategories).toEqual(['2021', '2022', '2023', '2024'])

    const longFew = computeVerticalXAxisLayout(
      ['Ciências Exatas e da Terra', 'Ciências Sociais Aplicadas', 'Engenharias', 'Ciências Humanas'],
      520,
      1.06,
    )
    expect(longFew.rotate).toBe(0)
    expect(Array.isArray(longFew.formattedCategories[0])).toBe(true)

    const denseMany = computeVerticalXAxisLayout(
      Array.from({ length: 14 }, (_, i) => `Departamento Acadêmico ${i + 1}`),
      460,
      1.18,
    )
    expect(denseMany.rotate).toBe(-35)
    expect(denseMany.rotateAlways).toBe(true)
    expect(denseMany.maxHeight).toBeGreaterThan(80)
  })

  it('computeHorizontalYAxisLayout calcula maxWidth proporcional à largura e escala de fonte sem truncar', () => {
    const compact = computeHorizontalYAxisLayout(['Ciências Exatas e da Terra', 'Engenharias'], 420, 1)
    const largeFont = computeHorizontalYAxisLayout(['Ciências Exatas e da Terra', 'Engenharias'], 680, 1.3)
    expect(compact.maxWidth).toBeGreaterThanOrEqual(110)
    expect(compact.maxWidth).toBeLessThanOrEqual(Math.round(420 * 0.44))
    expect(largeFont.maxWidth).toBeGreaterThan(compact.maxWidth)
    const reconstructed = Array.isArray(compact.formattedCategories[0])
      ? compact.formattedCategories[0].join(' ')
      : compact.formattedCategories[0]
    expect(reconstructed).toBe('Ciências Exatas e da Terra')
  })

  it('shouldGroupPieOthers só agrupa com >= 7 categorias não temporais e >= 2 fatias pequenas', () => {
    const small6 = [100, 80, 50, 2, 1, 1].map((total) => ({ total }))
    expect(shouldGroupPieOthers(small6, false)).toBe(false)

    const valid7 = [100, 80, 50, 40, 20, 2, 1].map((total) => ({ total }))
    expect(shouldGroupPieOthers(valid7, false)).toBe(true)
    expect(shouldGroupPieOthers(valid7, true)).toBe(false)
  })

  it('buildWidgetLimitOptions oculta opções Top N inúteis quando há poucos registros', () => {
    expect(buildWidgetLimitOptions(4, 0)).toEqual([{ value: 0, label: 'Todas (4)' }])
    expect(buildWidgetLimitOptions(12, 0)).toEqual([
      { value: 0, label: 'Todas (12)' },
      { value: 5, label: 'Top 5' },
      { value: 10, label: 'Top 10' },
    ])
    // Mantém limite já salvo mesmo se a base reduziu depois
    expect(buildWidgetLimitOptions(4, 10)).toEqual([
      { value: 0, label: 'Todas (4)' },
      { value: 10, label: 'Top 10' },
    ])
  })

  it('buildWidgetTypeOptions desabilita Pizza com motivo quando há múltiplas séries/negativos', () => {
    const withPie = buildWidgetTypeOptions(true)
    expect(withPie.find((o) => o.value === 'pie')?.disabled).toBe(false)

    const withoutPie = buildWidgetTypeOptions(false)
    const pieOpt = withoutPie.find((o) => o.value === 'pie')
    expect(pieOpt?.disabled).toBe(true)
    expect(pieOpt?.label).toBe('Pizza')
    expect(pieOpt?.title).toContain('única série')
  })

  it('friendlyWidgetErrorMessage traduz erros técnicos SQLite para mensagens amigáveis', () => {
    expect(friendlyWidgetErrorMessage('sqlite3.OperationalError: no such column: foo')).toContain('campo usado')
    expect(friendlyWidgetErrorMessage('sqlite3.OperationalError: no such table: bar')).toContain('tabela usada')
    expect(friendlyWidgetErrorMessage('sqlite3.OperationalError: near "SELECT": syntax error')).toContain('formato incompatível')
    expect(friendlyWidgetErrorMessage('Mensagem amigável já traduzida.')).toBe('Mensagem amigável já traduzida.')
  })

  it('computeTableGridHeight mantém tabelas pequenas compactas mesmo quando expandidas', () => {
    expect(computeTableGridHeight(2, false)).toBe(7)
    expect(computeTableGridHeight(4, false)).toBe(8)
    expect(computeTableGridHeight(20, false)).toBe(14)
    expect(computeTableGridHeight(1, true)).toBe(11)
  })

  it('adjustRowNeighborWidth ajusta card vizinho na mesma linha para evitar espaço em branco', () => {
    const items = [
      { i: 'a', x: 0, y: 0, w: 8, h: 12, minW: 4 },
      { i: 'b', x: 6, y: 0, w: 6, h: 12, minW: 4 },
    ]
    const adjusted = adjustRowNeighborWidth(items, 'a', 6, 8)
    expect(adjusted).toBe(true)
    expect(items[1].x).toBe(8)
    expect(items[1].w).toBe(4)

    // Respeita minW do vizinho quando não cabe reduzir mais
    const tight = [
      { i: 'a', x: 0, y: 0, w: 10, h: 12, minW: 4 },
      { i: 'b', x: 6, y: 0, w: 6, h: 12, minW: 4 },
    ]
    expect(adjustRowNeighborWidth(tight, 'a', 6, 10)).toBe(false)
    expect(tight[1].w).toBe(6)
  })
})
