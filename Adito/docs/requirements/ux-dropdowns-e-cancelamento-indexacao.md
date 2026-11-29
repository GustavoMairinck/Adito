# Requirements — Padronização de Dropdowns e Cancelamento Seguro na Administração

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/ux-dropdowns-e-cancelamento-indexacao.md`
**Classificacao de Processo:** NORMAL PROCESS

## Intent Summary
Entregar consistência visual e de acessibilidade em todos os seletores (`<select>`) do Adito (alinhados ao padrão de cores do `ProviderSelect.vue`) e garantir controle operacional seguro sobre as operações longas da Administração (`Wipe & Retrain` e `Carregar e indexar contextos`), com confirmação prévia, cancelamento cooperativo real no backend (preservando a integridade do `app.db`) e proteção contra saída acidental da tela.

## Functional Requirements
- **FR01** — Criar um componente genérico reutilizável de seleção (`AppSelect.vue` em `Adito/app/frontend-vue/src/common/components/`) seguindo o padrão visual e de cores do `ProviderSelect.vue` (tema claro e escuro, borda/anel de foco na cor da marca, destaque de opção selecionada e hover, seta animada, estados `disabled` e `placeholder`, e variantes de tamanho `default` e `compact`).
- **FR02** — O `AppSelect.vue` deve renderizar o menu de opções via `Teleport` com posicionamento dinâmico em relação ao gatilho (incluindo inversão automática para cima quando faltar espaço abaixo na viewport e fechamento/reposicionamento em eventos de `scroll` e `resize`), evitando corte visual em modais e containers com `overflow-hidden`.
- **FR03** — O `AppSelect.vue` deve suportar navegação completa por teclado (`ArrowDown`, `ArrowUp`, `Home`, `End`, `Enter`, `Space`, `Escape`), fechamento ao clicar fora, restauração de foco ao gatilho e atributos ARIA (`role="combobox"`, `role="listbox"`, `role="option"`, `aria-expanded`, `aria-selected`, associação com `<label>` via `id`/`labelledBy`).
- **FR04** — Substituir todos os **13 `<select>` nativos** do aplicativo pelo `AppSelect.vue`, preservando `v-model` (valores `string`, `number` e `null`/vazio), rótulos e eventos (`update:modelValue`/`change`):
  - Administração: filtro de contexto em `AdminView.vue` (1) e contexto em `AddTrainingModal.vue` (1);
  - Chat: `ContextoSelector.vue` (1);
  - Dashboard: `FilterBar.vue` (3) e modal de edição de widget em `MeuDashboardView.vue` (3);
  - Explorar Dados: `FilterPanel.vue` (1) e `ExplorarDadosView.vue` (3).
- **FR05** — Adicionar `ConfirmModal` **antes de iniciar** a operação **Carregar e indexar contextos** (`admin.bootstrap`) em `AdminView.vue`, informando que os contextos serão recarregados/validados e reindexados preservando itens manuais (alinhado ao comportamento já existente em `Wipe & Retrain`).
- **FR06** — Exibir um botão **Cancelar** durante a execução tanto de `Wipe & Retrain` quanto de `Carregar e indexar contextos` em `AdminView.vue`.
- **FR07** — Ao clicar em **Cancelar** durante a execução, abrir um `ConfirmModal` solicitando confirmação explícita antes de interromper a operação; caso a operação conclua naturalmente enquanto esse modal estiver aberto, o modal deve fechar automaticamente sem exibir erro falso.
- **FR08** — Ao confirmar o cancelamento, o frontend deve abortar a chamada RPC ativa via `AbortSignal` (`$cancel` em `common/api/core.ts`), encerrar o estado de carregamento, exibir feedback claro (*"Operação cancelada pelo usuário"*), recarregar os dados exibidos da tela e registrar a entrada com status cancelado no histórico de carregamento em *Contextos de dados*.
- **FR09** — Adaptar os handlers RPC `admin.trainings.retrain` e `admin.bootstrap` (e internamente `index_contexto` em `core/contexts.py` e `update_text_embeddings` em `analytics_index/services.py`) para suportar cancelamento cooperativo via `threading.Event` integrado ao `$cancel` de `rpc/server.py`, checando cancelamento antes de cada contexto, antes de cada chamada de embedding do RAG, antes da transação SQLite e antes de cada lote de embeddings de valores textuais, retornando cancelamento (`499`) sem disparar novas chamadas de API.
- **FR10** — Implementar guarda de navegação (`onBeforeRouteLeave`) em `AdminView.vue` para abrir modal de confirmação caso o usuário tente sair da rota `/admin` durante uma indexação em andamento; se o usuário confirmar a saída, disparar `$cancel` automaticamente antes de concluir a navegação (com limpeza defensiva também em `onBeforeUnmount`).

## Business / Domain Rules
- **BR01** — Itens manuais da Base de Conhecimento (`metadata.source = "admin_panel"`) nunca podem ser removidos por `Wipe & Retrain`, `Carregar e indexar contextos` nem por um cancelamento no meio dessas operações.
- **BR02** — `Wipe & Retrain` e `Carregar e indexar contextos` são mutuamente exclusivos na interface: enquanto uma das duas operações estiver em execução, o acionamento da outra deve ficar bloqueado.
- **BR03** — Cancelar durante o cálculo de embeddings do RAG (antes de `with db.transaction():`) deve manter o estado anterior do contexto 100% intacto no `app.db`; cancelar durante `update_text_embeddings` ou entre contextos deve manter os lotes/contextos já confirmados íntegros, sem gravação corrompida ou parcial dentro de uma transação.
- **BR04** — Nenhuma escrita pendente no SQLite deve ser iniciada após o `cancel_event` ter sido sinalizado.
- **BR05** — `ProviderSelect.vue` permanece como componente especializado de provedores de IA (mantendo seus ícones e badges de chave/em uso), compartilhando a mesma linguagem visual do `AppSelect.vue`.

## Non-Functional Requirements
- **NFR01 (Sem novas dependências):** A implementação deve usar exclusivamente dependências já presentes no repositório (Vue 3, Vue Router, Tailwind CSS, Lucide icons, RPC/Tauri e Python/SQLite), respeitando a Regra 6 do `AGENTS.md`.
- **NFR02 (Consistência de tema e acessibilidade):** `AppSelect.vue` deve respeitar os tokens de tema claro e escuro do Adito (`--brand-primary`, `--conv-selected`, `--conv-hover`, `bg-surface`, `border-border-subtle`, `#68d388` no dark mode), com contraste adequado, foco visível e operação integral por teclado.
- **NFR03 (Resposta imediata ao cancelamento):** Após confirmação do cancelamento pelo usuário, o frontend deve emitir `$cancel` imediatamente e o backend não deve iniciar nenhuma nova requisição externa de embedding após o ponto de checagem atual.
- **NFR04 (Qualidade e não-regressão):** Incluir testes automatizados (Vitest para `AppSelect.vue` e fluxos de `AdminView.vue`; `unittest` para cancelamento cooperativo e integridade do `app.db` em `admin.py`/`contexts.py`/`services.py`) mantendo a suíte existente verde.

