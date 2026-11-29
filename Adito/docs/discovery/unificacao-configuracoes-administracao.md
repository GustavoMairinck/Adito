# Discovery — Unificação de Configurações e Administração e Remoção da Base de Conhecimento

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (usuário + código)

## Intent
Simplificar a experiência de configuração e operação do Adito reunindo **Configurações** e **Administração** em uma única tela **Configurações** (`/configuracoes`) organizada em 4 abas focadas por domínio, removendo a funcionalidade de **Base de conhecimento** (que não será mais usada) e deixando a aba **Sistema** enxuta com dados reais (versão real do app, status dos bancos e IA em operação).

## Problem
Hoje a experiência de configuração e gestão do Adito sofre com fragmentação e elementos descontinuados:
1. **Duas telas separadas para o mesmo perfil:** o usuário/administrador precisa alternar entre *Configurações* (`/configuracoes`) e *Administração* (`/admin`) na barra lateral para tarefas correlatas (configurar IA, checar atualizações, recarregar contextos, ver auditoria e status do sistema).
2. **Funcionalidade descontinuada ocupando espaço:** a aba *Base de conhecimento* (itens manuais de RAG, `Wipe & Retrain`, *Promover para Treinamento*) não será mais utilizada no produto e adiciona complexidade de UI e 4 endpoints RPC sem uso.
3. **Aba `Sistema` com métricas obsoletas ou estáticas:** exibe o card *SQLite Vec (RAG)*, campos obsoletos (*Último Treino*, *Vector Store*), `uptime` baseado em `/proc/uptime` (quebrado no Windows), textos fixos (*Ambiente: Produção*, *Status do Core: Saudável*, *Operacional*) e versão presa em `0.1.0` (`APP_VERSION` ausente).

## Users / Stakeholders relevantes
- **Usuários e administradores locais do Adito:** passam a encontrar toda a configuração de IA, contextos/base local, auditoria SQL e diagnóstico do sistema em um único lugar na sidebar (**Configurações**).
- **Time de engenharia / mantenedores:** menos duplicação de rotas/telas, menos código morto no frontend e backend e tela de Sistema refletindo a versão real empacotada no Tauri e o estado real do provedor de IA.

## Current Situation
- `SidebarNav.vue` exibe dois itens separados: `Administração` (`/admin`, ícone `Settings`) e `Configurações` (`/configuracoes`, ícone `KeyRound`).
- `ContextoSelector.vue` e `ExplorarDadosView.vue` possuem links diretos para `/admin`.
- `ConfiguracoesView.vue` concentra em uma página única 4 cards: *Provedor de IA*, *Base de dados local*, *Atualizações automáticas* e *O que sai do seu computador*.
- `AdminView.vue` possui 4 abas: *Base de conhecimento* (a remover), *Auditoria SQL* (com botão `+ Promover para Treinamento` a remover), *Contextos de dados* (já com `ConfirmModal` prévio, botão Cancelar com confirmação, `$cancel` cooperativo e guarda `onBeforeRouteLeave` implementados na branch `feat/administracao-adito`) e *Sistema* (com `SQLite Vec (RAG)`, `uptime` Linux-only e `APP_VERSION` default `0.1.0`).
- `rpc/admin.py` expõe os 4 métodos `admin.trainings.{list,create,delete,retrain}` e devolve métricas de `knowledge_knowledgeitem` e `/proc/uptime` em `admin.system_status`.

## Desired Outcome
- Uma única entrada **Configurações** (`/configuracoes`, ícone de engrenagem `Settings`) na sidebar, com 4 abas claras (**Provedor de IA**, **Contextos de dados**, **Auditoria SQL** e **Sistema**) e suporte a deep-link `?aba=...`, mantendo redirect de `/admin` → `/configuracoes`.
- Funcionalidade de **Base de conhecimento** completamente removida da interface e dos RPCs `admin.trainings.*`, preservando o funcionamento interno de `Carregar e indexar contextos` (`admin.bootstrap`) e do chat (`knowledge_knowledgeitem`/`index_contexto`/`query_extractor.py`).
- Aba **Sistema** limpa, sem `SQLite Vec (RAG)` nem campos estáticos/quebrados, exibindo status real de `app.db`/`dados.db`, versão real do app via Tauri (`getVersion()`) + versão da base + atualização automática, e o estado real da IA em operação.

