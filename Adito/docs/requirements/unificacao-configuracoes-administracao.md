# Requirements — Unificação de Configurações e Administração e Remoção da Base de Conhecimento

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/unificacao-configuracoes-administracao.md`
**Classificacao de Processo:** NORMAL PROCESS

## Intent Summary
Unificar **Configurações** (`/configuracoes`) e **Administração** (`/admin`) em uma única tela **Configurações** com 4 abas focadas (**Provedor de IA**, **Contextos de dados**, **Auditoria SQL** e **Sistema**), remover integralmente a funcionalidade de **Base de conhecimento** da UI e dos RPCs `admin.trainings.*` (preservando internamente `knowledge_knowledgeitem`/`index_contexto` para o chat e `admin.bootstrap`), e tornar a aba **Sistema** enxuta e factual (versão real via Tauri, status dos bancos, atualização automática e IA em operação).

## Functional Requirements
- **FR01 (Sidebar única):** Remover o item *Administração* (`/admin`) de `SidebarNav.vue`, mantendo apenas **Configurações** (`/configuracoes`) com ícone de engrenagem (`Settings`).
- **FR02 (Redirect e deep-link por aba):** Manter redirect de `/admin` → `/configuracoes` no roteador e suportar query string `?aba=ia|contextos|auditoria|sistema` em `/configuracoes` (padrão `ia`), sincronizando a aba ativa com a URL ao navegar por deep-link.
- **FR03 (Atualização de links internos):** Atualizar os links para carga de contextos em `ContextoSelector.vue` e `ExplorarDadosView.vue` para apontar para `/configuracoes?aba=contextos` com rótulos coerentes (*"Carregar dados em Configurações"* / *"Abrir Configurações"*).
- **FR04 (Aba 1 — `Provedor de IA`, padrão):** Reunir na aba padrão o card **Provedor de IA** (seleção via `ProviderSelect`, modelo, Base URL avançada, chave API com mostrar/ocultar, *Testar e salvar*, *Remover* com `ConfirmModal` e banner *"Em uso"*) e o card **O que sai do seu computador** (privacidade reativa ao provedor local vs nuvem).
- **FR05 (Aba 2 — `Contextos de dados`):** Reunir na segunda aba:
  - card **Base de dados local** (última sincronização semanal + botão *"Verificar atualizações agora"* + feedback);
  - card **Carregar e indexar contextos** (preservando `ConfirmModal` prévio, botão **Cancelar** com `ConfirmModal` durante a execução, `$cancel` cooperativo via `AbortSignal`, aviso *"Operação cancelada pelo usuário"* e guarda `onBeforeRouteLeave`/`onBeforeUnmount`);
  - card **Contextos carregados** (botão *Atualizar*, contagem de tabelas/itens/valores e `<details>` expansível das tabelas);
  - card **Histórico de carregamento** (busca, paginação e status `success`, `error` e `cancelled`).
- **FR06 (Aba 3 — `Auditoria SQL`):** Migrar para a terceira aba os 3 cards de resumo (`Total de Consultas`, `Consultas Válidas`, `Consultas Inválidas`), busca textual por pergunta, filtro `Todos | Válidos | Inválidos`, botão *Atualizar*, acordeão com SQL gerada e mensagem de erro, e paginação — **removendo** o botão `+ Promover para Treinamento`.
- **FR07 (Aba 4 — `Sistema` simplificada):** Exibir exclusivamente:
  - **Status do Ecossistema:** `app.db` e `dados.db` com status (`Operacional` / `Indisponível`), caminho em disco e latência (`ms`), mantendo polling automático a cada 10 segundos somente enquanto a aba *Sistema* estiver ativa;
  - **Versão do Sistema:** versão real do aplicativo lida via Tauri (`getVersion()` de `@tauri-apps/api/app`, com fallback seguro para a versão do backend fora do Tauri), versão da base `dados.db` (`useAtualizacoes`), status de atualização (*Atualizado* vs *Nova versão disponível*) e o toggle de **Atualização automática (app e dados)**;
  - **IA em Operação:** status real (`Configurada` ou `Não configurada`), **Provedor ativo**, **Modelo ativo** e modo de execução (`Local` ou `Nuvem (BYOK)`).
  - **Remover** o card *SQLite Vec (RAG)*, *Último Treino*, *Vector Store*, *Tempo de atividade (`uptime`)*, *Ambiente: Produção* e *Status do Core: Saudável*.
- **FR08 (Remoção da UI de Base de Conhecimento):** Remover a aba *Base de conhecimento*, `Wipe & Retrain`, `AdminView.vue`, `AddTrainingModal.vue` e `TrainingItemCard.vue`, organizando a nova tela unificada em `modules/settings/` (com componentes limpos por aba quando ajudar a manter `ConfiguracoesView.vue` enxuto).
- **FR09 (Remoção dos RPCs `admin.trainings.*` no backend):** Remover de `Adito/app/backend/nucleo/rpc/admin.py` os 4 endpoints `admin.trainings.list`, `admin.trainings.create`, `admin.trainings.delete` e `admin.trainings.retrain`, seus validadores/helpers exclusivos (`TRAINING`, `TRAINING_ID`, `RETRAIN`, `training_json`, `_nome_gerado`, `_contexto_do_tenant`, etc.) e os testes exclusivos desses RPCs em `core/tests.py`.
- **FR10 (Simplificação de `admin.system_status`):** Remover do payload e da lógica de `admin.system_status` em `rpc/admin.py` a leitura de `/proc/uptime`, as consultas de `knowledge_knowledgeitem` (`vectorRows`, `trainedDdl`, `trainedDoc`, `trainedExamples`, `lastTraining`) e o bloco `embeddings` voltado à Base de Conhecimento, mantendo `services` (`app.db` e `dados.db` com latência/status) e `systemStats.version`.
- **FR11 (Auto-reload reativo na tela unificada):** Preservar na nova tela `/configuracoes` o observador de `dadosReloadSeq` (`useAtualizacoes`) para recarregar automaticamente contextos, status do sistema e auditoria SQL (quando aberta) após atualização da base local.

## Business / Domain Rules
- **BR01 (Preservação interna do chat e `admin.bootstrap`):** A tabela `knowledge_knowledgeitem`, a função `index_contexto()` (`core/contexts.py`) e o `query_extractor.py` não devem ser removidos; `Carregar e indexar contextos` (`admin.bootstrap`) continua carregando/validando contextos e indexando internamente com cancelamento cooperativo `$cancel`, e o chat continua funcionando integralmente.
- **BR02 (Preservação do `AppSelect.vue` nos demais módulos):** Os 11 dropdowns já migrados para `AppSelect.vue` em Chat, Dashboard e Explorar Dados permanecem inalterados e funcionais (os 2 dropdowns que existiam apenas em `AdminView`/`AddTrainingModal` deixam de existir junto com a aba removida).
- **BR03 (Proteção ao sair da rota durante indexação):** A guarda `onBeforeRouteLeave` (e limpeza em `onBeforeUnmount`) passa a proteger a tela unificada `/configuracoes` sempre que `Carregar e indexar contextos` estiver em andamento, enviando `$cancel` ao confirmar a saída.
- **BR04 (Estado real da IA e da versão):** A aba *Sistema* nunca deve exibir `"Operacional"` hardcoded quando a IA não estiver configurada nem exibir data inválida (`31/12/1969`) ou `uptime: 0h 0m`.

## Non-Functional Requirements
- **NFR01 (Sem novas dependências):** Utilizar exclusivamente pacotes já presentes no projeto (`@tauri-apps/api/app`, Vue 3, Vue Router, Tailwind CSS, Lucide icons, Python/SQLite).
- **NFR02 (Manutenibilidade / modularidade):** Estruturar as abas da nova tela de Configurações de forma modular (ex.: subcomponentes em `src/modules/settings/components/`), evitando concentrar >1.500 linhas em um único `.vue`.
- **NFR03 (Fallback seguro fora do Tauri):** A leitura da versão via `getVersion()` de `@tauri-apps/api/app` deve degradar com segurança em ambiente browser/Vitest/Playwright mock (sem lançar erro não tratado).
- **NFR04 (Qualidade e não-regressão):** Atualizar e manter verdes Vitest (`npm run test:unit`), build Vue (`npm run build`), Python `unittest` (`core.tests`) e seletores E2E Playwright (`settings-admin.spec.ts`, `navigation.spec.ts`, `atualizacoes.spec.ts`, `live-core.spec.ts`).

## User Scenarios

### Main flow
1. **Acesso unificado:** Usuário clica em **Configurações** (engrenagem) na sidebar e abre `/configuracoes` na aba **Provedor de IA**, podendo alternar entre **Provedor de IA**, **Contextos de dados**, **Auditoria SQL** e **Sistema**.
2. **Deep-link a partir do Chat / Explorar Dados:** Sem contextos carregados, usuário clica em *"Carregar dados em Configurações"* e cai direto em `/configuracoes?aba=contextos`, onde vê o status da base local e pode acionar **Carregar e indexar contextos** (com confirmação e opção de cancelar).
3. **Diagnóstico na aba Sistema:** Usuário abre a aba **Sistema**, vê `app.db` e `dados.db` operacionais com latência, confere a versão real do app (ex.: `v0.1.1`) e da base `dados.db`, ajusta a atualização automática e confirma qual provedor/modelo de IA está ativo.

### Alternative / Error / Edge cases
- **Acesso à URL antiga `/admin`:** redireciona automaticamente para `/configuracoes` sem página 404.
- **Query `?aba=invalida`:** cai com segurança na aba padrão `ia`.
- **Sair de `/configuracoes` com `Carregar e indexar contextos` em andamento:** `onBeforeRouteLeave` abre `ConfirmModal`; se confirmar saída, dispara `$cancel` e conclui navegação.
- **IA não configurada na aba Sistema:** exibe status `Não configurada` (badge âmbar) e orienta/permite ir para a aba *Provedor de IA*, em vez de mostrar `"Operacional"`.
- **Ambiente sem Tauri (`getVersion()` rejeita):** usa fallback `systemStats.version` (ou traço/dev) sem erro no console.

## Business / Domain Context
- No Adito desktop local, todos os usuários operam localmente como administrador do próprio ambiente, portanto separar *Configurações* e *Administração* não representa separação de papéis reais — apenas fricção de navegação.
- A funcionalidade de *Base de conhecimento* (edição manual de itens de RAG e `Wipe & Retrain`) foi descontinuada pela equipe.

## Technical Context & Constraints
- **Frontend:** `Adito/app/frontend-vue/src/modules/settings/` (absorve as 3 abas mantidas de `modules/admin/`), `src/modules/admin/router/index.ts` (redirect `/admin` → `/configuracoes`), `SidebarNav.vue`, `ContextoSelector.vue`, `ExplorarDadosView.vue`.
- **Backend:** `Adito/app/backend/nucleo/rpc/admin.py` (mantém `admin.system_status` simplificado, `admin.bootstrap` com `$cancel` cooperativo, `admin.contextos` e `admin.query_executions`; remove `admin.trainings.*`) e `Adito/app/backend/nucleo/core/tests.py`.
- **Branch:** `feat/administracao-adito` (já contém `AppSelect.vue` e cancelamento cooperativo em `contexts.py`/`services.py`/`admin.py`).

## Quality Attributes
- **Usability:** Menu lateral mais enxuto (1 item em vez de 2), agrupamento intuitivo por domínio em 4 abas e deep-link direto para *Contextos de dados*.
- **Reliability:** Guarda de navegação e cancelamento cooperativo `$cancel` preservados em *Contextos de dados*; fallback seguro de `getVersion()`.
- **Maintainability:** Redução significativa de código morto (remoção de `AdminView.vue`, `AddTrainingModal.vue`, `TrainingItemCard.vue` e 4 RPCs `admin.trainings.*`) e divisão em subcomponentes limpos por aba.

## Assumptions
- **A01** — Os nomes dos RPCs mantidos (`admin.bootstrap`, `admin.contextos`, `admin.query_executions`, `admin.system_status`) não mudam para manter compatibilidade com mocks e scripts existentes.
- **A02** — Todas as 4 abas ficam visíveis em `/configuracoes` para o usuário local desktop, mantendo a guarda `_staff()` no backend.
- **A03** — Os artefatos do `EPIC-16` na branch `feat/administracao-adito` podem ser evoluídos para incluir estas novas stories (ajustando a `US-ADM-03` / adicionando `US-ADM-04` e `US-ADM-05` para rastreabilidade completa do PR único).

## Out of Scope
- Remoção da tabela `knowledge_knowledgeitem`, `index_contexto()` ou alterações em `query_extractor.py`.
- Novas dependências externas.
- Alteração de `AppSelect.vue` nos 11 selects de Chat, Dashboard e Explorar Dados.

## Open Questions
- Nenhuma pergunta bloqueante em aberto.

## Key Decisions Proposed
1. **Modularização em `modules/settings/components/`:** extrair as abas de *Contextos de dados*, *Auditoria SQL* e *Sistema* para subcomponentes dedicados (`SettingsContextsTab.vue`, `SettingsAuditTab.vue`, `SettingsSystemTab.vue` + `SettingsProviderTab.vue` ou integrado em `ConfiguracoesView.vue`) para manter o código limpo e fácil de testar.
2. **Redirect `/admin` → `/configuracoes`:** preserva compatibilidade com qualquer link antigo ou hábito de navegação sem manter código duplicado.
3. **Limpeza cirúrgica no backend:** remover apenas os 4 RPCs `admin.trainings.*` e campos obsoletos de `admin.system_status`, preservando 100% do funcionamento interno de `admin.bootstrap` (`index_contexto` + `$cancel`) e do chat (`query_extractor`).
4. **Versão real via `@tauri-apps/api/app` (`getVersion()`):** resolve o bug da versão presa em `0.1.0` sem depender de variável de ambiente `APP_VERSION`.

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
