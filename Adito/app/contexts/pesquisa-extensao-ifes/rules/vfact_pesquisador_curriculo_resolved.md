# `vfact_pesquisador_curriculo_resolved` — Currículos de Pesquisadores

## O que representa e grão
- **Nome amigável:** **Currículos de Pesquisadores**.
- **Grão:** 1 linha = 1 pesquisador com currículo Lattes baixado (`id_pessoa_pesquisador`).
- **Cobertura limitada:** contém apenas o **subconjunto de pesquisadores com currículo Lattes importado** (não cobre todos os membros do CNPq nem todos os docentes do IFES).

## Colunas críticas
- `id_pessoa_pesquisador`, `nome_pesquisador`, `id_lattes` (nunca expor sem pedido), `data_atualizacao_cv`.
- `campus`: valor único → **`campus LIKE 'Serra'`** (parte dos currículos está com `'Não Informado'`). `instituicao_vinculo`.
- `titulacao`: `'Doutorado'`, `'Pós-Doutorado'`, `'Mestrado'`, `'Mestrado profissional'`, `'Especialização'`, `'Graduação'`.
- `flag_bolsista_produtividade = 1`, **`categoria_bolsa_produtividade`** (`'PQ'`, `'DT'`, `'Apoio Técnico'`, `'Sem Bolsa'`), `bolsa_produtividade` (texto detalhado com nível; ausente `'Sem Bolsa de Produtividade'`).
- Multivalor `; ` (filtre com `LIKE '%Termo%'`): `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas`.
- **Não possui coluna de ano** (para produção anual, use `vfact_producao_cientifica_resolved`).

## Regras inquebráveis
- **PROIBIÇÃO ESTRUTURAL (Cobertura parcial do Lattes):** **NUNCA** use esta view como tabela-base em `INNER JOIN` para contar ou listar pessoas/projetos/orientações de outras bases — isso descarta silenciosamente quem não tem Lattes baixado. Para enriquecer dados com titulação/áreas/bolsa PQ-DT, use sempre **`LEFT JOIN`** a partir da base principal.
- **Titulação:** `"Doutorado"` / `"doutores"` → **`titulacao IN ('Doutorado', 'Pós-Doutorado')`**; `"Mestrado"` / `"mestres"` → **`titulacao IN ('Mestrado', 'Mestrado profissional')`**.
- **Bolsa PQ / DT:** filtre sempre pela coluna limpa **`categoria_bolsa_produtividade = 'DT'`** ou **`= 'PQ'`** (nunca `bolsa_produtividade = 'DT'`, que omite textos por extenso). Exiba `bolsa_produtividade` no `SELECT` quando quiser mostrar o nível detalhado.
- **Link do Lattes** *(só quando pedido explicitamente)*: `'http://lattes.cnpq.br/' || id_lattes`.
- **Vínculo IFES:** exclua externos com `campus NOT LIKE 'Externo%'` quando o foco for IFES.

## Joins permitidos
- Apenas **`LEFT JOIN`** por `id_pessoa_pesquisador` a partir de outra view/CTE agregada por `id_pessoa_*` (ou `UNION` com `vfact_grupo_pesquisa_membro_resolved` no padrão de 3 linhas de `"pesquisadores"`).
