# User Story: [US-ADM-02] Cancelamento Cooperativo Real no Núcleo Python (`$cancel`) para `Wipe & Retrain` e `Carregar e indexar contextos`

**Epic:** EPIC-18 — Padronização de Dropdowns e Cancelamento Seguro na Administração
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (Vertical Slice 2)
**Story Points:** 3
**Sprint:** A definir
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** administrador do Adito
**Eu quero** que o núcleo Python interrompa de verdade as operações `admin.trainings.retrain` (`Wipe & Retrain`) e `admin.bootstrap` (`Carregar e indexar contextos`) ao receber o comando RPC `$cancel`
**Para que** novas chamadas à API de embeddings sejam interrompidas imediatamente (economizando cota) e o banco `app.db` permaneça íntegro sem gravações corrompidas.

### Contexto Adicional

O protocolo RPC em [server.py](../../app/backend/nucleo/rpc/server.py) já suporta `{"method": "$cancel", "params": {"id": ...}}` cancelando a `asyncio.Task` correspondente e devolvendo erro `499 ("Cancelado.")`, padrão já aplicado com sucesso no chat em [chat.py](../../app/backend/nucleo/rpc/chat.py) via `threading.Event`. Porém, `admin.trainings.retrain` e `admin.bootstrap` em [admin.py](../../app/backend/nucleo/rpc/admin.py) são síncronos e executam loops de embeddings em `index_contexto()` e `update_text_embeddings()` sem verificar cancelamento.

- **Origem:** `Adito/docs/discovery/ux-dropdowns-e-cancelamento-indexacao.md` e `Adito/docs/requirements/ux-dropdowns-e-cancelamento-indexacao.md`
- **Requisitos cobertos:** `FR09`, `BR01`, `BR03`, `BR04`, `NFR01`, `NFR03`, `NFR04`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Handlers RPC assíncronos com `$cancel`):** `admin.trainings.retrain` e `admin.bootstrap` em `rpc/admin.py` passam a ser handlers `async` que criam um `cancel_event = threading.Event()`, executam a lógica bloqueante em thread (`asyncio.to_thread`) e, ao capturar `asyncio.CancelledError`, acionam `cancel_event.set()` e propagam `asyncio.CancelledError` para o `rpc/server.py` devolver status `499`. *(Nota Slice 3: `admin.trainings.retrain` foi posteriormente removido em `US-ADM-04`, mantendo-se `admin.bootstrap` com o mesmo mecanismo `$cancel`.)*
- [x] **Criterio 2 (Pontos de checagem cooperativos):** `admin.bootstrap`, `index_contexto()` (`core/contexts.py`) e `update_text_embeddings()` (`analytics_index/services.py`) aceitam `cancel_event: threading.Event | None = None` e interrompem imediatamente (lançando `IndexacaoCancelada`) quando `cancel_event.is_set()`:
  - antes de iniciar cada contexto no loop;
  - antes de cada chamada de embedding dos itens do RAG (`ddl`, `doc`, `query_example`) e antes de re-embedar itens manuais;
  - imediatamente antes de abrir `with db.transaction():` em `index_contexto()`;
  - antes de cada tabela e de cada lote de embeddings em `update_text_embeddings()` (e antes de gravar o lote no SQLite).
- [x] **Criterio 3 (Integridade do `app.db` e preservação de itens manuais):**
  - Se o cancelamento ocorrer durante a geração de embeddings do RAG (antes da transação), nenhum registro existente do contexto em `knowledge_knowledgeitem` ou `analytics_text_embedding` é alterado;
  - Se o cancelamento ocorrer durante `update_text_embeddings` ou entre contextos, os lotes/contextos já gravados permanecem íntegros e nenhuma nova escrita SQLite é iniciada após `cancel_event.is_set()`;
  - Itens manuais (`metadata.source = "admin_panel"`) nunca são removidos em nenhum cenário.