## User Scenarios

### Main flow
1. **Seleção padronizada:** Usuário abre Administração, Chat, Dashboard ou Explorar Dados (em tema claro ou escuro), clica em qualquer dropdown (ou navega com `Tab`/`ArrowDown`/`Enter`) e seleciona uma opção sem cortes visuais mesmo dentro de modais.
2. **Início confirmado e cancelamento seguro:** Administrador abre `/admin`, clica em **Carregar e indexar contextos** (ou **Wipe & Retrain**), confirma no modal inicial; enquanto roda, decide parar, clica em **Cancelar**, confirma no modal de cancelamento; o frontend envia `$cancel`, o backend interrompe antes do próximo embedding/lote sem corromper o `app.db` e a tela mostra *"Operação cancelada pelo usuário"*.
3. **Proteção ao sair da página:** Com a indexação em andamento, administrador clica em **Chat** na sidebar; um modal pergunta se deseja sair e cancelar a indexação; se clicar em permanecer, a indexação continua; se confirmar saída, o `$cancel` é enviado e a navegação conclui.

### Alternative / Error / Edge cases
- **Conclusão durante o modal de cancelamento:** Usuário clica em **Cancelar** e, enquanto o modal está aberto, a indexação finaliza com sucesso — o modal fecha automaticamente e o resultado normal de sucesso é exibido (sem erro falso).
- **Cancelamento durante chamada HTTP em voo:** A chamada HTTP de embedding já enviada pode levar instantes para retornar na thread Python; ao retornar, o `cancel_event` impede qualquer gravação no SQLite e impede novas chamadas.
- **Dropdown próximo à borda inferior da tela/modal:** Menu abre invertido para cima mantendo toda a lista visível e rolável (`max-h`).
- **Provedor sem suporte a embeddings / chave ausente:** Comportamento existente preservado (`Wipe & Retrain` desabilitado; `Carregar e indexar contextos` carrega/valida contextos sem indexar embeddings).
- **Concorrência entre abas do `/admin`:** Usuário inicia `Carregar e indexar contextos`, troca para a aba *Base de conhecimento* dentro de `/admin` — botão `Wipe & Retrain` aparece bloqueado enquanto a outra operação estiver ativa (e vice-versa).

