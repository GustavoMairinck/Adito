# `vfact_orientacao_bolsa_resolved` — Bolsas e Orientações

## O que representa e grão
- **Nome amigável:** **Bolsas e Orientações**.
- **Grão:** 1 linha = 1 concessão de orientação ou bolsa de pesquisa vinculada a plano de trabalho e projeto não sigiloso (`id_orientacao`). Não possui coorientadores.

## Colunas críticas
- `modalidade`: `'BOLSISTA'` ou `'VOLUNTARIO'`.
- `agencia_financiadora`: `'Instituto Federal do Espírito Santo'`, `'FAPES'`, `'CNPq'`, ou `'Sem Agência Financiadora'` (ausente — orientações sem financiador).
- `programa_fomento` (minúsculas com `_`): `'pibic'`, `'pibic_em'`, `'pibic_jr'`, `'pibic_af'`, `'pibiti'`, `'pivic'`, `'piviti'`, `'propos'`, `'finep'`, `'jtc'`, `'picti'` → filtre com `LOWER(programa_fomento) = '...'`.
- `gerenciamento`: `'REITORIA'` ou `'INDEPENDENTE'`. `nivel_treinamento_aluno`: `'GRADUACAO'`, `'ENSINO_MEDIO_2O_GRAU'`, `'MESTRADO'`, `'ESPECIALIZACAO'`. `titulo_edital` (ausente `'Sem Edital Vinculado'`).
- Pessoas: `id_pessoa_orientador` / `nome_orientador` / `titulacao_orientador`; `id_pessoa_orientado` / `nome_orientado` / `curso_orientado`.
- `campus`: valor único → **`campus LIKE 'Serra'`**. `grande_area`, `area_conhecimento`.
- Datas/duração/valores: `ano`, `data_inicio`, `data_fim`, `duracao_meses`, `duracao_meses_efetiva`, `valor_bolsa_mensal`, `investimento_total_estimado`, `investimento_previsto_original`, `flag_cancelado`, `data_cancelado`, `nome_cancelador`, `flag_relatorio_enviado`.

## Regras inquebráveis
- **Pesquisa por tema/área:** busque sempre em `(area_conhecimento LIKE '%...%' OR grande_area LIKE '%...%' OR titulo_projeto LIKE '%...%' OR titulo_plano_trabalho LIKE '%...%')` — nunca restrinja só ao título do projeto/plano.
- **Tríade Bolsistas × Bolsas × Orientações:**
  - `"bolsistas"` → pessoas distintas: **`COUNT(DISTINCT id_pessoa_orientado)`** com `modalidade = 'BOLSISTA'`.
  - `"bolsas"` / `"concessões de bolsa"` → **`COUNT(DISTINCT id_orientacao)`** com `modalidade = 'BOLSISTA'`.
  - `"orientações"` → **`COUNT(DISTINCT id_orientacao)`** incluindo `BOLSISTA + VOLUNTARIO`.
- **Financiamento pelo IFES:** quando perguntarem quanto o IFES investiu/pagou em bolsas ou bolsas financiadas pelo IFES, filtre **`agencia_financiadora = 'Instituto Federal do Espírito Santo' AND modalidade = 'BOLSISTA'`** (não some CNPq/FAPES, a menos que perguntem *"investimento total em bolsas no IFES"* / *"por agência"*).
- **Valores em R$:** use `SUM(investimento_total_estimado)` (já desconta cancelamentos) com alias contendo `"estimado"` (ex.: `investimento_total_estimado`); use `investimento_previsto_original` apenas para previsão integral.
- **Cancelamentos:** geral = `flag_cancelado = 1`; antes do prazo = `flag_cancelado = 1 AND data_cancelado IS NOT NULL AND data_fim IS NOT NULL AND julianday(data_cancelado) < julianday(data_fim)`. Duração média = `AVG(duracao_meses_efetiva)`. Em rankings de destaque/desempenho de alunos (sem pedido de incluir canceladas), filtre sempre `flag_cancelado = 0` (mantendo bolsistas e voluntários).

## Joins permitidos
- Interno SigPesq: `id_projeto` com `vfact_projeto_pesquisa_resolved` (via CTE agregada por `id_projeto`).
- Outras bases: via `id_pessoa_orientador` ou `id_pessoa_orientado` em CTE agregada por pessoa.
