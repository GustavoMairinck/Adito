# User Story: [US-ADM-04] Remoção dos RPCs `admin.trainings.*` e Simplificação de `admin.system_status` no Núcleo Python

**Epic:** EPIC-16 — Padronização de Dropdowns, Cancelamento Seguro e Unificação de Configurações
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (Vertical Slice 3 — Backend)
**Story Points:** 3
**Sprint:** A definir
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** mantenedor do Adito
**Eu quero** remover os 4 endpoints RPC da funcionalidade descontinuada de Base de Conhecimento (`admin.trainings.list`, `admin.trainings.create`, `admin.trainings.delete` e `admin.trainings.retrain`) e limpar as métricas obsoletas de `admin.system_status`
**Para que** o núcleo Python não carregue endpoints mortos nem métricas incorretas/Linux-only (`/proc/uptime`, contagens de RAG) e entregue dados limpos e reais para a nova aba **Sistema**.

### Contexto Adicional

A gestão manual de itens da Base de Conhecimento não será mais utilizada no Adito. Os RPCs `admin.trainings.*` serão removidos, mantendo intactos nos bastidores a tabela `knowledge_knowledgeitem`, `index_contexto()` e `query_extractor.py` para que `admin.bootstrap` (*Carregar e indexar contextos* com `$cancel` cooperativo) e o chat sigam funcionando normalmente.

- **Origem:** `Adito/docs/discovery/unificacao-configuracoes-administracao.md` e `Adito/docs/requirements/unificacao-configuracoes-administracao.md`
- **Requisitos cobertos:** `FR09`, `FR10`, `BR01`, `NFR01`, `NFR04`, `A01`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Remoção dos RPCs `admin.trainings.*`):** Os métodos `admin.trainings.list`, `admin.trainings.create`, `admin.trainings.delete` e `admin.trainings.retrain` (bem como validadores/helpers exclusivos em `rpc/admin.py`) são removidos; chamar qualquer um deles via `dispatch` retorna 404 (`Método desconhecido`).
- [x] **Criterio 2 (Simplificação de `admin.system_status`):** `admin.system_status` deixa de ler `/proc/uptime`, deixa de consultar `knowledge_knowledgeitem` (`vectorRows`, `trainedDdl`, `trainedDoc`, `trainedExamples`, `lastTraining`) e deixa de retornar o bloco `embeddings` de RAG, mantendo `services` (`app.db` e `dados.db` com status/caminho/latência) e `systemStats.version`.
- [x] **Criterio 3 (Preservação de `admin.bootstrap` e do chat):** `admin.bootstrap` (com cancelamento cooperativo `$cancel`), `admin.contextos`, `admin.query_executions`, `knowledge_knowledgeitem`, `index_contexto()` e `query_extractor.py` permanecem intactos e funcionais.
- [x] **Criterio 4 (Testes Python verdes):** Testes exclusivos de `admin.trainings.*` são removidos de `core/tests.py`, testes de `admin.system_status` enxuto e de cancelamento cooperativo em `admin.bootstrap`/`index_contexto`/`update_text_embeddings` passam na suíte completa `python -m unittest core.tests`.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** `1`
- **Justificativa do nivel:** Remoção controlada de endpoints internos locais (`admin.trainings.*`) e simplificação do payload local de `admin.system_status`, sem novos contratos externos.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Escopo estritamente delimitado em `FR09`, `FR10` e `BR01`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** RPC interno desktop consumido apenas pela própria interface Vue no mesmo PR.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** Padrão RPC existente (`404` para método desconhecido, `499` para `$cancel`).
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/rpc/admin.py`
  - `Adito/app/backend/nucleo/core/tests.py`
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

- **Componentes afetados:** `rpc/admin.py` e `core/tests.py`.
- **Database changes:** Nenhuma alteração de schema (`knowledge_knowledgeitem` mantida para uso interno).
- **Dependencias:** Nenhuma.

---

## Plano de Testes

- [x] `core.tests`: `admin.trainings.{list,create,delete,retrain}` retornam `404`.
- [x] `core.tests`: `admin.system_status` retorna `services` (`app.db`, `dados.db`) e `systemStats.version`, sem `uptime`, `vectorRows`, `lastTraining` ou `embeddings`.
- [x] `core.tests`: `admin.bootstrap` (incluindo cancelamento cooperativo via `$cancel`), `index_contexto` e `update_text_embeddings` seguem verdes.

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Testes unitarios Python passando (`unittest core.tests`)
- [x] Documentacao atualizada
