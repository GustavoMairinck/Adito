# User Story: [US-BI-02] Rules por fato (`rules/*.md`), `semantic_dictionary.json`, `PALAVRAS_VAZIAS` e auditoria de contradições

**Epic:** EPIC-23 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 2A / Vertical Slice 2)*  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Em Revisão (Review)  
**Behavior Change Esperado:** YES  

---

## Historia

**Como** usuária e desenvolvedora do Adito  
**Eu quero** substituir o `rules.md` monolítico por `rules/core.md` + 8 arquivos `rules/<view>.md` (1 por fato), introduzir `semantic_dictionary.json`, remover cargos genéricos da busca cega do `value_resolver` e auditar/corrigir contradições em `examples.json` e nos módulos auxiliares — **sem alterar ainda a ordem do grafo nem adicionar chamada extra de LLM**  
**Para que** o ganho de clareza semântica e regras de negócio (`BR01`–`BR10`) seja validado de forma isolada antes de mexer no roteamento do grafo.

### Contexto Adicional

- **Por que esta etapa é separada da Etapa 2B (`US-BI-03`):** permite medir e validar integralmente o impacto das novas regras por fato, dicionário semântico, `PALAVRAS_VAZIAS` e exemplos limpos sem misturar o risco de inversão do grafo nem a nova chamada curta de LLM do `context_selector`.
- **Pré-requisito humano obrigatório durante a implementação:** antes de finalizar/gravar definitivamente `rules/core.md`, os 8 `rules/<view>.md` e `semantic_dictionary.json`, apresentar o conteúdo proposto à usuária para revisão e aprovação.
- **Rastreabilidade:** `FR04`, `FR06`, `FR07`, `BR01`–`BR10`, `NFR01`, `NFR03`–`NFR05`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Rules modulares por fato):** `Adito/app/contexts/pesquisa-extensao-ifes/` substitui `rules.md` único por `rules/core.md` + 8 arquivos `rules/<view>.md` (1 por fato), aprovados pela usuária.
- [x] **Criterio 2 (`semantic_dictionary.json`):** criado com as 3 seções aprovadas (`padroes_multiview`, `sinonimos_valores` escopados por view/coluna incluindo masculino/feminino e plurais de `papel_membro`, `FAPES`/`mestrado`/`doutorado` escopados por view e `"ações afirmativas"` escopado em `vfact_orientacao_bolsa_resolved.programa_fomento`, e `papeis_pessoa` usando `id_pessoa_*` conforme `BR05`), aprovado pela usuária.
- [x] **Criterio 3 (Formato único modular em `core/contexts.py`):** `core/contexts.py` lê `rules/core.md` + `rules/<view>.md` e `semantic_dictionary.json` *(nota: por decisão explícita da usuária em `US-BI-03`, o fallback legado para `rules.md`/`sinonimos.json` foi removido para manter formato único sem código morto)*.
- [x] **Criterio 4 (`PALAVRAS_VAZIAS` no `value_resolver.py`):** cargos/papéis genéricos entram em `PALAVRAS_VAZIAS` para impedir falso match por embedding; `vfact_extensao_participacao_resolved` adicionada a `_MULTI_CAMPUS_VIEWS`; `value_resolver.py` lê sinônimos de `semantic_dictionary.json`.
- [x] **Criterio 5 (`examples.json` e auditoria de contradições):** 43 exemplos limpos em `examples.json` respeitam 100% de `BR01`–`BR10`; contradições eliminadas em `sql_validator.py`, `tool.py`, `core/contexts.py` (`BASE_SQL_RULES`) e `ExplorarDadosView.vue` (`friendlyNames`).
- [x] **Criterio 6 (Grafo preservado nesta etapa):** `bi_agent/graph.py` e o Orquestrador preservados nesta etapa (isolado para `US-BI-03`).
- [x] **Criterio 7 (Testes de integridade semântica e checkpoint manual):** suíte automática valida `rules/`, `semantic_dictionary.json` e `examples.json` contra `dados.db`; `make test-core`, `make test-mcp` e frontend passam 100% (commit `a7898bb`).

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Refatora regras de contexto, dicionário semântico, exemplos e guards de validação sem alterar contratos RPC externos nem a topologia de agentes.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Regras de negócio (`BR01`–`BR10`) e blueprint de cada arquivo já estão consolidados em `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Sem alteração de contratos HTTP/RPC.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/contexts/pesquisa-extensao-ifes/rules/core.md`, `Adito/app/contexts/pesquisa-extensao-ifes/rules/vfact_*.md` (8 arquivos), `Adito/app/contexts/pesquisa-extensao-ifes/semantic_dictionary.json`, `Adito/app/contexts/pesquisa-extensao-ifes/examples.json`, `Adito/app/backend/nucleo/core/contexts.py`, `Adito/app/backend/nucleo/agents/config.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/value_resolver.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/sql_validator.py`, `Adito/app/backend/nucleo/agents/bi_agent/tool.py`, `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`, testes em `Adito/app/backend/nucleo/`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- **Prefix caching (`NFR01`):** manter `[BASE_SQL_RULES + rules/core.md]` fixo no início do prompt do `sql_generator`, seguido das `rules/<view>.md` selecionadas.
- **Compatibilidade transitória:** enquanto `US-BI-03` não entrar, o carregador de contexto continua entregando as `rules/<view>.md` correspondentes às views ativas para o fluxo atual do `bi_agent` sem quebrar nada.
- **Sem `Co-authored-by` e sem tocar em `rules.md` antigo após migração validada:** remover `rules.md` e `sinonimos.json` do contexto `pesquisa-extensao-ifes` apenas quando `core/contexts.py` + testes estiverem verdes com a nova estrutura (mantendo retrocompatibilidade para outros contextos).

