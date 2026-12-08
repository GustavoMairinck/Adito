# User Story: [US-BI-06] Melhorias de síntese da resposta final (`answer_from_rows`, caveats, `0` linhas, erro de API e `PREVIEW_ROWS`)

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Média *(Etapa 5 / Vertical Slice 6 — última etapa)*  
**Story Points:** 3  
**Sprint:** A definir  
**Status:** Backlog  
**Behavior Change Esperado:** YES  

---

## Historia

**Como** usuária do Adito  
**Eu quero** que a resposta final do chat explique com transparência os filtros e critérios aplicados, apresente apenas caveats pertinentes (sem falsos positivos), ofereça diagnóstico útil quando uma consulta retornar `0` linhas, traduza erros de indisponibilidade da API (como `503`) de forma clara e exponha até `15` linhas compactas no histórico para follow-ups  
**Para que** eu possa confiar e interpretar corretamente os resultados exibidos no chat mesmo em casos de recorte parcial, ausência de dados ou instabilidade do provedor de IA.

### Contexto Adicional

- **Bugs reais mapeados durante o diagnóstico em `app.db`/`backend.log`:**
  - `detect_caveats` (`tool.py` L312–317) disparava falso positivo sobre ausência de `ano` no Lattes mesmo quando `ano` era apenas projetado no `SELECT` (sem filtro ou agrupamento real).
  - `mcp_tool_node` (`orchestrator/graph.py` L136–138) engolia erros `503 UNAVAILABLE` do provedor retornando genericamente *"Não consegui formular uma resposta."*.
  - Respostas com `0` linhas eram secas e não orientavam a usuária sobre limitações de cobertura (ex.: 31% sem `campus` no Lattes ou 93 currículos) nem sobre valores próximos.
  - `PREVIEW_ROWS = 5` limitava perguntas de follow-up sobre itens além da 5ª linha.
- **Decisão fechada (`KD03`):** o diagnóstico de `0` linhas deve ser **100% determinístico em Python** (zero chamadas extras de LLM).
- **Rastreabilidade:** `FR10`, `FR11`, `FR12`, `BR08`, `BR10`, `NFR01`, `NFR03`, `NFR05`, `KD03`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (Resumo dos filtros no `answer_from_rows`):** `tool.py` passa o resumo dos filtros/critérios aplicados (`explanation` do `sql_generator`) ao `answer_from_rows`, permitindo que a síntese final explique claramente o recorte utilizado (incluindo critério objetivo de rankings conforme `BR08` e nomenclatura amigável `BR10`).
- [ ] **Criterio 2 (Novos caveats e correção do falso positivo de `ano`):** `detect_caveats` em `tool.py` passa a cobrir (a) 31% sem `campus` no Lattes quando aplicável, (b) recorte de 93 currículos em `vfact_pesquisador_curriculo_resolved`, e (c) `pesquisadores ativos` restrito ao CNPq; além disso, o caveat de `ano` no Lattes só dispara quando houver filtro (`WHERE`/`HAVING`) ou agrupamento (`GROUP BY`) real por `ano`, eliminando falso positivo de mera projeção no `SELECT`.
- [ ] **Criterio 3 (Diagnóstico determinístico de `0` linhas — `KD03`):** quando a consulta retornar `0` linhas, `tool.py` gera uma mensagem diagnóstica determinística em Python (0 chamadas extras de LLM) combinando os `detect_caveats` aplicáveis e, quando disponíveis, valores/nomes próximos encontrados no `value_resolver`.
- [ ] **Criterio 4 (Propagação de erros de API/provedor):** `mcp_tool_node` em `Adito/app/backend/nucleo/agents/orchestrator/graph.py` propaga erros de provedor/API (como `503 UNAVAILABLE`, timeout, rate limit) para `llm_error_message` com mensagem amigável ao usuário, sem mascará-los como *"Não consegui formular uma resposta."*.
- [ ] **Criterio 5 (`PREVIEW_ROWS` ampliado para follow-ups):** `PREVIEW_ROWS` ampliado de `5` para `15` linhas compactas respeitando o teto `MAX_MESSAGE_CHARS = 1500` para manter o histórico enxuto e dar suporte a perguntas de acompanhamento sobre itens além da 5ª linha.
- [ ] **Criterio 6 (Suítes e checkpoint manual):** testes unitários cobrem todos os cenários novos (`detect_caveats` positivo e negativo, `0` linhas determinístico, erro `503` em `mcp_tool_node`, `PREVIEW_ROWS` com teto de caracteres), `make test-core` e `make test-mcp` passam 100%, seguido de parada obrigatória para validação manual no `make desktop` antes do commit final da Etapa 5.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Melhora mensagens de síntese, caveats, diagnóstico de `0` linhas e tradução de erros de provedor no backend do chat, sem alterar schema de banco nem contratos de payload RPC.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Requisitos detalhados em `FR10`–`FR12` e `KD03` em `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Sem alteração estrutural nos contratos JSON-RPC do chat.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/backend/nucleo/agents/bi_agent/tool.py`, `Adito/app/backend/nucleo/agents/orchestrator/graph.py`, `Adito/app/backend/nucleo/rpc/chat.py` (onde `PREVIEW_ROWS` / truncamento do histórico estiver definido), testes em `Adito/app/backend/nucleo/agents/` e `rpc/`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- **Zero custo extra de LLM em `0` linhas:** o formatador determinístico em Python monta a resposta estruturada diretamente a partir do SQL/filtros aplicados, `detect_caveats` e sugestões locais do `value_resolver`.
- **Análise sintática para caveat de `ano`:** usar `sqlglot` (já presente no projeto) ou checagem precisa nas cláusulas `WHERE`/`HAVING`/`GROUP BY` para evitar falsos positivos por substring em `SELECT`.
- **Segurança (`NFR03`):** nunca vazar stack traces, chaves de API ou detalhes internos do SQLite na mensagem de erro amigável propagada ao usuário.

