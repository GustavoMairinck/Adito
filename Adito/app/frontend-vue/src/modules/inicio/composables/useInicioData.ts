import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { call } from '@/common/api/core'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import type {
  InicioExtensaoData,
  InicioFiltersState,
  InicioFiltrosDisponiveis,
  InicioPesquisaData,
  InicioTabKey,
  InicioVisaoGeralData,
} from '../types'

const DEFAULT_CAMPUS = 'Serra'

export function parseInicioTab(raw: unknown): InicioTabKey {
  if (raw === 'pesquisa' || raw === 'extensao' || raw === 'visao-geral') return raw
  return 'visao-geral'
}

export function useInicioData(initialTab: InicioTabKey = 'visao-geral') {
  const activeTab = ref<InicioTabKey>(initialTab)
  const filtrosDisponiveis = ref<InicioFiltrosDisponiveis>({
    campi: [DEFAULT_CAMPUS],
    campus_padrao: DEFAULT_CAMPUS,
    anos: [],
    pesquisa: { grandes_areas: [], naturezas_projeto: [], programas_fomento: [] },
    extensao: { grandes_areas: [], naturezas: [], tipos_acao: [] },
  })

  const filters = reactive<InicioFiltersState>({
    campus: DEFAULT_CAMPUS,
    ano: null,
    pesquisaGrandeArea: '',
    naturezaProjeto: '',
    programaFomento: '',
    extensaoGrandeArea: '',
    naturezaExtensao: '',
    tipoAcao: '',
  })

  const visaoGeral = ref<InicioVisaoGeralData | null>(null)
  const pesquisa = ref<InicioPesquisaData | null>(null)
  const extensao = ref<InicioExtensaoData | null>(null)

  const loadingFiltros = ref(false)
  const loadingTab = ref(false)
  const errorTab = ref<string | null>(null)

  let tabAbortController: AbortController | null = null
  let filtrosAbortController: AbortController | null = null

  const hasCustomFilters = computed(() => {
    if (filters.ano !== null) return true
    if (activeTab.value === 'pesquisa') {
      return Boolean(filters.pesquisaGrandeArea || filters.naturezaProjeto || filters.programaFomento)
    }
    if (activeTab.value === 'extensao') {
      return Boolean(filters.extensaoGrandeArea || filters.naturezaExtensao || filters.tipoAcao)
    }
    return false
  })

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

  async function fetchFiltros() {
    filtrosAbortController?.abort()
    filtrosAbortController = new AbortController()
    loadingFiltros.value = true
    try {
      const data = await call<InicioFiltrosDisponiveis>('inicio.filtros', {}, { signal: filtrosAbortController.signal })
      if (data) {
        filtrosDisponiveis.value = data
      }
    } catch (err) {
      if (!isAbortError(err, filtrosAbortController.signal)) {
        // Mantém fallback seguro caso filtros falhem; erro principal aparece no carregamento da aba.
      }
    } finally {
      loadingFiltros.value = false
    }
  }

  async function fetchActiveTab() {
    tabAbortController?.abort()
    tabAbortController = new AbortController()
    const signal = tabAbortController.signal
    loadingTab.value = true
    errorTab.value = null

    try {
      const baseParams = {
        campus: filters.campus,
        ano: filters.ano,
      }
      if (activeTab.value === 'visao-geral') {
        visaoGeral.value = await call<InicioVisaoGeralData>('inicio.visao_geral', baseParams, { signal })
      } else if (activeTab.value === 'pesquisa') {
        pesquisa.value = await call<InicioPesquisaData>(
          'inicio.pesquisa',
          {
            ...baseParams,
            grande_area: filters.pesquisaGrandeArea,
            natureza_projeto: filters.naturezaProjeto,
            programa_fomento: filters.programaFomento,
          },
          { signal },
        )
      } else {
        extensao.value = await call<InicioExtensaoData>(
          'inicio.extensao',
          {
            ...baseParams,
            grande_area: filters.extensaoGrandeArea,
            natureza: filters.naturezaExtensao,
            tipo_acao: filters.tipoAcao,
          },
          { signal },
        )
      }
    } catch (err) {
      if (!isAbortError(err, signal)) {
        errorTab.value = err instanceof Error ? err.message : 'Não foi possível carregar os indicadores.'
      }
    } finally {
      if (!signal.aborted) {
        loadingTab.value = false
      }
    }
  }

  async function init() {
    await Promise.all([fetchFiltros(), fetchActiveTab()])
  }

  function resetFilters() {
    filters.campus = DEFAULT_CAMPUS
    filters.ano = null
    filters.pesquisaGrandeArea = ''
    filters.naturezaProjeto = ''
    filters.programaFomento = ''
    filters.extensaoGrandeArea = ''
    filters.naturezaExtensao = ''
    filters.tipoAcao = ''
  }

  const { dadosReloadSeq } = useAtualizacoes()
  watch(dadosReloadSeq, (seq) => {
    if (seq > 0) {
      void init()
    }
  })

  onBeforeUnmount(() => {
    tabAbortController?.abort()
    filtrosAbortController?.abort()
  })

  return {
    activeTab,
    filtrosDisponiveis,
    filters,
    visaoGeral,
    pesquisa,
    extensao,
    loadingFiltros,
    loadingTab,
    errorTab,
    hasCustomFilters,
    init,
    fetchFiltros,
    fetchActiveTab,
    resetFilters,
  }
}
