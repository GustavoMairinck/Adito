# User Story: [US-BI-03] `mapper.json` leve, inversão do grafo (Opção B) e seleção de views via LLM curto no `context_selector`

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 2B / Vertical Slice 3)*  
**Story Points:** 3  
**Sprint:** A definir  
**Status:** Backlog  
**Behavior Change Esperado:** YES  

---

## Historia

**Como** usuária e desenvolvedora do Adito  
**Eu quero** introduzir o `mapper.json` leve, desacoplar o Orquestrador dos `dominios` legados e inverter o grafo do `bi_agent` para a Opção B pura (`value_resolver` → `context_selector` [LLM curto com `mapper.json`] → `query_extractor` [priorizado pelas views selecionadas] → `sql_generator`) em um commit isolado  
**Para que** a seleção de views e exemplos seja guiada por evidências reais do banco e pela semântica das 8 views, mantendo rollback simples e risco isolado caso algo regrida.

### Contexto Adicional

- **Por que está em commit próprio (Etapa 2B):** isola completamente a mudança de topologia do grafo e a chamada curta de LLM no `context_selector` das mudanças puramente semânticas da Etapa 2A (`US-BI-02`), facilitando diagnóstico de latência, custo de tokens, regressão ou rollback pontual.
- **Decisão arquitetural fechada (`KD01` — Opção B pura):** o Orquestrador **não** lê `mapper.json`; não existem atalhos condicionais no `context_selector` ("sem frankenstein"); o `context_selector` sempre executa sua chamada curta e padronizada de LLM (`temperature=0.0`) com `mapper.json` leve + evidências do `value_resolver` + `sql_anterior`, combinada por união conservadora com os `conceitos_guarda_chuva` de `semantic_dictionary.json`.
- **Pré-requisito humano obrigatório durante a implementação:** antes de finalizar `mapper.json`, apresentar o conteúdo exato à usuária para revisão e aprovação.
- **Rastreabilidade:** `FR05`, `FR07` (grafo/orquestrador), `NFR01`, `NFR04`, `NFR05`, `KD01`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (`mapper.json` leve aprovado):** criado `Adito/app/contexts/pesquisa-extensao-ifes/mapper.json` com as 8 views (`view`, `nome_amigavel`, `grao`, `descricao_curta`, `termos_usuario`, `rule_file`, `joins_permitidos`), compacto (~1–2 linhas úteis por fato no prompt) e aprovado previamente pela usuária.
- [ ] **Criterio 2 (Inversão do grafo — Opção B pura):** em `Adito/app/backend/nucleo/agents/bi_agent/graph.py`, o fluxo passa a ser **`value_resolver` → `context_selector` → `query_extractor` → `sql_generator` → `sql_validator` → `execute_query`** (com fallback do `sql_corrector` para todas as 8 views e rules em caso de falha).
- [ ] **Criterio 3 (`context_selector.py` com LLM curto):** `context_selector.py` substitui a lógica legada de `domains` por uma chamada curta de LLM (`temperature=0.0`, saída estruturada de lista de views) recebendo `mapper.json` leve + evidências reais encontradas pelo `value_resolver` + `sql_anterior`, unindo o resultado de forma conservadora aos `conceitos_guarda_chuva` de `semantic_dictionary.json` (sem atalhos condicionais que pulem a chamada).
- [ ] **Criterio 4 (`query_extractor.py` priorizado pelas views):** `query_extractor.py` roda após o `context_selector` e prioriza os exemplos de `examples.json` aderentes às views selecionadas, mantendo seleção por similaridade local sem custo extra de API.
- [ ] **Criterio 5 (Desacoplamento do Orquestrador):** `orchestrator/models.py`, `orchestrator/graph.py` e prompts do Orquestrador deixam de depender do conceito legado de `dominios` para rotear ao `bi_agent` (mantendo o `mapper.json` encapsulado dentro do `bi_agent`).
- [ ] **Criterio 6 (Recall, testes e checkpoint manual):** testes automatizados validam 100% de recall na seleção de views sobre os casos de `examples.json` (e cenários de follow-up com `sql_anterior`), `make test-core` e `make test-mcp` passam 100%, seguido de parada obrigatória para validação manual no `make desktop` (incluindo percepção de latência e acurácia) antes do commit da Etapa 2B.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Altera a orquestração interna de nós do `bi_agent` e remove campo legado `dominios` do roteamento interno, sem alterar contratos HTTP/RPC nem schema de banco.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Topologia do grafo e decisão `KD01` já estão especificadas em `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Sem alteração de contratos RPC/API externos.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/contexts/pesquisa-extensao-ifes/mapper.json`, `Adito/app/backend/nucleo/core/contexts.py`, `Adito/app/backend/nucleo/agents/bi_agent/graph.py`, `Adito/app/backend/nucleo/agents/bi_agent/state.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/context_selector.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/query_extractor.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/sql_corrector.py`, `Adito/app/backend/nucleo/agents/orchestrator/models.py`, `Adito/app/backend/nucleo/agents/orchestrator/graph.py`, `Adito/app/backend/nucleo/agents/bi_agent/tool.py`, testes em `Adito/app/backend/nucleo/agents/`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- **Fluxo alvo:**
  1. `value_resolver` (local, 0 tokens): encontra valores reais e informa em quais views eles aparecem.
  2. `context_selector` (1 chamada curta de LLM com `mapper.json` + evidências + `sql_anterior` + união conservadora com `conceitos_guarda_chuva`): define `selected_views` e carrega apenas `rules/core.md` + `rules/<view>.md` selecionadas.
  3. `query_extractor` (local, 0 tokens): seleciona 2–4 exemplos de `examples.json` priorizando as `selected_views`.
  4. `sql_generator` → `sql_validator` → `execute_query` (e `sql_corrector` com fallback para as 8 views se necessário).