### Dependencias
- [ ] `US-BI-05` concluída e revisada com a usuária (SQLs já estabilizados e medidos contra o baseline).

### Consideracoes de Performance
- Nenhuma chamada extra de LLM adicionada; `PREVIEW_ROWS = 15` mantém o limite rígido `MAX_MESSAGE_CHARS = 1500` para evitar crescimento excessivo de contexto em conversas longas.

---

## Plano de Testes

### Testes Unitarios
- [ ] `detect_caveats`: testa disparo dos novos caveats (31% sem `campus` no Lattes, 93 currículos, pesquisadores ativos CNPq) e garante que `SELECT ano FROM vfact_producao_cientifica_resolved` **não** dispara falso positivo de `ano`, enquanto `WHERE ano = 2025` ou `GROUP BY ano` dispara quando pertinente.
- [ ] `answer_from_rows`: confirma envio do `explanation` (resumo de filtros) no contexto de síntese.
- [ ] Diagnóstico determinístico de `0` linhas: confirma saída informativa sem invocar LLM.
- [ ] `mcp_tool_node`: simula exceção `503 UNAVAILABLE` e confirma propagação via `llm_error_message`.
- [ ] `PREVIEW_ROWS`: confirma até 15 linhas respeitando `MAX_MESSAGE_CHARS = 1500`.
- [ ] `make test-core` e `make test-mcp`.

### Testes Manuais
- [ ] Validar no `make desktop`: consulta com `0` linhas (com sugestão útil), consulta sobre produções científicas sem filtro de `ano` (sem caveat falso positivo), ranking objetivo explicando o critério aplicado e follow-up referenciando o 8º–12º item de uma tabela anterior.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Integrar `explanation` (resumo de filtros) ao `answer_from_rows`, adicionar novos `detect_caveats` e corrigir o falso positivo de `ano` no Lattes em `tool.py`
- [ ] **[TASK-002]** Implementar diagnóstico determinístico de `0` linhas em `tool.py` (sem LLM extra)
- [ ] **[TASK-003]** Corrigir propagação de erros de API/provedor (ex.: `503`) no `mcp_tool_node` (`orchestrator/graph.py`) para `llm_error_message`
- [ ] **[TASK-004]** Ampliar `PREVIEW_ROWS` de `5` para `15` respeitando `MAX_MESSAGE_CHARS = 1500`
- [ ] **[TASK-005]** Adicionar/atualizar testes unitários (`make test-core`, `make test-mcp`) + checkpoint manual final no `make desktop` com a usuária

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao (`KD03` respeitada, zero chamada extra de LLM em `0` linhas)
- [ ] Decisao sobre Spec e Contract registrada
- [ ] Testes unitarios e de integracao passando (`make test-core`, `make test-mcp`)
- [ ] Validacao manual aprovada pela usuaria no `make desktop`
- [ ] Commit isolado da Etapa 5 na branch `feat/acuracia-sql-rules-por-fato`