## Business / Domain Context
- O Adito é um app desktop local (Tauri + Vue 3 + núcleo Python local via RPC stdin/stdout com SQLite `app.db` e `dados.db`).
- A indexação gera chamadas pagas/limitadas por cota à API de embeddings do provedor BYOK configurado (ex.: Gemini, OpenAI, Mistral).

## Technical Context & Constraints
- **Frontend:** `Adito/app/frontend-vue/src/` (Vue 3 `<script setup>`, TypeScript, Tailwind CSS, Vitest). Referência visual em `modules/settings/components/ProviderSelect.vue` e posicionamento via `Teleport` similar ao menu de exportação em `ChatMessageBubble.vue`.
- **RPC Client:** `common/api/core.ts` já aceita `AbortSignal` e chama `invoke('core_cancel', { id })`, rejeitando com `CoreError(499, ..., 'canceled')` / `name === 'CanceledError'`.
- **Backend RPC:** `Adito/app/backend/nucleo/rpc/server.py` recebe `$cancel` e cancela a `asyncio.Task` correspondente; `rpc/chat.py` já estabelece o padrão de passar `cancel_event = threading.Event()` para código síncrono rodado em thread e capturar `asyncio.CancelledError` definindo `cancel_event.set()`.
- **Indexação:** `admin.trainings.retrain` e `admin.bootstrap` em `rpc/admin.py` chamam `index_contexto()` (`core/contexts.py`) e `update_text_embeddings()` (`analytics_index/services.py`), que atualmente são síncronos sem parâmetro de cancelamento.

## Quality Attributes
- **Reliability:** Garantir que cancelamentos em qualquer fase não corrompam transações SQLite nem removam itens manuais do RAG.
- **Usability & Accessibility:** Paridade visual com a marca em claro/escuro e controle completo por teclado em todos os 13 seletores.
- **Maintainability:** Centralizar o dropdown estilizado em 1 único componente reutilizável (`AppSelect.vue`), eliminando estilos ad-hoc duplicados em 7 arquivos.
- **Testability:** Permitir testar cancelamento cooperativo de forma determinística usando `embedder` falso e `threading.Event` já acionado nos testes Python, e mocks de `core` / `AbortSignal` nos testes Vitest.

## Assumptions
- **A01** — `ConfirmModal.vue` existente será reutilizado nos modais de confirmação prévia, confirmação de cancelamento e confirmação de saída de rota (aceitando ajuste leve/opcional de variante visual se necessário, sem quebrar chamadores atuais).
- **A02** — Não haverá barra de progresso percentual via stream RPC nesta entrega; o estado em andamento usa indicador de carregamento + botão **Cancelar**.
- **A03** — O histórico de carregamento na aba *Contextos de dados* permanece armazenado em `localStorage` (`adito_etl_logs`), passando a suportar também entradas com status `cancelled`.

## Out of Scope
- Confirmação ao remover chave de API em `ConfiguracoesView.vue` (já implementada via `ConfirmModal`).
- Campo de busca/filtro interno dentro de `AppSelect.vue`.
- Alteração estrutural de `ProviderSelect.vue`.
- Execução em background após o usuário sair de `/admin`.
- Unificação dos botões `Wipe & Retrain` e `Carregar e indexar contextos` ou migração do histórico de carga para `app.db`.

## Open Questions
- Nenhuma pergunta bloqueante em aberto.

## Key Decisions Proposed
1. **Componente único `AppSelect.vue` com `Teleport`:** cobre todos os 13 `<select>` em 4 módulos mantendo `ProviderSelect.vue` especializado e visualmente alinhado.
2. **Cancelamento cooperativo no padrão de `rpc/chat.py`:** `admin.bootstrap` e `admin.trainings.retrain` viram handlers `async` que delegam o trabalho síncrono a thread com `cancel_event = threading.Event()` e sinalizam `cancel_event.set()` ao receber `asyncio.CancelledError` (`$cancel`).
3. **Semântica de integridade em cancelamento:** antes da transação do RAG nada muda no banco; durante `update_text_embeddings` os lotes já gravados permanecem íntegros e nenhum lote/escrita adicional é iniciado após o cancelamento.
4. **Proteção de saída de rota via `onBeforeRouteLeave`:** evita processos órfãos gastando cota silenciosamente após o usuário navegar para outra tela.

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado sem alterações no Checkpoint R1.

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
