# User Story: [US-BI-05] Atualização do `eval_dataset.json` (13 casos reais) e comparativo contra baseline

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 4 / Vertical Slice 5)*  
**Story Points:** 2  
**Sprint:** A definir  
**Status:** Em Revisão (Review)  
**Behavior Change Esperado:** NO  

---

## Historia

**Como** desenvolvedora do Adito  
**Eu quero** alinhar os 4 gabaritos desalinhados (`EVAL-01`, `EVAL-16`, `EVAL-19`, `EVAL-26`) e incorporar as 13 perguntas reais da Etapa 0 no `eval_dataset.json`, executando uma avaliação comparativa objetiva contra o baseline  
**Para que** tenhamos prova quantitativa e reproduzível do ganho de acurácia antes de avançar para o polimento da resposta final.

### Contexto Adicional

- **Gabaritos desalinhados já mapeados:** `EVAL-01`, `EVAL-16`, `EVAL-19` e `EVAL-26` em `Adito/app/scripts/eval_dataset.json` continham expectativas antigas/desalinhadas das regras reais (`BR01`–`BR10`) e das views atualizadas.
- **13 perguntas reais da Etapa 0:** todas devem entrar no `eval_dataset.json` com SQL gabarito validada diretamente no `dados.db` (e critérios de avaliação claros para casos como homônimos e ranking objetivo).
- **Rastreabilidade:** `FR09`, `NFR04`, `NFR05`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Revisão completa dos gabaritos existentes):** todos os 28 casos `EVAL-01..28` em `Adito/app/scripts/eval_dataset.json` (incluindo os pares contrastivos `EVAL-01`/`EVAL-27` e `EVAL-05`/`EVAL-28`) revisados com a usuária e validados contra `dados.db` (`FORMATO = 3`).
- [x] **Criterio 2 (Incorporação das 13 perguntas reais):** `REAL-01..13` incorporadas ao `eval_dataset.json` (total 41 casos). *(Nota transparente: `REAL-04` foi reformulada para `"Quais os 10 alunos que mais se destacaram em pesquisas na área de computação?"` porque a frase original com `"hoje, em 2026"` misturava histórico acumulado com filtro de alunos ainda ativos, sem status acadêmico de matrícula/egresso na base.)*
- [x] **Criterio 3 (Comparativo objetivo contra o baseline da Etapa 0):** executada após `US-BI-06` (por aprovação da usuária, avaliando o sistema completo com LLM Judge): rodada cheia de 41 casos fechou em 92,7% (38/41, Judge 4,89/5, Guard 100%), com os 12 casos reais idênticos ao baseline saltando de **2/12 (16,7%) → 12/12 (100%, todos 5/5)**.
- [x] **Criterio 4 (Regressões e desvios tratados):** os 3 casos não aprovados na rodada cheia (`EVAL-07`, `EVAL-10` regra de artigos em 2 linhas, `REAL-04` reformulada + `flag_cancelado = 0`) foram corrigidos e revalidados com **3/3 (100%, todos 5/5)**.
- [x] **Criterio 5 (Suíte de testes e checkpoint humano):** `test_eval_dataset_gabaritos_executam_no_dados_db` valida todos os 36 gabaritos SQL contra `dados.db` no `make test-core` (199/199 OK; commit `eafde34`).

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Atualiza dataset de avaliação e executa benchmark comparativo sem alterar comportamento observável da aplicação em produção.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Escopo restrito a dataset de avaliação e scripts de benchmark (`FR09`).
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Sem alteração de contratos RPC/API.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/scripts/eval_dataset.json`, `Adito/app/scripts/eval_acuracia.py` (apenas se precisar de suporte menor para relatório comparativo), testes de validação do dataset, relatórios em `Adito/app/data/reports/` (não commitados se ignorados pelo `.gitignore`).
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- Todos os SQLs gabarito no `eval_dataset.json` devem ser executados contra o `dados.db` atual (`FORMATO = 3`) para garantir zero erro de sintaxe, zero coluna inexistente e resultados coerentes com `BR01`–`BR10`.
- Preservar o relatório da Etapa 0 intacto em `Adito/app/data/reports/` para rastreabilidade histórica da comparação.

### Dependencias
- [ ] Etapa 0 (baseline salvo em `Adito/app/data/reports/`) e `US-BI-01`, `US-BI-02`, `US-BI-03` e `US-BI-04` concluídas e validadas manualmente.

### Consideracoes de Performance
- A execução do `eval_acuracia.py` consome chamadas reais do provedor LLM configurado localmente; registrar o modelo utilizado e o tempo total de execução no comparativo.

---

## Plano de Testes

### Testes Unitarios
- [ ] Script/teste automatizado executando 100% dos SQLs gabarito de `eval_dataset.json` no `dados.db` somente leitura.
- [ ] `make test-core` e `make test-mcp`.

### Testes Manuais
- [ ] Revisão conjunta com a usuária do relatório comparativo (Etapa 0 vs. Etapa 4) item a item das 13 perguntas reais e do conjunto completo do `eval_dataset.json`.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Revisar e alinhar os gabaritos `EVAL-01`, `EVAL-16`, `EVAL-19` e `EVAL-26` em `Adito/app/scripts/eval_dataset.json`
- [ ] **[TASK-002]** Adicionar as 13 perguntas reais da Etapa 0 com SQL gabarito validado em `Adito/app/scripts/eval_dataset.json`
- [ ] **[TASK-003]** Executar `eval_acuracia.py` e gerar comparativo objetivo contra o baseline da Etapa 0
- [ ] **[TASK-004]** Apresentar relatório comparativo à usuária para revisão e aprovação antes do commit da Etapa 4

---

## Definition of Done Checklist

- [ ] `EVAL-01`, `EVAL-16`, `EVAL-19`, `EVAL-26` corrigidos e 13 perguntas reais incorporadas em `eval_dataset.json`
- [ ] 100% dos SQLs gabarito validados contra o `dados.db` real
- [ ] Relatorio comparativo (Etapa 0 vs Etapa 4) revisado e aprovado pela usuaria
- [ ] Commit isolado da Etapa 4 na branch `feat/acuracia-sql-rules-por-fato`