### Dependencias
- [x] `US-BI-01` concluída e validada manualmente no `make desktop` (colunas `natureza`, `categoria_bolsa_produtividade` e `'Sem Agência Financiadora'` já existentes no `dados.db`).

### Consideracoes de Performance
- Nenhuma chamada adicional de LLM é introduzida nesta etapa; `rules/core.md` + `rules/<view>.md` mantêm prompt compacto (~25–35 linhas por fato).

---

## Plano de Testes

### Testes Unitarios
- [x] Novo teste de integridade semântica verificando que todas as views/colunas/valores citados em `semantic_dictionary.json`, `rules/<view>.md` e `examples.json` existem no `dados.db` real e que todos os SQLs de `examples.json` passam no `sql_validator` e executam sem erro.
- [x] Testes unitários para `PALAVRAS_VAZIAS` (garantir que `"professor"`, `"docente"`, `"aluno"`, `"servidor"` não disparam match em `equipe_execucao.papel_membro`), `core/contexts.py` (novo layout + retrocompatibilidade) e `sql_validator.py`.
- [x] `make test-core` e `make test-mcp`.

### Testes Manuais
- [x] Testar no `make desktop` perguntas representativas das regras `BR01`–`BR10` (projetos no campus Serra, investimento do IFES em bolsa, professor de maior relevância em IA, participação em projetos de extensão separando Público Atendido e Equipe de Execução, pesquisadores + bolsa DT, último ano vs último ano disponível).

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Redigir e submeter à aprovação da usuária o conteúdo exato de `rules/core.md`, dos 8 `rules/<view>.md` e de `semantic_dictionary.json`
- [x] **[TASK-002]** Atualizar `core/contexts.py` (suporte a `rules/` + `semantic_dictionary.json` com retrocompatibilidade) e `agents/config.py`
- [x] **[TASK-003]** Atualizar `value_resolver.py` (`PALAVRAS_VAZIAS`, `_MULTI_CAMPUS_VIEWS`, leitura de `semantic_dictionary.json`) e `sql_validator.py`
- [x] **[TASK-004]** Alinhar `examples.json`, `tool.py` (rótulos + `_HETEROGENEOUS_GROUP_COLS`) e `ExplorarDadosView.vue` (auditoria de contradições)
- [x] **[TASK-005]** Criar testes de integridade semântica contra `dados.db`, rodar `make test-core` e `make test-mcp` + checkpoint manual com a usuária

---

## Definition of Done Checklist

- [x] Conteúdo de `rules/core.md`, 8 `rules/<view>.md` e `semantic_dictionary.json` aprovado pela usuária
- [x] Codigo implementado conforme criterios de aceitacao (sem alterar ordem do grafo nem adicionar chamada de LLM)
- [x] Decisao sobre Spec e Contract registrada
- [x] Testes unitarios e de integridade semantica passando (`make test-core`, `make test-mcp`)
- [x] Validacao manual aprovada pela usuaria no `make desktop`
- [x] Commit isolado da Etapa 2A na branch `feat/acuracia-sql-rules-por-fato`
