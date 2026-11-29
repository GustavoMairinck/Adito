# User Story: [US-ADM-05] Unificação de Configurações e Administração em `/configuracoes` (4 Abas), Remoção da UI de Base de Conhecimento e Nova Aba Sistema

**Epic:** EPIC-18 — Padronização de Dropdowns, Cancelamento Seguro e Unificação de Configurações
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (Vertical Slice 3 — Frontend & E2E)
**Story Points:** 5
**Sprint:** A definir
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário e administrador local do Adito
**Eu quero** gerenciar Provedor de IA, Contextos de dados, Auditoria SQL e Sistema em uma única tela **Configurações** (`/configuracoes`), sem a aba descontinuada de Base de Conhecimento e sem métricas obsoletas de SQLite Vec
**Para que** toda a configuração e diagnóstico do aplicativo fique centralizada, simples e fiel ao estado real do sistema.

### Contexto Adicional

Unifica `ConfiguracoesView.vue` (`/configuracoes`) e `AdminView.vue` (`/admin`) em uma única tela modular com 4 abas, removendo os artefatos visuais da Base de Conhecimento (`AddTrainingModal`, `TrainingItemCard`, *Wipe & Retrain*, *Promover para Treinamento*) e preservando o componente `AppSelect.vue` nos demais módulos e o cancelamento cooperativo (`$cancel` + `ConfirmModal` + `onBeforeRouteLeave`) em *Contextos de dados*.

- **Origem:** `Adito/docs/discovery/unificacao-configuracoes-administracao.md` e `Adito/docs/requirements/unificacao-configuracoes-administracao.md`
- **Requisitos cobertos:** `FR01`–`FR08`, `FR11`, `BR02`–`BR04`, `NFR01`–`NFR04`, `A02`–`A03`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Sidebar e roteamento):** `SidebarNav.vue` exibe apenas **Configurações** (`/configuracoes`, ícone `Settings`); `/admin` redireciona para `/configuracoes`; `/configuracoes` suporta `?aba=ia|contextos|auditoria|sistema` (default `ia`); `ContextoSelector.vue` e `ExplorarDadosView.vue` linkam para `/configuracoes?aba=contextos`.
- [x] **Criterio 2 (Aba 1 — `Provedor de IA`, padrão):** Exibe o card **Provedor de IA** (`ProviderSelect`, modelo, Base URL, chave API com mostrar/ocultar, *Testar e salvar*, *Remover* com `ConfirmModal`, banner *"Em uso"*) e o card **O que sai do seu computador**.
- [x] **Criterio 3 (Aba 2 — `Contextos de dados`):** Exibe o card **Base de dados local** (*Verificar atualizações agora*), o card **Carregar e indexar contextos** (com `ConfirmModal` prévio, botão **Cancelar** com `ConfirmModal`, `$cancel` cooperativo, feedback de cancelamento e guarda `onBeforeRouteLeave`/`onBeforeUnmount`), **Contextos carregados** e **Histórico de carregamento** (`success`/`error`/`cancelled`).
- [x] **Criterio 4 (Aba 3 — `Auditoria SQL`):** Exibe estatísticas, busca, filtro, SQL/erro e paginação, **sem** o botão `+ Promover para Treinamento`.
- [x] **Criterio 5 (Aba 4 — `Sistema` limpa):** Exibe **Status do Ecossistema** (`app.db`/`dados.db` com status, caminho e latência, polling 10s enquanto aberta), **Versão do Sistema** (versão real do app via `@tauri-apps/api/app` `getVersion()` com fallback seguro + versão da base `dados.db` + status atualizado/update disponível + toggle *Atualização automática*) e **IA em Operação** (status real `Configurada`/`Não configurada`, provedor ativo, modelo ativo e modo `Local`/`Nuvem (BYOK)`), removendo completamente *SQLite Vec (RAG)*, *Último Treino*, *Vector Store*, `uptime` e textos estáticos.
- [x] **Criterio 6 (Remoção de código morto e testes verdes):** `AdminView.vue`, `AddTrainingModal.vue`, `TrainingItemCard.vue` e `AdminView.spec.ts` removidos; `dadosReloadSeq` preservado; `AppSelect.vue` nos 11 dropdowns restantes preservado; Vitest, `npm run build` e testes E2E Playwright atualizados e verdes.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** `1`
- **Justificativa do nivel:** Evolução de UI/navegação e consumo dos RPCs locais existentes (`admin.bootstrap`, `admin.contextos`, `admin.query_executions`, `admin.system_status`), sem novo contrato externo.
- **US exige Spec governada?** Nao
- **US exige Contract governado?** Nao
- **Touch List preliminar:**
  - `Adito/app/frontend-vue/src/common/components/navigation/SidebarNav.vue`
  - `Adito/app/frontend-vue/src/modules/admin/router/index.ts` (redirect `/admin` → `/configuracoes`)
  - `Adito/app/frontend-vue/src/modules/admin/views/AdminView.vue` (removido)
  - `Adito/app/frontend-vue/src/modules/admin/components/AddTrainingModal.vue` (removido)
  - `Adito/app/frontend-vue/src/modules/admin/components/TrainingItemCard.vue` (removido)
  - `Adito/app/frontend-vue/src/modules/settings/views/ConfiguracoesView.vue`
  - `Adito/app/frontend-vue/src/modules/settings/components/SettingsContextsTab.vue` (novo)
  - `Adito/app/frontend-vue/src/modules/settings/components/SettingsAuditTab.vue` (novo)
  - `Adito/app/frontend-vue/src/modules/settings/components/SettingsSystemTab.vue` (novo)
  - `Adito/app/frontend-vue/src/modules/chat/components/ContextoSelector.vue`
  - `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`
  - Testes Vitest e E2E (`ConfiguracoesView.spec.ts`, `ContextoSelector.spec.ts`, remoção de `AdminView.spec.ts`, `settings-admin.spec.ts`, `navigation.spec.ts`, `atualizacoes.spec.ts`, `live-core.spec.ts`, `tauriMock.ts`)
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

- **Dependencias:** `US-ADM-04` (`admin.system_status` simplificado e `admin.trainings.*` removidos).
- **Modularidade:** Extrair *Contextos de dados*, *Auditoria SQL* e *Sistema* para componentes em `modules/settings/components/` mantendo `ConfiguracoesView.vue` enxuto e legível, com o estado de indexação em andamento coordenando `onBeforeRouteLeave` / `onBeforeUnmount`.

---

## Plano de Testes

- [x] Vitest: abas de `ConfiguracoesView.vue`, deep-link `?aba=contextos`, fluxo de provedor de IA, confirmação/cancelamento/guarda de rota em *Contextos de dados*, *Auditoria SQL* sem botão Promover, *Sistema* sem *SQLite Vec* com versão real via `getVersion()` e status real da IA.
- [x] Vitest: `ContextoSelector.spec.ts` linkando para `/configuracoes?aba=contextos`.
- [x] Build Vue (`npm run build`) sem erros.
- [x] Seletores E2E atualizados em `settings-admin.spec.ts`, `navigation.spec.ts`, `atualizacoes.spec.ts` e `live-core.spec.ts`.

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Vitest + build Vue passando sem regressao
- [x] Testes E2E atualizados
- [x] Documentacao atualizada
