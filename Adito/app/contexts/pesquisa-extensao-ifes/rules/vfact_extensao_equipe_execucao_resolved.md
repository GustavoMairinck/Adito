# `vfact_extensao_equipe_execucao_resolved` — Equipe de Execução

## O que representa e grão
- **Nome amigável:** **Equipe de Execução** (**NUNCA** chame de *"Equipe de Extensão"* sem filtrar `natureza = 'Extensão'`).
- **Grão:** 1 linha = 1 vínculo de executor em **1 atividade** (`id_atividade`) de uma ação do SRC (`id_membro_equipe`). Uma mesma ação possui várias atividades, logo a mesma pessoa aparece múltiplas vezes para o mesmo `id_acao`.
- Contém as **4 naturezas** do SRC (`natureza` direta na view).

## Colunas críticas
- `id_membro_equipe`, `id_acao`, `titulo_acao`, `id_atividade`, `nome_atividade`, `tipo_atividade`, `tipo_acao`, `natureza`.
- `campus`: multivalor `; ` → use **`('; ' || campus || '; ') LIKE '%; Serra; %'`**.
- `id_pessoa_membro`, `nome_membro`, `vinculo` (`'Aluno'`, `'Servidor'`, `'Convidado'`).
- `papel_membro` (caixa alta): `'ALUNO(A) VOLUNTARIO'`, `'ALUNO(A) BOLSISTA'`, `'COLABORADOR(A)'`, `'COORDENADOR(A)'`, `'ORGANIZADOR(A)'`, `'PROFESSOR(A)'`, `'INSTRUTOR(A)'`, `'ALUNO(A) EM ATIVIDADE CURRICULAR'`, `'MONITOR(A)'`, `'PALESTRANTE'`, `'EXPOSITOR(A)'`, `'COORDENADOR(A) ADJUNTO(A)'`, `'APOIO TÉCNICO'`, `'TUTOR(A)'`, `'EXTENSIONISTA'`, `'ORIENTADOR(A)'`, `'PROFESSOR(A) VOLUNTÁRIO'`, entre outros.
- Datas: `data_inicio`, `data_fim`, `ano_inicio`.

## Regras inquebráveis
- **Contagem de projetos/ações vs. atividades:**
  - Projetos ou ações distintos em que a pessoa atuou → **`COUNT(DISTINCT id_acao)`** (**NUNCA** `COUNT(*)` nem `COUNT(DISTINCT id_membro_equipe)`).
  - Atividades/vínculos na equipe → `COUNT(*)` ou `COUNT(DISTINCT id_membro_equipe)` (ao listar atividades, exiba `nome_atividade` junto de `titulo_acao`).
  - Pessoas distintas → **`COUNT(DISTINCT id_pessoa_membro)`**.
- **Filtros de extensão e projetos:** para `"projetos de extensão"`, filtre **`natureza LIKE 'Extensão' AND tipo_acao LIKE 'Projeto'`** direto nesta view (não precisa de `JOIN` com `acao`).
- **Bolsistas e voluntários na equipe:** bolsistas = `papel_membro LIKE '%BOLSISTA%'`; voluntários = `papel_membro LIKE '%VOLUNTARIO%'` (SQLite `LIKE` ignora acento e pega `'ALUNO(A) VOLUNTARIO'` e `'PROFESSOR(A) VOLUNTÁRIO'`).
- **Extensionistas:** executores de ações de extensão apenas (`vfact_extensao_acao_resolved.id_pessoa_coordenador` + `id_pessoa_membro` desta view, ambos com **`natureza LIKE 'Extensão'`** e deduplicados por `id_pessoa` via `UNION`), sem público atendido.

## Joins permitidos
- Interno SRC: `id_acao` ou `id_atividade` (agregando em CTE antes do `JOIN`).
- Outras bases: apenas via `id_pessoa_membro` em CTE agregada por pessoa.
