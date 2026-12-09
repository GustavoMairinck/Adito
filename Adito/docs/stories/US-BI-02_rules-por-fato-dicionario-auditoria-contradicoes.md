# User Story: [US-BI-02] Rules por fato (`rules/*.md`), `semantic_dictionary.json`, `PALAVRAS_VAZIAS` e auditoria de contradições

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 2A / Vertical Slice 2)*  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Backlog  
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

- [ ] **Criterio 1 (Rules modulares por fato):** `Adito/app/contexts/pesquisa-extensao-ifes/` substitui `rules.md` único por `rules/core.md` (~30–35 linhas, contendo `BR08`, `BR09` com 3 faixas temporais e trava `ano <= ano_atual`, regra de campus, nomenclatura `BR10`, proibição de `INTERSECT`/`EXCEPT` e armadilha dos 93 currículos) + 8 arquivos `rules/<view>.md` (~25–35 linhas cada, estrutura fixa: O que representa/Grão → Colunas críticas → Regras inquebráveis → Joins), aprovados pela usuária.
- [ ] **Criterio 2 (`semantic_dictionary.json`):** criado com as 3 seções aprovadas (`padroes_multiview`, `sinonimos_valores` escopados por view/coluna incluindo masculino/feminino e plurais de `papel_membro`, `FAPES`/`mestrado`/`doutorado` escopados por view e `"ações afirmativas"` escopado em `vfact_orientacao_bolsa_resolved.programa_fomento`, e `papeis_pessoa` usando `id_pessoa_*` conforme `BR05`), aprovado pela usuária.
- [ ] **Criterio 3 (Retrocompatibilidade em `core/contexts.py`):** `core/contexts.py` passa a ler `rules/core.md` + `rules/<view>.md` e `semantic_dictionary.json` quando presentes, mantendo suporte intacto a contextos que usem `rules.md` único ou `sinonimos.json`.
- [ ] **Criterio 4 (`PALAVRAS_VAZIAS` no `value_resolver.py`):** cargos/papéis genéricos (`professor`, `professora`, `professores`, `docente`, `docentes`, `servidor`, `servidores`, `funcionario`, `funcionarios`, `discente`, `discentes`, `aluno`, `alunos`, `estudante`, `estudantes`, `coordenador`, `orientador`, `membro`, `participante`) entram em `PALAVRAS_VAZIAS` para impedir falso match por embedding (ex.: `"professor"` → `equipe_execucao.papel_membro='PROFESSOR(A)'`); `vfact_extensao_participacao_resolved` é adicionada a `_MULTI_CAMPUS_VIEWS`; `value_resolver.py` lê sinônimos de `semantic_dictionary.json`.
- [ ] **Criterio 5 (`examples.json` e auditoria de contradições):** todos os exemplos de `examples.json` respeitam 100% de `BR01`–`BR10` (incluindo `GROUP BY natureza`, `categoria_bolsa_produtividade`, `COUNT(DISTINCT id_acao)` em `equipe_execucao`, `LEFT JOIN` com `pesquisador_curriculo`, participação separada Público Atendido × Equipe de Execução, papéis via `id_pessoa_*` e aliases naturais em vez de `"frente"`); auditoria completa elimina contradições em `sql_validator.py` (revisar `check_tipo_acao_projeto_guard` e remover `vfact_extensao_participacao_resolved` de `_SINGLE_CAMPUS_VIEWS`), `tool.py` (rótulos `"Ações"`/`"Equipe de Execução"` e `_HETEROGENEOUS_GROUP_COLS` com `categoria`/`tipo_atuacao`/`origem`), `agents/config.py` (`BASE_SQL_RULES`) e `ExplorarDadosView.vue` (`friendlyNames`).
- [ ] **Criterio 6 (Grafo preservado nesta etapa):** `bi_agent/graph.py` e o Orquestrador **não** sofrem inversão de ordem nem ganham nova chamada de LLM nesta etapa (mudança isolada para `US-BI-03`).
- [ ] **Criterio 7 (Testes de integridade semântica e checkpoint manual):** suíte automática valida todos os arquivos de `rules/`, `semantic_dictionary.json` e `examples.json` contra o `dados.db` real; `make test-core`, `make test-mcp` e testes de frontend passam 100%, seguido de parada obrigatória para validação manual no `make desktop` antes do commit da Etapa 2A.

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
- [ ] `US-BI-01` concluída e validada manualmente no `make desktop` (colunas `natureza`, `categoria_bolsa_produtividade` e `'Sem Agência Financiadora'` já existentes no `dados.db`).

### Consideracoes de Performance
- Nenhuma chamada adicional de LLM é introduzida nesta etapa; `rules/core.md` + `rules/<view>.md` mantêm prompt compacto (~25–35 linhas por fato).

---

## Plano de Testes

### Testes Unitarios
- [ ] Novo teste de integridade semântica verificando que todas as views/colunas/valores citados em `semantic_dictionary.json`, `rules/<view>.md` e `examples.json` existem no `dados.db` real e que todos os SQLs de `examples.json` passam no `sql_validator` e executam sem erro.
- [ ] Testes unitários para `PALAVRAS_VAZIAS` (garantir que `"professor"`, `"docente"`, `"aluno"`, `"servidor"` não disparam match em `equipe_execucao.papel_membro`), `core/contexts.py` (novo layout + retrocompatibilidade) e `sql_validator.py`.
- [ ] `make test-core` e `make test-mcp`.

### Testes Manuais
- [ ] Testar no `make desktop` perguntas representativas das regras `BR01`–`BR10` (projetos no campus Serra, investimento do IFES em bolsa, professor de maior relevância em IA, participação em projetos de extensão separando Público Atendido e Equipe de Execução, pesquisadores + bolsa DT, último ano vs último ano disponível).

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Redigir e submeter à aprovação da usuária o conteúdo exato de `rules/core.md`, dos 8 `rules/<view>.md` e de `semantic_dictionary.json`
- [ ] **[TASK-002]** Atualizar `core/contexts.py` (suporte a `rules/` + `semantic_dictionary.json` com retrocompatibilidade) e `agents/config.py`
- [ ] **[TASK-003]** Atualizar `value_resolver.py` (`PALAVRAS_VAZIAS`, `_MULTI_CAMPUS_VIEWS`, leitura de `semantic_dictionary.json`) e `sql_validator.py`
- [ ] **[TASK-004]** Alinhar `examples.json`, `tool.py` (rótulos + `_HETEROGENEOUS_GROUP_COLS`) e `ExplorarDadosView.vue` (auditoria de contradições)
- [ ] **[TASK-005]** Criar testes de integridade semântica contra `dados.db`, rodar `make test-core` e `make test-mcp` + checkpoint manual com a usuária

---

## Definition of Done Checklist

- [ ] Conteúdo de `rules/core.md`, 8 `rules/<view>.md` e `semantic_dictionary.json` aprovado pela usuária
- [ ] Codigo implementado conforme criterios de aceitacao (sem alterar ordem do grafo nem adicionar chamada de LLM)
- [ ] Decisao sobre Spec e Contract registrada
- [ ] Testes unitarios e de integridade semantica passando (`make test-core`, `make test-mcp`)
- [ ] Validacao manual aprovada pela usuaria no `make desktop`
- [ ] Commit isolado da Etapa 2A na branch `feat/acuracia-sql-rules-por-fato`
