import { columnLabel } from '@/common/utils/friendlyNames'

export { columnLabel }

/**
 * Nomes para quem não lê o nome técnico das views e colunas. Ficam só na tela: o `views.json`
 * e o SQL continuam com os nomes técnicos.
 */
export const VIEW_NAMES: Record<string, string> = {
  vfact_extensao_acao_resolved: 'Ações',
  vfact_extensao_participacao_resolved: 'Público Atendido',
  vfact_extensao_equipe_execucao_resolved: 'Equipe de Execução',
  vfact_projeto_pesquisa_resolved: 'Projetos de Pesquisa',
  vfact_orientacao_bolsa_resolved: 'Bolsas e Orientações',
  vfact_producao_cientifica_resolved: 'Produção Científica',
  vfact_pesquisador_curriculo_resolved: 'Currículos de Pesquisadores',
  vfact_grupo_pesquisa_membro_resolved: 'Grupos de Pesquisa'
}

/**
 * O ID que "Quantidade de …" conta sem repetir, o nome do que ele conta e o que cada linha da
 * view representa.
 */
export const COUNT_FIELDS: Record<string, { column: string; label: string; row: string }> = {
  vfact_extensao_acao_resolved: { column: 'id_acao', label: 'ações', row: 'uma ação' },
  vfact_extensao_participacao_resolved: { column: 'id_participacao', label: 'participações', row: 'uma inscrição de pessoa numa atividade' },
  vfact_extensao_equipe_execucao_resolved: { column: 'id_membro_equipe', label: 'membros de equipe', row: 'uma pessoa na equipe de uma atividade' },
  vfact_projeto_pesquisa_resolved: { column: 'id_projeto', label: 'projetos', row: 'um projeto de pesquisa' },
  vfact_orientacao_bolsa_resolved: { column: 'id_orientacao', label: 'bolsas e orientações', row: 'uma bolsa ou orientação' },
  // Uma linha por autoria: a quantidade de produções conta cada `id_producao` uma vez.
  vfact_producao_cientifica_resolved: { column: 'id_producao', label: 'produções', row: 'um autor de uma produção' },
  vfact_pesquisador_curriculo_resolved: { column: 'id_pessoa_pesquisador', label: 'pesquisadores', row: 'um pesquisador com currículo Lattes' },
  vfact_grupo_pesquisa_membro_resolved: { column: 'id_grupo_pesquisa', label: 'grupos de pesquisa', row: 'um membro de um grupo de pesquisa' }
}

export const viewLabel = (name: string, fallback?: string) => VIEW_NAMES[name] ?? fallback ?? name

/** Troca nomes técnicos de views e colunas citados numa mensagem do núcleo pelos nomes da tela. */
export function friendlyMessage(message: string): string {
  return message
    .replace(/\b(v\w+_resolved)\b/g, (match: string) => VIEW_NAMES[match] ?? match)
    .replace(/"([a-z0-9_]+)"/g, (_match: string, column: string) => `"${columnLabel(column)}"`)
}