- **Cancelamento cooperativo:** garantir que a nova chamada curta de LLM no `context_selector` respeita o `cancel_event` (EPIC-12) e o tratamento de erro de provedor.

### Dependencias
- [ ] `US-BI-02` concluída e validada manualmente no `make desktop` (regras por fato `rules/core.md` + 8 `rules/<view>.md` e `semantic_dictionary.json` já prontos).

### Consideracoes de Performance
- A chamada curta de LLM no `context_selector` (~400–600 tokens de entrada, saída curta) é compensada pela entrega de apenas as `rules/<view>.md` relevantes ao `sql_generator` e pela redução de retries no `sql_corrector`.

---

## Plano de Testes

### Testes Unitarios
- [ ] Testes de ordem de execução dos nós em `bi_agent/graph.py` (`value_resolver → context_selector → query_extractor → sql_generator`).
- [ ] Testes unitários do `context_selector` (mock do LLM): união conservadora com `conceitos_guarda_chuva`, aproveitamento de evidências do `value_resolver`, preservação de views do `sql_anterior` em follow-up e fallback seguro quando o LLM retornar lista vazia/inválida.
- [ ] Testes do `query_extractor` comprovando priorização pelas `selected_views`.
- [ ] Testes do Orquestrador confirmando funcionamento sem `dominios` legados.
- [ ] `make test-core` e `make test-mcp`.

### Testes Manuais
- [ ] Testar no `make desktop` perguntas multi-fato, mono-fato e follow-ups conversacionais, inspecionando nos logs as views selecionadas, os exemplos priorizados e a latência ponta a ponta.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Redigir e submeter à aprovação da usuária o conteúdo exato de `mapper.json` e suporte de leitura em `core/contexts.py`
- [ ] **[TASK-002]** Refatorar `context_selector.py` para seleção de views via LLM curto (`mapper.json` + evidências + `sql_anterior` + `conceitos_guarda_chuva`) com respeito a `cancel_event` e fallback seguro
- [ ] **[TASK-003]** Inverter o grafo em `bi_agent/graph.py` (`value_resolver → context_selector → query_extractor → sql_generator`), atualizar `query_extractor.py` (priorização por `selected_views`) e preservar expansão para 8 views no `sql_corrector`
- [ ] **[TASK-004]** Desacoplar o Orquestrador dos `dominios` legados (`orchestrator/models.py`, `orchestrator/graph.py`, `bi_agent/tool.py`)
- [ ] **[TASK-005]** Atualizar e expandir testes unitários/integração (`make test-core`, `make test-mcp`) + checkpoint manual com a usuária

---

## Definition of Done Checklist

- [ ] Conteúdo de `mapper.json` aprovado pela usuária
- [ ] Codigo implementado conforme criterios de aceitacao (Opção B pura, sem atalhos condicionais)
- [ ] Decisao sobre Spec e Contract registrada
- [ ] Testes unitarios e de integracao passando (`make test-core`, `make test-mcp`)
- [ ] Validacao manual aprovada pela usuaria no `make desktop`
- [ ] Commit isolado da Etapa 2B na branch `feat/acuracia-sql-rules-por-fato`
