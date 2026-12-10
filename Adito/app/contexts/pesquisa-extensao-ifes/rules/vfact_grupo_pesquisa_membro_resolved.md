# `vfact_grupo_pesquisa_membro_resolved` — Grupos de Pesquisa

## O que representa e grão
- **Nome amigável:** **Grupos de Pesquisa**.
- **Grão:** 1 linha = 1 vínculo de membro em um grupo de pesquisa certificado/cadastrado no CNPq DGP (`id_membro_grupo`). Um grupo tem vários membros e uma pessoa pode atuar em vários grupos.

## Colunas críticas
- Grupo: `id_grupo_pesquisa`, `nome_grupo`, `sigla_grupo`, `situacao_grupo` (`'CERTIFICADO'`, `'CERTIFICADO_NAO_ATUALIZADO'`, `'EM_PREENCHIMENTO'`, `'EXCLUIDO'`), `ano_formacao`, `data_situacao`, `data_ultimo_envio`, `url_cnpq`.
- `campus`: valor único → **`campus LIKE 'Serra'`**. `grande_area`, `area_conhecimento`.
- Multivalor `; `: `linhas_pesquisa` (ausente `'Sem Linha de Pesquisa Informada'`), `instituicoes_parceiras` (ausente `'Sem Instituição Parceira'`).
- Membro: `id_pessoa_membro`, `nome_membro`, `papel_membro` (**apenas `'Pesquisador'`, `'Estudante'`, `'Técnico'`** — nunca `'Professor'`), `status_participacao` (`'ATIVO'`, `'EGRESSO'`), `flag_ativo = 1`, `flag_lider = 1`, `titulacao_membro`, `data_inicio`, `data_fim`, `tempo_participacao_dias`.

## Regras inquebráveis
- **Contagens distintas:** grupos distintos = **`COUNT(DISTINCT id_grupo_pesquisa)`** (`GROUP BY id_grupo_pesquisa, nome_grupo`); pessoas distintas = **`COUNT(DISTINCT id_pessoa_membro)`** (`GROUP BY id_pessoa_membro, nome_membro`); vínculos ativos = `COUNT(*)` com `WHERE flag_ativo = 1`.
- **Grupos certificados:** use **`situacao_grupo LIKE 'CERTIFICADO%'`** (abrange `'CERTIFICADO'` e `'CERTIFICADO_NAO_ATUALIZADO'`).
- **Papel `'Pesquisador'`:** sempre filtre `papel_membro LIKE 'Pesquisador'`. **NUNCA** use `papel_membro = 'Professor'` nem substitua por `coordenador_nome`/`nome_orientador` sozinho.
- **Padrão `"pesquisadores"` *(contagem geral, sem filtro de "ativos")*:** retorne em 3 linhas (`UNION ALL`): (1) `Total Único (CNPq + Lattes)` deduplicando `id_pessoa` via `UNION` entre esta view (`papel_membro LIKE 'Pesquisador'`) e `vfact_pesquisador_curriculo_resolved` (`campus NOT LIKE 'Externo%'`), (2) `Pesquisadores em Grupos (CNPq)` e (3) `Pesquisadores com Currículo (Lattes)`. Para `"pesquisadores ativos"`, filtre apenas esta view (`papel_membro LIKE 'Pesquisador' AND flag_ativo = 1`).
- **Pesquisa por tema/área:** busque em `(area_conhecimento LIKE '%...%' OR grande_area LIKE '%...%' OR linhas_pesquisa LIKE '%...%' OR nome_grupo LIKE '%...%')`.
- **Parcerias de grupos:** exclua `'Sem Instituição Parceira'` e `'Não Informado'`.

## Joins permitidos
- Outras bases: apenas via `id_pessoa_membro` em CTE agregada por pessoa (ex.: produções científicas ou projetos de membros de um grupo).
