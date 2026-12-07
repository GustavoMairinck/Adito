export type InicioTabKey = 'visao-geral' | 'pesquisa' | 'extensao'

export type InicioPesquisaEntidade = 'projetos' | 'bolsas' | 'producoes' | 'pesquisadores' | 'grupos'
export type InicioExtensaoEntidade = 'acoes' | 'fomento' | 'pendencias' | 'sem_participacao' | 'extensionistas'
export type InicioListaEntidade = InicioPesquisaEntidade | InicioExtensaoEntidade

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
    obras_unicas: number
    pesquisadores_lattes: number
    grupos_certificados: number
  }
  evolucao_anual: Array<{
    ano: number
    projetos_pesquisa: number
    acoes_extensao: number
    orientacoes_bolsas: number
    obras_unicas: number
  }>
  grandes_areas: Array<{
    grande_area: string
    projetos_pesquisa: number
    acoes_extensao: number
    total: number
  }>
  avisos: string[]
}

export interface InicioPesquisaData {
  kpis: {
    total_projetos: number
    projetos_completos: number
    projetos_inferidos: number
    projetos_aprovados: number
    total_orientacoes: number
    bolsistas_distintos: number
    voluntarios_distintos: number
    investimento_estimado: number
    obras_unicas: number
    artigos_periodico: number
    softwares_patentes: number
    autores_distintos: number
    pesquisadores_lattes: number
    bolsistas_produtividade: number
    grupos_certificados: number
    membros_ativos_grupos: number
    lideres_grupos: number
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
  projetos_por_natureza: Array<{
    natureza: string
    total: number
  }>
  projetos_por_parecer: Array<{
    parecer: string
    total: number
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
    acoes_fomento_externo: number
    pendencias_relatorio: number
    acoes_sem_participacao: number
  }
  evolucao_anual: Array<{
    ano: number
    acoes: number
    participacoes: number
    publico_distinto: number
  }>
  acoes_por_tipo: Array<{
    tipo_acao: string
    total: number
  }>
  acoes_por_natureza: Array<{
    natureza: string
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
  fomento_externo: Array<{
    orgao_fomento: string
    total_acoes: number
  }>
  avisos: string[]
}

export interface InicioListaColumn {
  key: string
  label: string
}

export interface InicioListaData {
  entidade: InicioListaEntidade
  columns: InicioListaColumn[]
  field_formats: Record<string, string>
  rows: Record<string, unknown>[]
  total: number
  page: number
  page_size: number
  truncated: boolean
  export_limit: number
}

export interface InicioChatSuggestion {
  label: string
  query: string
}
