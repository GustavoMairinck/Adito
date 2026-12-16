import { onBeforeUnmount, ref, watch } from 'vue'
import { call } from '@/common/api/core'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import type {
  PortalBuscaData,
  PortalCatalogKey,
  PortalCatalogoResponse,
  PortalDetailKey,
  PortalDetalheBase,
  PortalResumoData,
} from '../types'

function isAbortError(err: unknown, signal?: AbortSignal): boolean {
  if (signal?.aborted) return true
  if (!err || typeof err !== 'object') return false
  const e = err as { name?: string; code?: string; message?: string }
  return (
    e.name === 'AbortError' ||
    e.name === 'CanceledError' ||
    e.code === 'ERR_CANCELED' ||
    e.message === 'canceled'
  )
}

export function useInicioPortalResumo() {
  const resumo = ref<PortalResumoData | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let ctrl: AbortController | null = null

  async function fetchResumo() {
    ctrl?.abort()
    ctrl = new AbortController()
    const signal = ctrl.signal
    loading.value = true
    error.value = null
    try {
      resumo.value = await call<PortalResumoData>('inicio.portal_resumo', {}, { signal })
    } catch (err) {
      if (!isAbortError(err, signal)) {
        error.value = err instanceof Error ? err.message : 'Não foi possível carregar o resumo do portal.'
      }
    } finally {
      if (!signal.aborted) loading.value = false
    }
  }

  const { dadosReloadSeq } = useAtualizacoes()
  watch(dadosReloadSeq, (seq) => {
    if (seq > 0) void fetchResumo()
  })

  onBeforeUnmount(() => ctrl?.abort())

  return { resumo, loading, error, fetchResumo }
}

export function useInicioBuscaGlobal() {
  const resultado = ref<PortalBuscaData | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let ctrl: AbortController | null = null

  async function buscar(q: string, limit = 5) {
    const term = q.trim()
    ctrl?.abort()
    if (!term) {
      resultado.value = null
      error.value = null
      loading.value = false
      return
    }
    ctrl = new AbortController()
    const signal = ctrl.signal
    loading.value = true
    error.value = null
    try {
      resultado.value = await call<PortalBuscaData>('inicio.buscar', { q: term, limit }, { signal })
    } catch (err) {
      if (!isAbortError(err, signal)) {
        error.value = err instanceof Error ? err.message : 'Erro ao executar a busca.'
      }
    } finally {
      if (!signal.aborted) loading.value = false
    }
  }

  onBeforeUnmount(() => ctrl?.abort())

  return { resultado, loading, error, buscar }
}

export interface CatalogoQueryParams {
  q?: string
  page?: number
  page_size?: number
  ano?: number | null
  grande_area?: string
  filtro1?: string
  filtro2?: string
  filtro3?: string
}

export function useInicioCatalogo() {
  const data = ref<PortalCatalogoResponse | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let ctrl: AbortController | null = null

  async function fetchCatalogo(tipo: PortalCatalogKey, params: CatalogoQueryParams = {}) {
    ctrl?.abort()
    ctrl = new AbortController()
    const signal = ctrl.signal
    loading.value = true
    error.value = null
    try {
      data.value = await call<PortalCatalogoResponse>(
        'inicio.catalogo',
        {
          tipo,
          q: params.q ?? '',
          page: params.page ?? 1,
          page_size: params.page_size ?? 20,
          ano: params.ano ?? null,
          grande_area: params.grande_area ?? '',
          filtro1: params.filtro1 ?? '',
          filtro2: params.filtro2 ?? '',
          filtro3: params.filtro3 ?? '',
        },
        { signal },
      )
    } catch (err) {
      if (!isAbortError(err, signal)) {
        error.value = err instanceof Error ? err.message : 'Não foi possível carregar o catálogo.'
      }
    } finally {
      if (!signal.aborted) loading.value = false
    }
  }

  onBeforeUnmount(() => ctrl?.abort())

  return { data, loading, error, fetchCatalogo }
}

export function useInicioDetalhe() {
  const data = ref<PortalDetalheBase | null>(null)
  const loading = ref(false)
  const notFound = ref(false)
  const error = ref<string | null>(null)
  let ctrl: AbortController | null = null

  async function fetchDetalhe(tipo: PortalDetailKey, id: string) {
    ctrl?.abort()
    ctrl = new AbortController()
    const signal = ctrl.signal
    loading.value = true
    notFound.value = false
    error.value = null
    try {
      data.value = await call<PortalDetalheBase>('inicio.detalhe', { tipo, id }, { signal })
    } catch (err) {
      if (!isAbortError(err, signal)) {
        const status = (err as { response?: { status?: number }; status?: number })?.response?.status
          ?? (err as { status?: number })?.status
        if (status === 404) {
          notFound.value = true
          data.value = null
        } else {
          error.value = err instanceof Error ? err.message : 'Não foi possível carregar os detalhes.'
        }
      }
    } finally {
      if (!signal.aborted) loading.value = false
    }
  }

  onBeforeUnmount(() => ctrl?.abort())

  return { data, loading, notFound, error, fetchDetalhe }
}
