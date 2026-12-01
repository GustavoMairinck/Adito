# Discovery — Padronização de Dropdowns e Cancelamento Seguro na Administração

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (usuário + código)

## Intent
Melhorar a consistência visual dos seletores (`<select>`) em todo o Adito e dar controle operacional seguro ao administrador durante operações longas de indexação (`Wipe & Retrain` e `Carregar e indexar contextos`), evitando cliques acidentais, travamento de fluxo e consumo desnecessário de cota da API de embeddings.

## Problem
Hoje existem duas dores distintas de UX e confiabilidade no uso diário do aplicativo:
1. **Inconsistência visual nos dropdowns:** 13 seletores espalhados por 4 módulos ainda usam `<select>` nativo do sistema/WebView, com aparência destoante da identidade visual do Adito (especialmente em tema escuro e dentro de modais), enquanto o seletor de provedor de IA (`ProviderSelect.vue`) já adota o padrão visual da marca.
2. **Falta de confirmação e controle de parada na indexação:** na tela de Administração (`/admin`), **Carregar e indexar contextos** inicia imediatamente sem confirmação prévia, e uma vez iniciado **Wipe & Retrain** ou **Carregar e indexar contextos**, o usuário não consegue interromper o processo em andamento — ficando preso esperando a conclusão e consumindo cota da API de embeddings mesmo em caso de clique acidental ou desistência.

## Users / Stakeholders relevantes
- **Administradores locais do Adito:** operam a tela `/admin` (Base de conhecimento e Contextos de dados) e controlam reindexação e cota de API.
- **Usuários finais do Adito (gestores/analistas):** interagem diariamente com dropdowns no Chat, Dashboard e Explorar Dados (em tema claro e escuro).
- **Time de engenharia / mantenedores:** ganham um componente único de seleção reutilizável e padronizam o uso de `$cancel` cooperativo no núcleo Python.

## Current Situation
- **Dropdowns:**
  - `ProviderSelect.vue` (`src/modules/settings/components/`) já implementa um combobox customizado no padrão de cores do Adito (tema claro/escuro, borda/anel verde no foco/hover, item selecionado destacado, navegação por teclado).
  - Outros **13 `<select>` nativos** existem em 7 arquivos: `AdminView.vue` (1), `AddTrainingModal.vue` (1), `ContextoSelector.vue` (1), `FilterBar.vue` (3), `MeuDashboardView.vue` (3), `FilterPanel.vue` (1) e `ExplorarDadosView.vue` (3).
- **Indexação na Administração:**
  - `Wipe & Retrain` (`admin.trainings.retrain`) exibe `ConfirmModal` antes de iniciar; `Carregar e indexar contextos` (`admin.bootstrap`) inicia imediatamente sem confirmação.
  - O protocolo RPC já possui suporte a `$cancel` (`AbortSignal` em `common/api/core.ts` → `core_cancel` → `rpc/server.py`, já usado com `threading.Event` em `rpc/chat.py`), mas `admin.trainings.retrain` e `admin.bootstrap` são síncronos e não verificam cancelamento.
  - Em `core/contexts.py`, `index_contexto()` calcula os embeddings do RAG antes de abrir `with db.transaction():` e depois executa `update_text_embeddings()` em lotes; hoje não há checagem de cancelamento nem bloqueio contra execução simultânea das duas operações.
  - Sair da rota `/admin` durante a indexação não pede confirmação nem cancela a tarefa em andamento no núcleo Python.

## Desired Outcome
- Todos os dropdowns do aplicativo apresentam aparência uniforme no padrão visual do Adito (claro e escuro), com navegação por teclado e sem cortes em modais.
- O administrador tem controle completo antes e durante a indexação: confirmação prévia nos dois fluxos, botão **Cancelar** com confirmação durante a execução, parada cooperativa real no backend (cessando chamadas de API e preservando a integridade do `app.db`) e proteção ao tentar sair da tela `/admin` durante a execução.

