# User Story: [US-ADM-03] Confirmação Prévia, Botão Cancelar com Confirmação e Guarda de Rota em `AdminView.vue`

**Epic:** EPIC-16 — Padronização de Dropdowns e Cancelamento Seguro na Administração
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
**Eu quero** confirmar antes de iniciar **Carregar e indexar contextos**, poder cancelar com confirmação qualquer indexação em andamento (`Wipe & Retrain` ou `Carregar e indexar contextos`) e ser avisado caso tente sair da tela de Administração durante o processo
**Para que** eu evite execuções acidentais, consiga parar um processo demorado sem desperdiçar cota de API e não deixe tarefas órfãs rodando ao navegar pelo app.

### Contexto Adicional

Na tela de Administração ([AdminView.vue](../../app/frontend-vue/src/modules/admin/views/AdminView.vue)), `Wipe & Retrain` já pede confirmação antes de iniciar, mas **Carregar e indexar contextos** começa no primeiro clique. Além disso, durante a execução de ambos não existe botão de cancelar, não há bloqueio mútuo entre as duas ações caso o administrador troque de aba dentro de `/admin`, nem proteção ao sair da rota `/admin`.

- **Origem:** `Adito/docs/discovery/ux-dropdowns-e-cancelamento-indexacao.md` e `Adito/docs/requirements/ux-dropdowns-e-cancelamento-indexacao.md`
- **Requisitos cobertos:** `FR05`, `FR06`, `FR07`, `FR08`, `FR10`, `BR02`, `NFR01`, `NFR03`, `NFR04`, `A01`, `A02`, `A03`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Confirmação prévia em Carregar e indexar contextos):** Clicar em **Carregar e indexar contextos** abre um `ConfirmModal` explicando que os contextos serão recarregados/validados e reindexados preservando os itens manuais; a chamada `admin.bootstrap` só inicia após confirmação explícita.
- [x] **Criterio 2 (Bloqueio de concorrência):** Enquanto **Carregar e indexar contextos** estiver em andamento, não permite disparar nova execução concorrente. *(Nota Slice 3: `Wipe & Retrain` e `AdminView.vue` foram substituídos pela unificação em `ConfiguracoesView.vue` + `SettingsContextsTab.vue` em `US-ADM-05`, preservando confirmação prévia, cancelamento cooperativo `$cancel` e guarda de rota.)*
- [x] **Criterio 3 (Botão Cancelar com confirmação durante a execução):** Enquanto **Carregar e indexar contextos** estiver rodando, um botão **Cancelar** é exibido ao lado da ação; clicar nele abre um `ConfirmModal`. Se a operação concluir naturalmente enquanto esse modal estiver aberto, o modal fecha automaticamente sem erro falso.
- [x] **Criterio 4 (Disparo de `$cancel`, feedback e histórico):** Ao confirmar o cancelamento, o frontend chama `AbortController.abort()` (enviando `$cancel` via `common/api/core.ts`), encerra o estado de carregamento, exibe feedback claro (*"Operação cancelada pelo usuário"*), recarrega contextos e registra uma entrada com status `cancelled` no histórico local (`adito_etl_logs`).
- [x] **Criterio 5 (Guarda de navegação e limpeza):** Tentar navegar para outra rota enquanto uma indexação estiver em andamento (`onBeforeRouteLeave`) abre um `ConfirmModal` avisando sobre a operação em curso; escolher permanecer mantém o usuário na tela e a operação rodando; confirmar a saída dispara `$cancel` automaticamente e conclui a navegação. O `onBeforeUnmount` também aborta defensivamente qualquer controller ainda ativo.
- [x] **Criterio 6 (Testes Vitest e não-regressão):** Testes unitários (migrados para `ConfiguracoesView.spec.ts` no Slice 3) cobrem confirmação prévia de `Carregar e indexar contextos`, botão **Cancelar** + modal de confirmação, feedback/histórico cancelado e guarda `onBeforeRouteLeave`.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** `1`
- **Justificativa do nivel:** Comportamento observável de UI/fluxo sobre o cancelamento RPC (`$cancel`) entregue na `US-ADM-02`, sem alteração de contrato externo.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Todos os fluxos, modais e casos de borda estão especificados nos requisitos `FR05`–`FR08`, `FR10`, `BR02` e validados por testes Vitest.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Consome `admin.bootstrap`, `admin.trainings.retrain` e `AbortSignal` (`$cancel`) já suportados em `common/api/core.ts`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** Tratamento explícito de `CanceledError` / `status === 499` separado de erros reais de execução.
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/frontend-vue/src/modules/admin/views/AdminView.vue`
  - `Adito/app/frontend-vue/src/modules/admin/views/__tests__/AdminView.spec.ts` (ou novo teste dedicado)
  - `Adito/app/frontend-vue/src/common/api/core.ts` (somente leitura/uso de `AbortSignal`, se já suportar integralmente)
- **Task Issues previstas:** N/A

---

## Mockups/Wireframes

Reaproveitamento direto de `ConfirmModal.vue` existente em `Adito/app/frontend-vue/src/common/components/feedback/ConfirmModal.vue` para:
1. Confirmação prévia de **Carregar e indexar contextos**;
2. Confirmação de cancelamento da operação em andamento;
3. Confirmação ao tentar sair de `/admin` durante a indexação.

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `AdminView.vue` (estado de `AbortController`, flags de execução compartilhadas `isAnyIndexingRunning`, modais de confirmação e `onBeforeRouteLeave`/`onBeforeUnmount`).
- **APIs necessarias:** `core.call('admin.trainings.retrain', ..., { signal })` e `core.call('admin.bootstrap', ..., { signal })` em `common/api/core.ts`.
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** Histórico local `adito_etl_logs` (`localStorage`) passando a aceitar `status: 'success' | 'error' | 'cancelled'`.
- **Erros observaveis esperados:** `CoreError` com `name === 'CanceledError'` / `status === 499` tratado como cancelamento intencional (não como erro crítico).

### Dependencias

- [ ] `US-ADM-02` (cancelamento cooperativo real no backend para `admin.trainings.retrain` e `admin.bootstrap`).

### Consideracoes de Performance

- Nenhuma sobrecarga perceptível; garantir limpeza do `AbortController` no `finally` de ambas as operações para evitar vazamento de referência.

---

## Plano de Testes

### Testes Unitarios

- [ ] `Carregar e indexar contextos` não dispara `admin.bootstrap` ao clicar no botão; dispara apenas após confirmar o `ConfirmModal`.
- [ ] Durante `Wipe & Retrain`, botão **Cancelar** aparece e **Carregar e indexar contextos** fica desabilitado (e vice-versa).
- [ ] Clicar em **Cancelar** abre `ConfirmModal`; confirmar aborta o `AbortSignal`, exibe *"Operação cancelada pelo usuário"* e registra `cancelled` no histórico (para `bootstrap`).
- [ ] Se a promise resolver enquanto o modal de cancelamento estiver aberto, o modal fecha automaticamente sem exibir mensagem de cancelamento ou erro.
- [ ] `onBeforeRouteLeave` bloqueia navegação pendente, abre modal de confirmação e só libera a navegação (após abortar o `AbortSignal`) quando o usuário confirma.

### Testes de Integracao

- [ ] Fluxo completo na UI contra mock de `core.ts` com promise controlada + `AbortSignal`.

### Testes de Contract

- [ ] N/A.

### Testes Manuais

- [ ] No app desktop, iniciar `Wipe & Retrain` e `Carregar e indexar contextos`, cancelar no meio, confirmar ausência de novas chamadas no log do backend e conferir que itens manuais + estado anterior do `app.db` permanecem íntegros.
- [ ] Tentar clicar em **Chat** na sidebar durante indexação e validar o modal de saída de rota.

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Adicionar `ConfirmModal` prévio em `Carregar e indexar contextos` e estado unificado de bloqueio mútuo entre `retrain` e `bootstrap` em `AdminView.vue`.
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: -
- [ ] **[TASK-002]** Integrar `AbortController` (`AbortSignal`), botão **Cancelar** + `ConfirmModal` de cancelamento (com fechamento automático em caso de conclusão simultânea), tratamento de `CanceledError`/`499`, feedback visual e status `cancelled` no histórico `adito_etl_logs`.
  - GitHub Task Issue: N/A
  - Estimativa: 1.5h
  - Assignee: -
- [ ] **[TASK-003]** Implementar `onBeforeRouteLeave` (modal de saída + `$cancel`) e limpeza em `onBeforeUnmount`, mais testes Vitest cobrindo todos os fluxos.
  - GitHub Task Issue: N/A
  - Estimativa: 1.5h
  - Assignee: -

---

## IA Insights

### Sugestoes de Implementacao

- Verificar como `common/api/core.ts` expõe `signal` no método usado por `AdminView.vue` (`core.post` / `coreCall`) para garantir que o `AbortSignal` chegue diretamente ao `invoke('core_cancel', { id })`.
- Para `onBeforeRouteLeave`, usar uma promise pendente controlada pelo `ConfirmModal` (`resolveRouteLeave(true | false)`) para uma UX 100% integrada ao visual do Adito (em vez de `window.confirm`).

### Riscos Identificados

- Se o usuário fechar a janela inteira do app desktop durante a indexação, o stdin do núcleo Python fecha e o `rpc/server.py` já cancela automaticamente todas as tasks pendentes (`server.py:108`).

### Alternativas Consideradas

- Usar `window.confirm` no `onBeforeRouteLeave` — descartado por destoar visualmente do restante da UI do Adito e por já termos `ConfirmModal.vue` pronto.

---

## Notas e Comentarios

- Conclui o Vertical Slice 2 e o `EPIC-16`.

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