- [x] **Criterio 4 (Parada imediata de chamadas à API):** Após `cancel_event.set()`, o backend não inicia nenhuma chamada adicional a `embedder.embed_query(...)` ou `embedder.embed_documents(...)`.
- [x] **Criterio 5 (Testes automatizados e não-regressão):** Testes `unittest` determinísticos (com `embedder` falso acionando `cancel_event` no meio do processo) cobrem cancelamento em `index_contexto` (antes da transação), em `update_text_embeddings` (entre lotes) e em `admin.bootstrap`, além de manter toda a suíte Python existente verde.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** `1`
- **Justificativa do nivel:** Reaproveita o mecanismo `$cancel` → `499` já existente no protocolo RPC local (`rpc/server.py`, padrão `EPIC-12`), sem introduzir novo contrato de API externa.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Regra de cancelamento cooperativo já definida nos requisitos `FR09`, `BR01`, `BR03`, `BR04`, `NFR03` e no padrão existente em `rpc/chat.py`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** O contrato de request/response de `admin.bootstrap`, `admin.trainings.retrain` e `$cancel` (`499`) não é alterado.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** Erro `499` padrão de `rpc/server.py` (`{"status": 499, "data": {"detail": "Cancelado."}}`).
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/core/contexts.py`
  - `Adito/app/backend/nucleo/analytics_index/services.py`
  - `Adito/app/backend/nucleo/rpc/admin.py`
  - `Adito/app/backend/nucleo/core/tests.py`
- **Task Issues previstas:** N/A

---

## Mockups/Wireframes

N/A (story exclusivamente de backend / núcleo Python).

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `core/contexts.py` (`index_contexto`), `analytics_index/services.py` (`update_text_embeddings`, `embed_texts`), `rpc/admin.py` (`bootstrap`, `trainings_retrain`).
- **APIs necessarias:** Protocolo RPC `$cancel` já existente em `rpc/server.py`.
- **Database changes:** Nenhuma alteração de schema; garantia transacional de não-escrita após `cancel_event.is_set()`.
- **Referencias do modelo de dados:** Tabelas `knowledge_knowledgeitem`, `analytics_text_embedding` e `core_contexto` em `app.db`.
- **Erros observaveis esperados:** `status: 499`, `data: {"detail": "Cancelado."}` (gerado por `rpc/server.py` ao capturar `asyncio.CancelledError`).

### Dependencias

- [ ] Nenhuma dependência de outras stories (pode ser implementada em paralelo ou imediatamente após `US-ADM-01`).

### Consideracoes de Performance

- Checagem de `cancel_event.is_set()` é O(1) em memória; zero impacto perceptível no caminho feliz.
- Manter compatibilidade total quando `cancel_event=None` (ex.: chamadas via CLI `core/cli.py` e testes legados).

---

## Plano de Testes

### Testes Unitarios

- [ ] `index_contexto` cancelado durante embedding do 2º item do RAG: não dispara chamadas para itens restantes, lança `IndexacaoCancelada` e mantém itens anteriores (e manuais) intactos em `knowledge_knowledgeitem`.
- [ ] `update_text_embeddings` cancelado após o 1º lote: não chama `embedder` para lotes seguintes e não escreve lotes pendentes após o sinal.
- [ ] `admin.trainings.retrain` e `admin.bootstrap` cancelados via `asyncio.Task.cancel()` propagam `asyncio.CancelledError` e acionam `cancel_event`.
- [ ] Retrocompatibilidade: chamadas existentes de `admin.bootstrap` e `admin.trainings.retrain` nos testes atuais continuam passando (adaptando `call(...)` se necessário ou mantendo compatibilidade com `dispatch` async).

### Testes de Integracao

- [ ] Fluxo completo via `rpc/server.py` (`handle` de `admin.trainings.retrain` + `$cancel`) retornando resposta `{"ok": false, "error": {"status": 499, ...}}`.

### Testes de Contract

- [ ] N/A.

### Testes Manuais

- [ ] Validado em conjunto com `US-ADM-03` no app desktop.

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Adicionar suporte a `cancel_event` (e exceção `IndexacaoCancelada`) em `index_contexto()` (`core/contexts.py`) e `update_text_embeddings()` / `embed_texts()` (`analytics_index/services.py`).
  - GitHub Task Issue: N/A
  - Estimativa: 1.5h
  - Assignee: -
- [ ] **[TASK-002]** Converter `admin.bootstrap` e `admin.trainings.retrain` em `rpc/admin.py` para `async` com `threading.Event` e `asyncio.to_thread` seguindo o padrão de `rpc/chat.py`.
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: -
- [ ] **[TASK-003]** Escrever testes `unittest` de cancelamento cooperativo + integridade do `app.db` em `core/tests.py` e executar a suíte completa.
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: -

---

## IA Insights

### Sugestoes de Implementacao

- Definir um helper pequeno `_checar_cancelamento(cancel_event)` que lança `IndexacaoCancelada` quando `cancel_event is not None and cancel_event.is_set()`, reutilizável em `contexts.py`, `services.py` e `admin.py`.
- No `except asyncio.CancelledError:` do handler `async` em `rpc/admin.py`, chamar `cancel_event.set()`, registrar log informativo (`log_info`) e relançar `asyncio.CancelledError`.

### Riscos Identificados

- `core/tests.py` pode chamar handlers síncronos via helper `call()` — verificar se `call()` já suporta handlers `async` (como já faz para `chat.py`!) para garantir que os testes existentes continuem funcionando sem quebra.
- Em `admin.bootstrap` / `admin.trainings.retrain`, garantir que `except Exception` interno de contexto **não engula** `IndexacaoCancelada` (deve relançar para interromper o loop inteiro de contextos!).

### Alternativas Consideradas

- Matar a thread forçadamente — descartado em Python por risco de corromper locks do SQLite e deixar conexões abertas.

---

## Notas e Comentarios

- Esta story fornece a fundação segura consumida por `US-ADM-03`.

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Spec, Contract e BDD foram atualizados quando aplicavel
- [ ] Gates opcionais executados ou dispensados com justificativa
- [ ] Error handling observavel segue o padrao compartilhado quando aplicavel
- [ ] Code review aprovado
- [ ] Testes unitarios com cobertura adequada
- [ ] Testes de integracao e contract passando
- [ ] Documentacao atualizada
- [ ] Build/CI passando
- [ ] `Behavior change` documentado no PR
- [ ] Aprovacao do Product Owner