## Success Criteria
- **SC-01:** Os 13 `<select>` nativos mapeados nos 4 módulos (Administração, Chat, Dashboard e Explorar Dados) estão substituídos por um componente reutilizável no padrão visual de `ProviderSelect.vue`, funcionando em tema claro e escuro, com teclado e sem clipping em modais.
- **SC-02:** Tanto `Wipe & Retrain` quanto `Carregar e indexar contextos` exigem confirmação em `ConfirmModal` antes de iniciar e impedem execução concorrente entre si.
- **SC-03:** Durante a execução de qualquer uma das duas operações, o usuário pode clicar em **Cancelar**, confirmar no modal e interromper efetivamente o backend via RPC `$cancel` antes das próximas chamadas de embedding/lotes/contextos, mantendo o `app.db` íntegro (sem escrita parcial/corrompida dentro da transação) e exibindo feedback claro de operação cancelada.
- **SC-04:** Tentar navegar para fora de `/admin` durante a indexação pede confirmação; se o usuário confirmar a saída, a operação é cancelada via `$cancel` automaticamente sem deixar processo órfão.

## Scope

### IN
- **Componente reutilizável de dropdown** (ex.: `AppSelect.vue` em `src/common/components/`) com:
  - visual/cores do `ProviderSelect.vue` (tema claro/escuro, foco/hover, item selecionado, seta animada);
  - acessibilidade (`role="combobox"`, `role="listbox"`, `aria-expanded`, `aria-selected`) e navegação por teclado (`ArrowUp/Down`, `Home/End`, `Enter`, `Space`, `Escape`);
  - variantes de tamanho (padrão e compacto) e posicionamento via `Teleport` para não sofrer corte em containers/modais com `overflow-hidden`;
  - lista simples (sem campo de busca interno).
- **Substituição dos 13 `<select>` nativos:**
  - Administração: `AdminView.vue` (1) e `AddTrainingModal.vue` (1);
  - Chat: `ContextoSelector.vue` (1);
  - Dashboard: `FilterBar.vue` (3) e `MeuDashboardView.vue` (3);
  - Explorar Dados: `FilterPanel.vue` (1) e `ExplorarDadosView.vue` (3).
- **Confirmação prévia em `Carregar e indexar contextos`:** `ConfirmModal` antes de iniciar (alinhado ao `Wipe & Retrain`).
- **Botão Cancelar com modal de confirmação** durante a execução de `Wipe & Retrain` e `Carregar e indexar contextos`, com bloqueio mútuo de concorrência.
- **Cancelamento cooperativo real no backend (`$cancel`):**
  - propagação de `AbortSignal` no frontend (`common/api/core.ts` / `AdminView.vue`);
  - conversão/adaptação de `admin.trainings.retrain`, `admin.bootstrap`, `index_contexto` e `update_text_embeddings` para checar `cancel_event: threading.Event` entre contextos, entre embeddings do RAG e entre lotes de valores textuais;
  - resposta consistente de cancelamento (`499` / feedback "Operação cancelada pelo usuário" na UI, registro de status cancelado no histórico local de *Contextos de dados* e refresh do estado da tela).
- **Guarda de navegação (`onBeforeRouteLeave`) e limpeza (`onBeforeUnmount`)** em `AdminView.vue` para confirmar saída e enviar `$cancel` se confirmada.
- **Testes automatizados** cobrindo o novo componente de dropdown, os fluxos de confirmação/cancelamento no frontend e o cancelamento cooperativo + integridade do banco no backend Python.

### OUT
- Confirmação ao remover chave de API em `ConfiguracoesView.vue` (já existente via `ConfirmModal` na branch atual).
- Campo de busca/filtro interno dentro do `AppSelect.vue`.
- Refatoração estrutural do `ProviderSelect.vue` (mantido como componente especializado de provedores, preservando paridade visual).
- Execução de indexação em background persistente após o usuário sair da página `/admin`.
- Unificação dos botões `Wipe & Retrain` e `Carregar e indexar contextos` ou persistência do histórico de carregamento em `app.db`.

