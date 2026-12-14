import { readonly, ref } from 'vue'

export type FontScale = 'padrao' | 'grande' | 'muito-grande'

export interface FontScaleOption {
  value: FontScale
  label: string
  hint: string
}

export const FONT_SCALE_STORAGE_KEY = 'adito_font_scale'

export const FONT_SCALE_OPTIONS: readonly FontScaleOption[] = [
  { value: 'padrao', label: 'Padrão', hint: 'Confortável (recomendado)' },
  { value: 'grande', label: 'Grande', hint: '+10% maior' },
  { value: 'muito-grande', label: 'Muito grande', hint: '+20% maior' },
]

const VALID_SCALES = new Set<FontScale>(['padrao', 'grande', 'muito-grande'])

const fontScaleRef = ref<FontScale>('padrao')

function isValidFontScale(value: unknown): value is FontScale {
  return typeof value === 'string' && VALID_SCALES.has(value as FontScale)
}

/** Aplica o atributo `data-font-scale` no elemento raiz (`<html>`) para acionar a escala CSS. */
export function applyFontScale(scale: FontScale): void {
  if (typeof document === 'undefined') return
  document.documentElement.dataset.fontScale = scale
}

/** Lê a preferência salva no `localStorage` e aplica imediatamente no `<html>`. */
export function initializeFontScale(): FontScale {
  let resolved: FontScale = 'padrao'
  try {
    if (typeof localStorage !== 'undefined') {
      const saved = localStorage.getItem(FONT_SCALE_STORAGE_KEY)
      if (isValidFontScale(saved)) {
        resolved = saved
      }
    }
  } catch {
    // Ignora falha de acesso ao storage (ex.: ambiente restrito) mantendo o padrão.
  }
  fontScaleRef.value = resolved
  applyFontScale(resolved)
  return resolved
}

/** Atualiza, aplica imediatamente e persiste a escala tipográfica escolhida pelo usuário. */
export function setFontScale(scale: FontScale): void {
  const next: FontScale = isValidFontScale(scale) ? scale : 'padrao'
  fontScaleRef.value = next
  applyFontScale(next)
  try {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(FONT_SCALE_STORAGE_KEY, next)
    }
  } catch {
    // Mantém a preferência em memória mesmo se o storage estiver indisponível.
  }
}

/** Estado reativo e ações do seletor global de tamanho de fonte. */
export function useFontScale() {
  return {
    fontScale: readonly(fontScaleRef),
    setFontScale,
    options: FONT_SCALE_OPTIONS,
  }
}