## Success Criteria
- **SC-01:** Existe apenas o item **Configurações** (`/configuracoes`, ícone `Settings`) na sidebar; `/admin` redireciona para `/configuracoes`; links em `ContextoSelector.vue` e `ExplorarDadosView.vue` abrem diretamente `/configuracoes?aba=contextos`.
- **SC-02:** A tela `/configuracoes` apresenta exatamente 4 abas na organização acordada (**Provedor de IA**, **Contextos de dados**, **Auditoria SQL**, **Sistema**), preservando `AppSelect.vue` nos dropdowns do app e o fluxo de confirmação prévia + cancelamento cooperativo `$cancel` + guarda `onBeforeRouteLeave` em *Contextos de dados*.
- **SC-03:** Nenhum traço da UI de *Base de conhecimento* (`AddTrainingModal`, `TrainingItemCard`, `AdminView`, *Wipe & Retrain*, *Promover para Treinamento*) nem os 4 RPCs `admin.trainings.*` permanecem no código, enquanto `admin.bootstrap` e o chat seguem funcionando normalmente.
- **SC-04:** A aba **Sistema** não exibe *SQLite Vec (RAG)*, *Último Treino*, *Vector Store*, `uptime` ou rótulos estáticos; exibe *Status do Ecossistema* (`app.db`/`dados.db`), *Versão do Sistema* (versão real do app via Tauri `getVersion()` + versão da base `dados.db` + status de atualização + toggle de atualização automática) e *IA em Operação* (status real `Configurada`/`Não configurada` + provedor + modelo + modo local/nuvem).
- **SC-05:** Suítes Vitest, build de produção Vue (`npm run build`), `unittest` do backend Python e testes E2E atualizados permanecem verdes.

## Scope

### IN
- **Navegação e rotas:** remover *Administração* da `SidebarNav.vue` (deixando só **Configurações** com `Settings`), redirect `/admin` → `/configuracoes`, suporte a `?aba=ia|contextos|auditoria|sistema` e atualização dos links em `ContextoSelector.vue` e `ExplorarDadosView.vue`.
- **Tela unificada `ConfiguracoesView.vue` (com subcomponentes limpos em `modules/settings/`):**
  - Aba 1 — **Provedor de IA** (padrão): *Provedor de IA* (`ProviderSelect`, modelo, Base URL, chave API, *Testar e salvar*, *Remover* com `ConfirmModal`) + *O que sai do seu computador*.
  - Aba 2 — **Contextos de dados**: *Base de dados local* (*Verificar atualizações agora*) + *Carregar e indexar contextos* (com confirmação prévia, botão Cancelar com confirmação, `$cancel` cooperativo e `onBeforeRouteLeave`/`onBeforeUnmount`) + *Contextos carregados* + *Histórico de carregamento*.
  - Aba 3 — **Auditoria SQL**: estatísticas, busca, filtro, acordeão com SQL/erro e paginação (sem botão *Promover para Treinamento*).
  - Aba 4 — **Sistema**: *Status do Ecossistema* (`app.db`/`dados.db`, polling 10s), *Versão do Sistema* (versão real Tauri `getVersion()` + versão `dados.db` + status atualizado/update disponível + toggle *Atualização automática*) e *IA em Operação* (status real `Configurada`/`Não configurada`, provedor, modelo e modo local/nuvem).
- **Remoção de Base de Conhecimento (UI + RPCs):**
  - Frontend: remover `AdminView.vue`, `AddTrainingModal.vue`, `TrainingItemCard.vue` e `AdminView.spec.ts` (migrando testes de *Contextos de dados*/cancelamento/rota para `ConfiguracoesView.spec.ts`).
  - Backend: remover os 4 RPCs `admin.trainings.{list,create,delete,retrain}` e seus helpers/schemas exclusivos em `rpc/admin.py`; simplificar `admin.system_status` (sem `vectorRows`/`trained*`/`lastTraining`/`uptime`/`embeddings` de RAG); ajustar `core/tests.py`.