### LATER
- Busca/filtro digitável opcional em `AppSelect.vue` caso listas de contextos/tabelas/áreas cresçam significativamente.
- Barra de progresso em tempo real (via eventos de stream RPC) mostrando progresso item a item durante a indexação.
- Persistir o histórico de carregamento de contextos no `app.db` em vez de `localStorage`.

## Constraints / Feasibility
- **Stack existente:** Vue 3 (`<script setup>`, TypeScript, Tailwind CSS), Tauri 2 e núcleo Python SQLite/RPC (`rpc/server.py`) — **sem adicionar novas dependências externas** (regra 6 do `AGENTS.md`).
- **Cancelamento em HTTP/embedding em voo:** o cancelamento cooperativo interrompe imediatamente *entre* chamadas de embedding, lotes e contextos; uma requisição HTTP já enviada ao provedor externo pode levar alguns instantes para retornar antes da thread encerrar, mas o frontend responde imediatamente ao `$cancel` e nenhuma escrita pendente no SQLite é efetivada após o evento ser sinalizado.
- **Integridade do `app.db`:** como `index_contexto` já calcula os embeddings do RAG antes de `with db.transaction():`, checar `cancel_event` antes da transação impede qualquer alteração parcial no RAG; se o cancelamento ocorrer durante `update_text_embeddings`, os lotes já gravados permanecem válidos e o loop encerra sem corromper o banco.
- **Compatibilidade com testes existentes:** componentes que usam `<select>` podem ter testes unitários consultando por `role`/label/change — a substituição deve manter acessibilidade (`label` associado, `id`, `disabled`, eventos `update:modelValue`/`change`) e testes verdes.

## Assumptions
- [ASSUMPTION] `ProviderSelect.vue` permanece como referência de tokens/estilo (usando `--brand-primary`, `--conv-selected`, `--conv-hover`, `bg-surface`, `border-border-subtle` e `#68d388` no dark mode) sem necessidade de alterá-lo funcionalmente.
- [ASSUMPTION] O componente `ConfirmModal.vue` atual atende aos modais de confirmação prévia, confirmação de cancelamento e confirmação de saída de rota (eventualmente aceitando variante visual/botão se necessário, sem quebrar usos existentes).
- [ASSUMPTION] Não há necessidade de progresso percentual em stream nesta entrega — apenas estado de carregamento + botão **Cancelar** + feedback claro de sucesso/erro/cancelamento.
- [ASSUMPTION] O histórico de carregamento em *Contextos de dados* continua no `localStorage` (`adito_etl_logs`), passando a registrar também entradas com status `cancelled`.

## Risks
- **R1 — Posicionamento de dropdowns dentro de modais e áreas com scroll:** `Teleport` mal reposicionado pode desalinhar o menu ao rolar/redimensionar ou abrir fora da viewport (mitigação: calcular coordenadas no `getBoundingClientRect()` com flip para cima quando faltar espaço abaixo e fechar/recalcular em `scroll`/`resize`, como já feito no menu de exportação de `ChatMessageBubble.vue`).
- **R2 — Corrida entre cancelamento e conclusão da operação:** se o usuário abrir o modal "Deseja cancelar?" e a indexação terminar enquanto o modal está aberto, o modal deve fechar automaticamente sem disparar erro falso.
- **R3 — Thread Python ainda finalizando chamada HTTP após `$cancel`:** se o usuário iniciar uma nova indexação imediatamente após cancelar, pode haver disputa de lock no SQLite se a thread anterior ainda estiver encerrando (mitigação: aguardar encerramento curto ou impedir escrita quando `cancel_event.is_set()` e manter lock/estado claro).

## Open Questions
- Nenhuma pergunta bloqueante em aberto (todas as decisões de escopo, UX e cancelamento foram alinhadas previamente com o usuário).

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
