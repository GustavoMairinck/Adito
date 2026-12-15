import { computed, readonly, ref } from 'vue'

export type FontScale = 'muito-pequeno' | 'pequeno' | 'padrao' | 'grande' | 'muito-grande'

export interface FontScaleOption {
  value: FontScale
  label: string
  hint: string
  scaleLabel: string
  /** Tamanho visual fixo do ícone "Aa" no botão para demonstrar a progressão entre níveis. */
  previewSizePx: number
}

export const FONT_SCALE_STORAGE_KEY = 'adito_font_scale'

export const FONT_SCALE_OPTIONS: readonly FontScaleOption[] = [
  {
    value: 'muito-pequeno',
    label: 'Muito pequeno',
    hint: 'Máxima densidade de dados',
    scaleLabel: '85%',
    previewSizePx: 13,
  },
  {
    value: 'pequeno',
    label: 'Pequeno',
    hint: 'Compacto (tamanho original)',
    scaleLabel: '100%',
    previewSizePx: 16,
  },
  {
    value: 'padrao',
    label: 'Médio',
    hint: 'Padrão confortável (recomendado)',
    scaleLabel: '108%',
    previewSizePx: 19,
  },
  {
    value: 'grande',
    label: 'Grande',
    hint: 'Leitura ampliada e confortável',
    scaleLabel: '130%',
    previewSizePx: 23,
  },
  {
    value: 'muito-grande',
    label: 'Muito grande',
    hint: 'Máxima legibilidade / projetor',
    scaleLabel: '155%',
    previewSizePx: 27,
  },
]

const SCALE_VALUES: readonly FontScale[] = FONT_SCALE_OPTIONS.map((o) => o.value)
const VALID_SCALES = new Set<FontScale>(SCALE_VALUES)

/** Fator suavizado para textos dentro de gráficos SVG (ApexCharts), evitando cortes e colisões. */
export const CHART_FONT_SCALE: Record<FontScale, number> = {
  'muito-pequeno': 0.9,
  pequeno: 1,
  padrao: 1.06,
  grande: 1.18,
  'muito-grande': 1.3,
}

const fontScaleRef = ref<FontScale>('padrao')

function isValidFontScale(value: unknown): value is FontScale {
  return typeof value === 'string' && VALID_SCALES.has(value as FontScale)
}

/**
 * Aplica o atributo `data-font-scale` no `<html>` suspendendo transições CSS por 1 frame
 * para que toda a interface repinte atomicamente sem piscadas nem tremida visual.
 */
export function applyFontScale(scale: FontScale, suppressTransition = false): void {
  if (typeof document === 'undefined') return
  const root = document.documentElement

  if (suppressTransition) {
    root.dataset.fontScaling = 'true'
    root.dataset.fontScale = scale
    // Força o recálculo síncrono de estilo antes de reabilitar transições no próximo frame.
    void root.offsetHeight
    if (typeof window !== 'undefined' && typeof window.requestAnimationFrame === 'function') {
      window.requestAnimationFrame(() => {
        delete root.dataset.fontScaling
      })
    } else {
      delete root.dataset.fontScaling
    }
    return
  }

  root.dataset.fontScale = scale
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
  applyFontScale(resolved, false)
  return resolved
}

/** Atualiza, aplica imediatamente sem piscada e persiste a escala tipográfica escolhida. */
export function setFontScale(scale: FontScale): void {
  const next: FontScale = isValidFontScale(scale) ? scale : 'padrao'
  const changed = fontScaleRef.value !== next
  fontScaleRef.value = next
  applyFontScale(next, changed)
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

/** Calcula tamanho em px para textos de gráficos ApexCharts conforme a escala ativa. */
export function scaleChartPx(basePx: number, scale: FontScale = fontScaleRef.value): string {
  const factor = CHART_FONT_SCALE[scale] ?? 1
  const scaled = Math.round(basePx * factor * 10) / 10
  return `${scaled}px`
}

/** Estado reativo e ações do seletor global de tamanho de fonte. */
export function useFontScale() {
  const currentIndex = computed(() => {
    const idx = SCALE_VALUES.indexOf(fontScaleRef.value)
    return idx === -1 ? 2 : idx
  })
  const currentOption = computed(() => FONT_SCALE_OPTIONS[currentIndex.value])
  const chartFontScale = computed(() => CHART_FONT_SCALE[fontScaleRef.value] ?? 1)
  const canDecrease = computed(() => currentIndex.value > 0)
  const canIncrease = computed(() => currentIndex.value < SCALE_VALUES.length - 1)

  return {
    fontScale: readonly(fontScaleRef),
    currentOption,
    chartFontScale,
    scaleChartPx,
    canDecrease,
    canIncrease,
    setFontScale,
    stepFontScale,
    resetFontScale,
    options: FONT_SCALE_OPTIONS,
  }
}