- **Atualização de testes e documentação:** Vitest, `core/tests.py`, Playwright E2E (`settings-admin.spec.ts`, `navigation.spec.ts`, `atualizacoes.spec.ts`, `live-core.spec.ts`) e docs do backlog na branch `feat/administracao-adito`.

### OUT
- Remover a tabela `knowledge_knowledgeitem`, `index_contexto()` ou alterar o funcionamento interno de `query_extractor.py` no chat.
- Adicionar novas dependências externas.
- Alterar o comportamento de `AppSelect.vue` nos 11 dropdowns restantes do app (Chat, Dashboard e Explorar Dados continuam usando `AppSelect.vue`).

### LATER
- Migrar o histórico de carregamento de contextos do `localStorage` para o `app.db`.
- Alinhar a aba *Sistema* com o status de embeddings locais caso o PR #141 seja mergeado na `development`.

## Constraints / Feasibility
- **Branch atual (`feat/administracao-adito`):** já contém `US-ADM-01` (`AppSelect.vue` nos selects), `US-ADM-02` (`$cancel` cooperativo em `contexts.py`/`services.py`/`admin.py`) e `US-ADM-03` (confirmação/cancelamento/rota). A nova mudança deve preservar `AppSelect.vue` e o cancelamento cooperativo de `admin.bootstrap`, removendo o que era específico de `admin.trainings.retrain` / Base de Conhecimento.
- **Versão real no frontend:** usar `getVersion()` de `@tauri-apps/api/app` (já instalado no `package.json`, usado em `useAtualizacoes`) com fallback seguro para a versão retornada pelo backend quando rodando fora do Tauri (browser/Vitest/Playwright mock).
- **Sem novas dependências:** usar exclusivamente a stack já presente (Vue 3, Vue Router, Tailwind, Lucide, Tauri API, Python/SQLite).

## Assumptions
- [ASSUMPTION] A pasta `modules/admin/` pode manter apenas um redirect leve em `router/index.ts` (ou ser movida para o router central/settings) para garantir `/admin` → `/configuracoes` sem código morto.
- [ASSUMPTION] O nome dos RPCs restantes (`admin.bootstrap`, `admin.contextos`, `admin.query_executions`, `admin.system_status`) permanece igual para evitar quebra desnecessária em mocks E2E e scripts existentes.
- [ASSUMPTION] Como no app desktop local o usuário é sempre admin/staff, todas as 4 abas de `/configuracoes` ficam visíveis ao abrir a tela (mantendo a checagem `_staff()` nos RPCs de escrita/auditoria no backend).

## Risks
- **R1 — Regressão em testes E2E que navegam para `/admin` ou clicam em "Administração" na sidebar:** mitigar atualizando `settings-admin.spec.ts`, `navigation.spec.ts`, `atualizacoes.spec.ts` e `live-core.spec.ts` junto com a mudança de navegação.
- **R2 — Conflito futuro com PR #141 (`feat/embeddings-locais`):** o PR #141 também edita `AdminView.vue`, `ConfiguracoesView.vue` e `rpc/admin.py`; manter a modularização limpa em `modules/settings/` e preservar `index_contexto`/`knowledge_knowledgeitem` reduz o atrito no rebase/merge futuro.
- **R3 — `getVersion()` fora do ambiente Tauri:** em Vitest e Playwright mock (`window.__TAURI_INTERNALS__` ausente ou parcial), `getVersion()` pode rejeitar — mitigar com `try/catch` e fallback para `systemStatus.version` ou `'dev'`.

## Open Questions
- Nenhuma pergunta bloqueante em aberto (todas as decisões foram alinhadas previamente na entrevista `/grill-me`).

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado sem alterações no Checkpoint D1.

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
