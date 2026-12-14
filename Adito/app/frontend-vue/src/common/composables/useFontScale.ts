import { computed, readonly, ref } from 'vue'

export type FontScale = 'muito-pequeno' | 'pequeno' | 'padrao' | 'grande' | 'muito-grande'

export interface FontScaleOption {
  value: FontScale
  label: string
  shortLabel: string
  hint: string
  scaleLabel: string
}

export const FONT_SCALE_STORAGE_KEY = 'adito_font_scale'

export const FONT_SCALE_OPTIONS: readonly FontScaleOption[] = [
  {
    value: 'muito-pequeno',
    label: 'Muito pequeno',
    shortLabel: 'Muito peq.',
    hint: 'Máxima densidade de dados',
    scaleLabel: '90%',
  },
  {
    value: 'pequeno',
    label: 'Pequeno',
    shortLabel: 'Pequeno',
    hint: 'Compacto (tamanho original)',
    scaleLabel: '100%',
  },
  {
    value: 'padrao',
    label: 'Médio (Padrão)',
    shortLabel: 'Médio',
    hint: 'Leitura confortável (recomendado)',
    scaleLabel: '108%',
  },
  {
    value: 'grande',
    label: 'Grande',
    shortLabel: 'Grande',
    hint: 'Conforto extra de leitura',
    scaleLabel: '118%',
  },
  {
    value: 'muito-grande',
    label: 'Muito grande',
    shortLabel: 'Muito grd.',
    hint: 'Alta legibilidade / projetor',
    scaleLabel: '130%',
  },
]

const SCALE_VALUES: readonly FontScale[] = FONT_SCALE_OPTIONS.map((o) => o.value)
const VALID_SCALES = new Set<FontScale>(SCALE_VALUES)

const fontScaleRef = ref<FontScale>('padrao')

function isValidFontScale(value: unknown): value is FontScale {
  return typeof value === 'string' && VALID_SCALES.has(value as FontScale)
}

/** Aplica o atributo `data-font-scale` no elemento raiz (`<html>`) para acionar os tokens `--text-*`. */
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

/** Avança ou recua um degrau na escala de tamanho de fonte sem ultrapassar os limites. */
export function stepFontScale(delta: -1 | 1): void {
  const currentIdx = SCALE_VALUES.indexOf(fontScaleRef.value)
  const safeIdx = currentIdx === -1 ? 2 : currentIdx
  const nextIdx = Math.min(SCALE_VALUES.length - 1, Math.max(0, safeIdx + delta))
  setFontScale(SCALE_VALUES[nextIdx])
}

/** Restaura o tamanho de fonte para o padrão recomendado (`padrao`). */
export function resetFontScale(): void {
  setFontScale('padrao')
}

/** Estado reativo e ações do seletor global de tamanho de fonte. */
export function useFontScale() {
  const currentIndex = computed(() => {
    const idx = SCALE_VALUES.indexOf(fontScaleRef.value)
    return idx === -1 ? 2 : idx
  })
  const currentOption = computed(() => FONT_SCALE_OPTIONS[currentIndex.value])
  const canDecrease = computed(() => currentIndex.value > 0)
  const canIncrease = computed(() => currentIndex.value < SCALE_VALUES.length - 1)

  return {
    fontScale: readonly(fontScaleRef),
    currentOption,
    canDecrease,
    canIncrease,
    setFontScale,
    stepFontScale,
    resetFontScale,
    options: FONT_SCALE_OPTIONS,
  }
}
