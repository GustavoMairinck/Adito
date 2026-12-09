# `vfact_producao_cientifica_resolved` — Produção Científica

## O que representa e grão
- **Nome amigável:** **Produção Científica**.
- **Grão:** 1 linha = 1 autoria de obra no Lattes (`id_producao` + `id_pessoa_autor`). Uma obra com coautores aparece em múltiplas linhas.

## Colunas críticas
- `id_producao`, `id_pessoa_autor`, `nome_autor`, `titulo_producao`, `ano` (pode ser `NULL`; trava `ano <= ano_atual` em `MAX(ano)`), `veiculo_publicacao`.
- `tipo_macro_producao`: `'ARTIGO_OU_EVENTO'`, `'LIVRO_OU_CAPITULO'`, `'PATENTE_REGISTRO'`, `'TECNICA_ARTISTICA'`.
- `subtipo_producao`: `'ARTIGO_PERIODICO'`, `'TRABALHO_COMPLETO_CONGRESSO'`, `'RESUMO_CONGRESSO'`, `'RESUMO_EXPANDIDO_CONGRESSO'`, `'LIVRO_PUBLICADO'`, `'CAPITULO_LIVRO'`, `'PATENTE'`, `'PROGRAMA_COMPUTADOR'`, `'SOFTWARE_SEM_PATENTE'`, `'TRABALHO_TECNICO'`, `'PRODUCAO_ARTISTICA_CULTURAL'`, `'OUTRA'`, `'OUTRO'`.
- Flags: `flag_artigo_periodico = 1`, `flag_patente_software = 1`, `flag_software_sem_patente = 1`, `flag_obra_unica`.
- `campus` (valor único → `LIKE 'Serra'`; 31% sem campus como `'Não Informado'`; externos `'Externo / Não Vinculado'`), `instituicao_vinculo`.
- **Não possui `grande_area`** (para cruzar produção com área de atuação do pesquisador, use `LEFT JOIN` com `vfact_pesquisador_curriculo_resolved` via `id_pessoa_autor`).

## Regras inquebráveis
- **Obras únicas:** **SEMPRE** use **`COUNT(DISTINCT id_producao)`** — **NUNCA** use `SUM(flag_obra_unica)` com filtros. Autorias = `COUNT(*)`. Autores = `COUNT(DISTINCT id_pessoa_autor)`.
- **Tipos:** bibliográficas = `tipo_macro_producao IN ('ARTIGO_OU_EVENTO', 'LIVRO_OU_CAPITULO')`; periódicos = `flag_artigo_periodico = 1`; congressos = `subtipo_producao IN ('TRABALHO_COMPLETO_CONGRESSO', 'RESUMO_CONGRESSO', 'RESUMO_EXPANDIDO_CONGRESSO')`; softwares = `subtipo_producao IN ('PROGRAMA_COMPUTADOR', 'SOFTWARE_SEM_PATENTE')`; patentes = `subtipo_producao = 'PATENTE'`.
- **Autoria única vs. coautoria:** `GROUP BY id_producao HAVING COUNT(DISTINCT id_pessoa_autor) = 1` vs. `> 1`.
- **Ano ausente (`ano IS NULL`):** para incluir obras sem ano ao agrupar, use `COALESCE(CAST(ano AS TEXT), 'Sem Ano')`. Em `"último ano disponível"`, sempre aplique `ano <= CAST(strftime('%Y','now') AS INTEGER)` e exiba `ano` no `SELECT`.
- **Vínculo IFES vs. externos:** foco IFES sem campus específico → exclua externos (`campus NOT LIKE 'Externo%'`). Lembre que autores incluem docentes e alunos coautores — em rankings de professores, cruze via `id_pessoa_autor` com docentes identificados nas demais views.

## Joins permitidos
- Outras bases: apenas via `id_pessoa_autor` em CTE agregada por pessoa (ex.: obras de membros de grupo de pesquisa usando `COUNT(DISTINCT id_producao)`). Proibido `JOIN` direto por projeto.
