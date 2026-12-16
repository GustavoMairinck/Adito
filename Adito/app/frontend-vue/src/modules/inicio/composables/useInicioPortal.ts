import { onBeforeUnmount, ref } from 'vue'
import { call } from '@/common/api/core'
import type {
  PortalCatalogKey,
  PortalCatalogoResponse,
  PortalDetailKey,
  PortalDetalheBase,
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
