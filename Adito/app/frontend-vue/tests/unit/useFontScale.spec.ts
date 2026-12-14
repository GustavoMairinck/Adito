import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import {
  FONT_SCALE_STORAGE_KEY,
  initializeFontScale,
  resetFontScale,
  setFontScale,
  stepFontScale,
  useFontScale,
} from '@/common/composables/useFontScale'

describe('common/composables/useFontScale', () => {
  beforeEach(() => {
    localStorage.clear()
    delete document.documentElement.dataset.fontScale
    initializeFontScale()
  })

  afterEach(() => {
    localStorage.clear()
    delete document.documentElement.dataset.fontScale
    initializeFontScale()
  })

  it('usa escala padrao por omissão e expõe os 5 níveis ordenados', () => {
    const { fontScale, currentOption, canDecrease, canIncrease, options } = useFontScale()
    expect(fontScale.value).toBe('padrao')
    expect(currentOption.value.label).toBe('Médio (Padrão)')
    expect(canDecrease.value).toBe(true)
    expect(canIncrease.value).toBe(true)
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
    expect(options.map((o) => o.value)).toEqual([
      'muito-pequeno',
      'pequeno',
      'padrao',
      'grande',
      'muito-grande',
    ])
  })

  it('atualiza data-font-scale imediatamente e persiste todos os 5 níveis no localStorage', () => {
    const { fontScale } = useFontScale()

    for (const scale of ['muito-pequeno', 'pequeno', 'padrao', 'grande', 'muito-grande'] as const) {
      setFontScale(scale)
      expect(fontScale.value).toBe(scale)
      expect(document.documentElement.dataset.fontScale).toBe(scale)
      expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe(scale)
    }
  })

  it('avança, recua respeitando limites e restaura para o padrão', () => {
    const { fontScale, canDecrease, canIncrease } = useFontScale()

    stepFontScale(-1)
    expect(fontScale.value).toBe('pequeno')
    stepFontScale(-1)
    expect(fontScale.value).toBe('muito-pequeno')
    expect(canDecrease.value).toBe(false)
    stepFontScale(-1)
    expect(fontScale.value).toBe('muito-pequeno')

    stepFontScale(1)
    stepFontScale(1)
    stepFontScale(1)
    stepFontScale(1)
    expect(fontScale.value).toBe('muito-grande')
    expect(canIncrease.value).toBe(false)
    stepFontScale(1)
    expect(fontScale.value).toBe('muito-grande')

    resetFontScale()
    expect(fontScale.value).toBe('padrao')
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
  })

  it('restaura preferência válida no initializeFontScale e ignora valores inválidos', () => {
    localStorage.setItem(FONT_SCALE_STORAGE_KEY, 'pequeno')
    expect(initializeFontScale()).toBe('pequeno')
    expect(document.documentElement.dataset.fontScale).toBe('pequeno')

    localStorage.setItem(FONT_SCALE_STORAGE_KEY, 'gigante-invalido')
    expect(initializeFontScale()).toBe('padrao')
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
  })
})
