# `vfact_projeto_pesquisa_resolved` — Projetos de Pesquisa

## O que representa e grão
- **Nome amigável:** **Projetos de Pesquisa**.
- **Grão:** 1 linha = 1 projeto de pesquisa não sigiloso no SigPesq (`id_projeto`; projetos sigilosos já foram excluídos).

## Colunas críticas
- `origem_registro`: `'CADASTRO_COMPLETO_SIGPESQ'` (`flag_projeto_completo = 1`) vs. `'INFERIDO_DE_ORIENTACAO'` (`0`, que tem `data_inicio`/`data_fim`/`ano_inicio`/`ano_fim` como `NULL`).
- `natureza_projeto`: `'PESQUISA_APLICADA'`, `'PESQUISA_BASICA'` (ao filtrar/comparar, exclua `'Não Informado'`).
- `parecer_diretoria`: `'APROVADO'` (`flag_aprovado = 1`), `'RECUSADO'`, `'SALVO'`, `'APROVACAO_SOLICITADA'`.
- `campus`: valor único → use **`campus LIKE 'Serra'`** (sem `%`).
- Multivalor `; `: `grupos_pesquisa` (ausente `'Sem Grupo de Pesquisa Vinculado'`), `grupos_externos` (`'Sem Grupo Externo Vinculado'`), `parceiros_demandantes` (`'Sem Parceiro Demandante'`) → filtre com `LIKE '%Termo%'`.
- `id_pessoa_coordenador`, `coordenador_nome`, `titulacao_coordenador`, `grande_area`, `area_conhecimento`, `palavras_chave`, `duracao_meses_prevista`, `qtd_planos_trabalho`, `qtd_pesquisadores_equipe`, `qtd_estudantes_equipe`.

## Regras inquebráveis
- **`"projetos de pesquisa"`:** consulte **APENAS** esta view (`COUNT(DISTINCT id_projeto)`), sem ramo no SRC.
- **Completos vs. inferidos:** conte **ambos** por padrão; filtre `origem_registro` apenas se o usuário pedir explicitamente *"cadastros completos"* ou *"inferidos"*. Ao consultar **detalhes de projeto(s) específico(s)**, inclua `origem_registro` no `SELECT` (para deixar transparente quando o registro for inferido de orientação).
- **Pesquisa por tema/área:** busque em `(area_conhecimento LIKE '%...%' OR grande_area LIKE '%...%' OR titulo_projeto LIKE '%...%' OR palavras_chave LIKE '%...%')`.
- **Parcerias:** ao contar/listar parceiros, exclua `'Sem Parceiro Demandante'` e `'Não Informado'`.

## Joins permitidos
- Interno SigPesq: `id_projeto` com `vfact_orientacao_bolsa_resolved` (sempre agregando orientações/bolsas por `id_projeto` em CTE antes do `JOIN`; **NUNCA** some orientações como projetos).
- Outras bases: apenas via `id_pessoa_coordenador` em CTE agregada por pessoa. Proibido `JOIN` direto com Produção Científica ou Grupos de Pesquisa por projeto.
