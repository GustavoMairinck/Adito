# User Story: [US-BI-05] Atualização do `eval_dataset.json` (13 casos reais) e comparativo contra baseline

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 4 / Vertical Slice 5)*  
**Story Points:** 2  
**Sprint:** A definir  
**Status:** Backlog  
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

- [ ] **Criterio 1 (Alinhamento dos 4 gabaritos existentes):** `EVAL-01`, `EVAL-16`, `EVAL-19` e `EVAL-26` em `Adito/app/scripts/eval_dataset.json` estão corrigidos conforme `BR01`–`BR10` e validados contra o `dados.db` atualizado (`FORMATO = 3`).
- [ ] **Criterio 2 (Incorporação das 13 perguntas reais):** as 13 perguntas reais definidas na Etapa 0 estão registradas em `Adito/app/scripts/eval_dataset.json` com SQL de referência executável e critérios objetivos de validação.
- [ ] **Criterio 3 (Comparativo objetivo contra o baseline da Etapa 0):** executada nova rodada do `eval_acuracia.py` (relatório salvo em `Adito/app/data/reports/`) e apresentado comparativo lado a lado (antes vs. depois) cobrindo taxa de acerto de SQL, acurácia de seleção de views, taxa de retry no `sql_corrector`, latência e consumo estimado de tokens.
- [ ] **Criterio 4 (Regressões tratadas ou registradas):** qualquer regressão identificada na comparação é analisada e alinhada com a usuária antes de encerrar a etapa.
- [ ] **Criterio 5 (Suíte de testes e checkpoint humano):** validação automatizada da integridade de todos os SQLs gabarito do `eval_dataset.json` contra o `dados.db` passa 100%, seguido de parada obrigatória para revisão dos resultados pela usuária antes do commit da Etapa 4.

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
