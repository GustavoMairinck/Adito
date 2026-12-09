# `vfact_extensao_acao_resolved` — Ações

## O que representa e grão
- **Nome amigável:** **Ações** (sem filtro de `natureza`, **NUNCA** chame de *"Ações de Extensão"* nem *"Ações de Extensão/Ensino"*).
- **Grão:** 1 linha = 1 ação cadastrada no SRC (`id_acao`). Contém **4 naturezas**: `'Extensão'`, `'Ensino'`, `'Pesquisa'` e `'Desenv. Institucional'`.

## Colunas críticas
- `tipo_acao`: `'Projeto'`, `'Curso'`, `'Evento'`, `'Programa'`, `'Programa em Rede'`, `'Prestação de Serviço'`.
- `natureza`: `'Extensão'`, `'Ensino'`, `'Pesquisa'`, `'Desenv. Institucional'`.
- Multivalor `; `: `campus` (use `('; ' || campus || '; ') LIKE '%; Serra; %'`) e `orgao_fomento` (`'FAPES'`, `'PAEX-IFES'`, `'SETEC'`, `'PRONATEC'`, `'MULHERES MIL'`, ausente `'Recurso Próprio / Sem Fomento'`).
- `flag_relatorio_aprovado = 1`, `id_acao_pai` (ações filhas: `IS NOT NULL`; ausente `titulo_acao_pai = 'Sem Ação Vinculante'`), `data_cadastro`, `ano_cadastro`, `id_pessoa_coordenador`, `coordenador_nome`, `qtd_atividades_vinculadas`, `qtd_equipe_execucao`.

## Regras inquebráveis
- **Escada Ação × Projeto:**
  - `"ação"` / `"ações"` *(sem especificar natureza nem tipo)* → `COUNT(DISTINCT id_acao)` sem filtrar `natureza` nem `tipo_acao`.
  - `"ação de extensão"` → `natureza LIKE 'Extensão'` (sem filtrar `tipo_acao`).
  - `"ação de <natureza>"` → `natureza LIKE '<natureza>'`.
  - `"projeto de extensão"` → **`natureza LIKE 'Extensão' AND tipo_acao LIKE 'Projeto'`**.
  - `"projeto"` *(geral, combinado com SigPesq)* → `WHERE tipo_acao LIKE 'Projeto' GROUP BY natureza` (nunca some cursos/eventos como projetos).
  - `"projeto de pesquisa"` → **NÃO** consulte esta view; use apenas `vfact_projeto_pesquisa_resolved`.
- **Fomento externo:** `orgao_fomento <> 'Recurso Próprio / Sem Fomento' AND orgao_fomento <> 'Não Informado'`.
- **Limites:** não possui `data_fim` (use `data_cadastro`/`ano_cadastro`) nem valores em R$.

## Joins permitidos
- Interno SRC: `id_acao` com `vfact_extensao_equipe_execucao_resolved` ou `vfact_extensao_participacao_resolved` (sempre agregando/deduplicando em CTE por `id_acao` antes do `JOIN`).
- Outras bases: apenas via `id_pessoa_coordenador` em CTE agregada por pessoa. Proibido cruzar com R$/bolsas do SigPesq.
