import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import {
  FONT_SCALE_STORAGE_KEY,
  initializeFontScale,
  setFontScale,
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

  it('usa escala padrao por omissão e aplica no elemento raiz', () => {
    const { fontScale, options } = useFontScale()
    expect(fontScale.value).toBe('padrao')
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
    expect(options.map((o) => o.value)).toEqual(['padrao', 'grande', 'muito-grande'])
  })

  it('atualiza data-font-scale imediatamente e persiste no localStorage', () => {
    const { fontScale } = useFontScale()

    setFontScale('grande')
    expect(fontScale.value).toBe('grande')
    expect(document.documentElement.dataset.fontScale).toBe('grande')
    expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe('grande')

    setFontScale('muito-grande')
    expect(fontScale.value).toBe('muito-grande')
    expect(document.documentElement.dataset.fontScale).toBe('muito-grande')
    expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe('muito-grande')
  })

  it('restaura preferência válida no initializeFontScale e ignora valores inválidos', () => {
    localStorage.setItem(FONT_SCALE_STORAGE_KEY, 'muito-grande')
    expect(initializeFontScale()).toBe('muito-grande')
    expect(document.documentElement.dataset.fontScale).toBe('muito-grande')

    localStorage.setItem(FONT_SCALE_STORAGE_KEY, 'gigante-invalido')
    expect(initializeFontScale()).toBe('padrao')
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
  })
})
