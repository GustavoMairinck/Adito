export type InicioTabKey = 'visao-geral' | 'pesquisa' | 'extensao'

export interface InicioFiltrosDisponiveis {
  campi: string[]
  campus_padrao: string
  anos: number[]
  pesquisa: {
    grandes_areas: string[]
    naturezas_projeto: string[]
    programas_fomento: string[]
  }
  extensao: {
    grandes_areas: string[]
    naturezas: string[]
    tipos_acao: string[]
  }
}

export interface InicioFiltersState {
  campus: string
  ano: number | null
  pesquisaGrandeArea: string
  naturezaProjeto: string
  programaFomento: string
  extensaoGrandeArea: string
  naturezaExtensao: string
  tipoAcao: string
}

export interface InicioVisaoGeralData {
  kpis: {
    projetos_pesquisa: number
    acoes_extensao: number
    publico_atendido: number
    orientacoes_bolsas: number
    investimento_estimado: number
  }
  anos_minimos?: {
    projetos_pesquisa: number | null
    acoes_extensao: number | null
    orientacoes_bolsas: number | null
    publico_atendido: number | null
  }
  evolucao_anual: Array<{
    ano: number
    projetos_pesquisa: number
    acoes_extensao: number
    orientacoes_bolsas: number
    publico_atendido: number
  }>
  avisos: string[]
}

export interface InicioPesquisaData {
  kpis: {
    total_projetos: number
    projetos_aprovados: number
    total_orientacoes: number
    bolsistas_distintos: number
    voluntarios_distintos: number
    obras_unicas: number
    artigos_periodico: number
    softwares_patentes: number
    grupos_certificados: number
    membros_ativos_grupos: number
    lideres_grupos: number
  }
  anos_minimos?: {
    projetos: number | null
    orientacoes: number | null
    producao: number | null
  }
  evolucao_anual: Array<{
    ano: number
    projetos: number
    orientacoes: number
    obras_unicas: number
  }>
  bolsas_por_programa: Array<{
    programa: string
    bolsistas: number
    voluntarios: number
    total_orientacoes: number
    investimento_estimado: number
  }>
  producoes_por_tipo: Array<{
    tipo: string
    obras_unicas: number
  }>
  avisos: string[]
}

export interface InicioExtensaoData {
  kpis: {
    total_acoes: number
    acoes_extensao: number
    total_participacoes: number
    publico_distinto: number
    total_certificados: number
    carga_horaria_total: number
    extensionistas_distintos: number
  }
  anos_minimos?: {
    acoes: number | null
    participacoes: number | null
    equipe: number | null
  }
  evolucao_anual: Array<{
    ano: number
    acoes: number
  }>
  acoes_por_tipo: Array<{
    tipo_acao: string
    total: number
  }>
  acoes_por_area: Array<{
    grande_area: string
    total: number
  }>
  equipe_por_vinculo: Array<{
    vinculo: string
    vinculos: number
    pessoas_distintas: number
  }>
  avisos: string[]
}

export interface InicioChatSuggestion {
  label: string
  query: string
}

export type PortalCatalogKey =
  | 'pesquisadores'
  | 'estudantes'
  | 'grupos'
  | 'projetos'
  | 'bolsas'
  | 'producoes'
  | 'areas'
  | 'extensao'
  | 'ext_extensionistas'
  | 'ext_temas'
  | 'ext_comunidade'
  | 'ext_fomento'
  | 'ext_pendencias'

export type PortalDetailKey =
  | 'pesquisador'
  | 'estudante'
  | 'grupo'
  | 'projeto'
  | 'bolsa'
  | 'producao'
  | 'area'
  | 'extensao'
  | 'extensionista'
  | 'tema_extensao'

export interface PortalResumoData {
  campus: string
  ano_limite: number
  contadores: Record<string, number>
}

export interface PortalBuscaItem {
  id: string
  titulo: string
  subtitulo: string
  meta: string
  route: string
}

export interface PortalBuscaGrupo {
  key: PortalCatalogKey
  label: string
  route: string
  total: number
  items: PortalBuscaItem[]
}

export interface PortalBuscaData {
  query: string
  total: number
  grupos: PortalBuscaGrupo[]
}

export interface PortalCatalogoKpi {
  key: string
  title: string
  value: number
  subtitle?: string
  format?: 'int' | 'currency' | 'hours' | 'percent'
}

export interface PortalCatalogoChart {
  id: string
  title: string
  subtitle?: string
  default_type: 'bar' | 'horizontal_bar' | 'line' | 'area' | 'pie'
  categories: string[]
  series: Array<{ name: string; data: Array<number | null> }>
}

export interface PortalCatalogoResponse<T = Record<string, unknown>> {
  tipo: PortalCatalogKey
  total: number
  page: number
  page_size: number
  total_pages: number
  filtros_disponiveis: Record<string, Array<string | number>>
  items: T[]
  kpis?: PortalCatalogoKpi[]
  graficos?: PortalCatalogoChart[]
}

export interface PortalDetalheBase {
  tipo: PortalDetailKey
  id?: string
  [key: string]: unknown
}
