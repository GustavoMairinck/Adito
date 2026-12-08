# User Story: [US-BI-01] Limpeza das views analíticas, bump `FORMATO = 3`, `views.json` e embeddings no `make db`

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 1 / Vertical Slice 1)*  
**Story Points:** 3  
**Sprint:** A definir  
**Status:** Backlog  
**Behavior Change Esperado:** YES  

---

## Historia

**Como** usuária e desenvolvedora do Adito  
**Eu quero** corrigir as armadilhas de dados nas views analíticas (`04_fatos_views.sql`), atualizar o `views.json`, elevar o `FORMATO` do pacote de dados para `3` e gerar embeddings locais no `make db`  
**Para que** o banco entregue dados limpos sem exigir gambiarras do LLM e o ambiente de desenvolvimento execute o mesmo pipeline completo de produção.

### Contexto Adicional

- **Pré-condição (Etapa 0 — Baseline, sem commit):** executar avaliação inicial sobre `development` com as 13 perguntas reais (`FR01`) e preservar o relatório em `Adito/app/data/reports/` antes de reconstruir o `dados.db`.
- **Rastreabilidade:** `FR01`, `FR02`, `FR03`, `BR01`, `BR02`, `BR04`, `NFR02`, `NFR03`, `NFR05`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (Financiamento limpo):** em `Adito/scripts/sql/04_fatos_views.sql`, `vfact_orientacao_bolsa_resolved.agencia_financiadora` usa `'Sem Agência Financiadora'` no `COALESCE` (261 voluntários) e mantém `'Instituto Federal do Espírito Santo'` (174 bolsistas, `R$ 751.068,00`).
- [ ] **Criterio 2 (`natureza` nas views do SRC):** `vfact_extensao_equipe_execucao_resolved` e `vfact_extensao_participacao_resolved` expõem a coluna `natureza` (`COALESCE(nat.nome, 'Não Informado')` via `LEFT JOIN natureza nat ON a.id_natureza = nat.id`) mantendo a mesma contagem de linhas (zero *fan-out*).
- [ ] **Criterio 3 (Categoria limpa `PQ`/`DT`):** `vfact_pesquisador_curriculo_resolved` expõe `categoria_bolsa_produtividade` (`'PQ'`, `'DT'`, `'Apoio Técnico'`, `'Sem Bolsa'`) mantendo `bolsa_produtividade` com o texto detalhado original; `SELECT COUNT(*) ... WHERE categoria_bolsa_produtividade = 'DT'` retorna `4`.
- [ ] **Criterio 4 (`views.json`):** adiciona `grupos_pesquisa` e `grupos_externos` em `multi_valor_columns` de `vfact_projeto_pesquisa_resolved`, adiciona `campus` em `multi_valor_columns` de `vfact_extensao_participacao_resolved`, inclui `natureza` e `categoria_bolsa_produtividade` em `embed_columns` pertinentes e atualiza descrições usando `"Ações"` e `"Equipe de Execução"`.
- [ ] **Criterio 5 (Versionamento desktop):** `Adito/app/src-tauri/src/dados.rs` atualiza `FORMATO` de `2` para `3` com `make test-tauri` (testes de `dados.rs`) passando.
- [ ] **Criterio 6 (Embeddings no `make db`):** `make db` gera embeddings locais via `gerar_embeddings_dados.py` antes de copiar para `DATA_DIR` (`indice_valores().disponivel == True`), suportando `make db SEM_EMBEDDINGS=1` e alvo dedicado `make db-embeddings`.
- [ ] **Criterio 7 (Suítes e validação manual):** `make test-etl` e `make test-core` passam 100%, seguido de parada obrigatória para validação manual no `make desktop` antes do commit da Etapa 1.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Altera comportamento observável de views analíticas, Makefile e `FORMATO` do pacote de dados sem alterar contratos HTTP/RPC.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US não exige Spec nova; os contratos de view e regras de negócio já estão documentados em `Adito/docs/requirements/acuracia-sql-rules-por-fato.md` e nos testes de sanidade do ETL/datastore.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US não exige Contract; não altera schemas de RPC/API, apenas adiciona colunas compatíveis às views e incrementa `FORMATO = 3` em `dados.rs`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/scripts/sql/04_fatos_views.sql`, `Adito/app/contexts/pesquisa-extensao-ifes/views.json`, `Adito/app/src-tauri/src/dados.rs`, `Makefile`, `Adito/etl/tests/test_ddl_sqlite.py`, `Adito/etl/tests/test_popular_banco_sqlite.py`, `Adito/etl/tests/test_onboarding_makefile.py`, `Adito/app/backend/nucleo/core/test_datastore_sqlite.py`, `Adito/app/backend/nucleo/core/tests.py`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- **Componentes afetados:** DDL SQLite (`04_fatos_views.sql`), metadados de contexto (`views.json`), empacotamento/versionamento Tauri (`dados.rs`), automação local (`Makefile`).
- **Database changes:** renomeio de valor fallback em `vfact_orientacao_bolsa_resolved`, adição de `natureza` em 2 views do SRC e de `categoria_bolsa_produtividade` em `vfact_pesquisador_curriculo_resolved`.
- **Referencias do modelo de dados:** `Adito/scripts/sql/04_fatos_views.sql`.

### Dependencias
- [ ] Execução prévia do baseline da Etapa 0 sobre `development` (sem commit).

### Consideracoes de Performance
- `make db` passará a executar `gerar_embeddings_dados.py` em CPU (algumas dezenas de segundos); `SEM_EMBEDDINGS=1` preserva iteração rápida quando necessário.

---

## Plano de Testes

### Testes Unitarios
- [ ] `make test-etl` (incluindo `test_ddl_sqlite.py`, `test_popular_banco_sqlite.py` e `test_onboarding_makefile.py`)
- [ ] `make test-core` (incluindo `test_datastore_sqlite.py` e `test_embeddings_locais.py`)
- [ ] `make test-tauri` (testes de `FORMATO = 3` em `dados.rs`)

### Testes Manuais
- [ ] Rodar `make db` e confirmar `adito_embedding_meta` e `adito_valor_embedding` presentes em `~/.local/share/br.edu.ifes.leds.adito/dados.db`.
- [ ] Validar no `make desktop` perguntas de financiamento IFES (`R$ 751.068,00`), bolsistas `DT` (`4`) e ações/participações de extensão.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Atualizar `04_fatos_views.sql` (`Sem Agência Financiadora`, `natureza`, `categoria_bolsa_produtividade`)
- [ ] **[TASK-002]** Atualizar `views.json` e `Adito/app/src-tauri/src/dados.rs` (`FORMATO = 3`)
- [ ] **[TASK-003]** Integrar `gerar_embeddings_dados.py` no `Makefile` (`make db`, `SEM_EMBEDDINGS=1`, `make db-embeddings`)
- [ ] **[TASK-004]** Atualizar testes de ETL, datastore, core e Tauri + checkpoint manual com a usuária

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec e Contract registrada
- [ ] Testes unitarios e de integracao passando (`test-etl`, `test-core`, `test-tauri`)
- [ ] Validacao manual aprovada pela usuaria no `make desktop`
- [ ] Commit isolado da Etapa 1 na branch `feat/acuracia-sql-rules-por-fato`
