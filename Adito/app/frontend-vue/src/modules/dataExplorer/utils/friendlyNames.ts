/**
 * Nomes para quem não lê o nome técnico das views e colunas. Ficam só na tela: o `views.json`
 * e o SQL continuam com os nomes técnicos.
 */
export const VIEW_NAMES: Record<string, string> = {
  vfact_extensao_acao_resolved: 'Ações de Extensão',
  vfact_extensao_participacao_resolved: 'Participações em Extensão',
  vfact_extensao_equipe_execucao_resolved: 'Equipe de Execução da Extensão',
  vfact_projeto_pesquisa_resolved: 'Projetos de Pesquisa',
  vfact_orientacao_bolsa_resolved: 'Bolsas e Orientações',
  vfact_producao_cientifica_resolved: 'Produção Científica',
  vfact_pesquisador_curriculo_resolved: 'Currículo de Pesquisadores',
  vfact_grupo_pesquisa_membro_resolved: 'Grupos de Pesquisa'
}

/**
 * O ID que "Quantidade de …" conta sem repetir, o nome do que ele conta e o que cada linha da
 * view representa.
 */
export const COUNT_FIELDS: Record<string, { column: string; label: string; row: string }> = {
  vfact_extensao_acao_resolved: { column: 'id_acao', label: 'ações de extensão', row: 'uma ação de extensão' },
  vfact_extensao_participacao_resolved: { column: 'id_participacao', label: 'participações', row: 'uma inscrição de pessoa numa atividade' },
  vfact_extensao_equipe_execucao_resolved: { column: 'id_membro_equipe', label: 'membros de equipe', row: 'uma pessoa na equipe de uma atividade' },
  vfact_projeto_pesquisa_resolved: { column: 'id_projeto', label: 'projetos', row: 'um projeto de pesquisa' },
  vfact_orientacao_bolsa_resolved: { column: 'id_orientacao', label: 'bolsas e orientações', row: 'uma bolsa ou orientação' },
  // Uma linha por autoria: a quantidade de produções conta cada `id_producao` uma vez.
  vfact_producao_cientifica_resolved: { column: 'id_producao', label: 'produções', row: 'um autor de uma produção' },
  vfact_pesquisador_curriculo_resolved: { column: 'id_pessoa_pesquisador', label: 'pesquisadores', row: 'um pesquisador com currículo Lattes' },
  vfact_grupo_pesquisa_membro_resolved: { column: 'id_grupo_pesquisa', label: 'grupos de pesquisa', row: 'um membro de um grupo de pesquisa' }
}

const WORDS: Record<string, string> = {
  academicas: 'acadêmicas', acao: 'ação', agencia: 'agência', area: 'área', areas: 'áreas',
  atualizacao: 'atualização', cientifica: 'científica', cnpq: 'CNPq', codigo: 'código', cv: 'currículo',
  doi: 'DOI', duracao: 'duração', execucao: 'execução', formacao: 'formação', formacoes: 'formações',
  horaria: 'horária', id: 'ID', inicio: 'início', instituicao: 'instituição', instituicoes: 'instituições',
  isbn: 'ISBN', issn: 'ISSN', lider: 'líder', mes: 'mês', nivel: 'nível', orgao: 'órgão',
  orientacao: 'orientação', participacao: 'participação', periodico: 'periódico', producao: 'produção',
  publicacao: 'publicação', qtd: 'quantidade de', relatorio: 'relatório', sigpesq: 'SigPesq',
  situacao: 'situação', termino: 'término', titulacao: 'titulação', titulo: 'título', ultimo: 'último',
  unica: 'única', url: 'URL', veiculo: 'veículo', vinculo: 'vínculo'
}

/** `titulacao_coordenador` vira "Titulação coordenador"; `flag_aprovado` vira "Aprovado". */
export function columnLabel(name: string): string {
  const words = name.replace(/^flag_/, '').split('_').filter(Boolean).map(word => WORDS[word] ?? word)
  const text = words.join(' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export const viewLabel = (name: string, fallback?: string) => VIEW_NAMES[name] ?? fallback ?? name

/** Troca nomes técnicos de views e colunas citados numa mensagem do núcleo pelos nomes da tela. */
export function friendlyMessage(message: string): string {
  return message
    .replace(/\b(v\w+_resolved)\b/g, (match: string) => VIEW_NAMES[match] ?? match)
    .replace(/"([a-z0-9_]+)"/g, (_match: string, column: string) => `"${columnLabel(column)}"`)
}
