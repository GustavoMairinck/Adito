# Requirements — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API

**Status:** REQUIREMENTS_READY  
**Discovery de origem:** [inicio-pesquisa-extensao.md](../discovery/inicio-pesquisa-extensao.md) (`PROBLEM_READY`)  
**Classificacao de Processo:** NORMAL PROCESS  
**Branch:** `feat/integrar-ifes-serra-lab`  
**Data:** 2026-12-07

## Intent Summary
Oferecer uma porta de entrada nativa, offline e intuitiva no Adito (`/inicio`) que permita a qualquer usuário — **com ou sem chave de API de IA** — consultar os principais indicadores, gráficos, filtros e listas pesquisáveis de **Pesquisa (Horizon)** e **Extensão (SRC)** diretamente sobre as 8 views do `dados.db` local, exportar tabelas para CSV/Excel e acionar o Chat apenas quando precisar de análises específicas.

---

## Functional Requirements

### Navegação e Entrada
- **FR01 (Rota padrão e Sidebar):** Adicionar o item **`Início`** (`/inicio`) no topo da navegação principal (`SidebarNav.vue`) e alterar o redirecionamento padrão da aplicação de `/` → `/chat` para `/` → `/inicio` (e fallback `/:pathMatch(.*)*` → `/inicio`), mantendo `Chat`, `Meu painel`, `Explorar dados` e `Configurações`.
- **FR02 (Substituição da tela legada `/dashboard`):** Redirecionar `/dashboard` → `/inicio` enquanto preserva integralmente **`Meu painel`** (`/meu-dashboard`) e seus widgets. *(Nota: os arquivos físicos legados de `DashboardView.vue` permanecem preservados nesta entrega por possuírem 3 testes unitários legados — remoção dedicada fica para limpeza futura.)*
- **FR03 (Estrutura em 3 sub-abas):** A tela `Início` deve organizar o conteúdo em 3 sub-abas acessíveis (`role="tablist"`): **`Visão Geral`**, **`Pesquisa e Produção`** e **`Extensão e Comunidade`** (sem referenciar `Horizon` ou `SRC` nos rótulos de tela), preservando o estado de filtros compartilhados ao alternar entre elas.

### Filtros e Reatividade
- **FR04 (Escopo Campus Serra, teto 2026 e filtros por domínio):**
  - **Campus (escopo fixo):** limitado exclusivamente ao **`Campus Serra`** (com badge fixo na barra de filtros e imposição no backend `CAMPUS_INICIO = "Serra"`), pois os demais campi possuem dados incompletos na base atual.
  - **Período / Ano:** seletor com padrão **`Todos os anos`** limitado ao teto **`<= 2026`** (`MAX_ANO_INICIO = 2026`), filtrando opções disponíveis apenas para o Campus Serra e excluindo registros futuros (ex.: 2027) que distorcem a escala dos gráficos.
  - **Filtros por sub-aba:** em *Pesquisa e Produção* (grande área, natureza do projeto, programa de fomento) e em *Extensão e Comunidade* (natureza, tipo de ação, grande área), com botão **"Limpar filtros"** quando algum filtro divergir do padrão.
- **FR05 (Auto-reload com atualização da base):** A aba `Início` deve observar `dadosReloadSeq` (`useAtualizacoes`) e recarregar automaticamente KPIs, gráficos, opções de filtro e listas quando o `dados.db` for atualizado em segundo plano.

### Conteúdo das Sub-abas (100% local via RPC sobre `dados.db`)
- **FR06 (Sub-aba `Visão Geral`):**
  - Faixa de KPIs consolidados cobrindo as 4 bases: Projetos de Pesquisa, Ações de Extensão/Ensino, Orientações e Bolsas (com investimento estimado), Obras Científicas Únicas (Lattes), Pesquisadores com Currículo Lattes e Grupos de Pesquisa Certificados (CNPq).
  - Gráfico de **evolução anual comparada** (Projetos de Pesquisa, Ações de Extensão, Orientações/Bolsas e Obras Científicas por ano).
  - Resumo de destaques institucionais (distribuição por grande área e atalhos rápidos para as sub-abas *Pesquisa*, *Extensão* e *Chat*).
- **FR07 (Sub-aba `Pesquisa` — Horizon):**
  - **KPIs:** Projetos de Pesquisa (indicando completos vs. inferidos), Orientações e Bolsas + Investimento Total Estimado (explicitamente rotulado como estimativa calculada), Obras Científicas Únicas (`COUNT(DISTINCT id_producao)`), Pesquisadores com CV Lattes (e bolsistas PQ) e Grupos de Pesquisa Certificados (CNPq).
  - **Gráficos principais:** (1) Evolução anual de projetos, bolsas e produções; (2) Distribuição de bolsas/investimento estimado por programa de fomento (`programa_fomento`) e modalidade (`BOLSISTA` vs. `VOLUNTARIO`); (3) Obras únicas por tipo macro/subtipo de produção e projetos por natureza (`PESQUISA_APLICADA` vs. `PESQUISA_BASICA`) / parecer da diretoria.
  - **Diretório/Listas pesquisáveis com paginação e busca textual local:** seletor de entidade dentro da sub-aba alternando entre **Projetos de Pesquisa**, **Orientações e Bolsas**, **Produção Científica**, **Pesquisadores (Lattes)** (com link clicável `http://lattes.cnpq.br/<id_lattes>`) e **Grupos de Pesquisa (CNPq)**.
- **FR08 (Sub-aba `Extensão` — SRC):**
  - **KPIs:** Ações de Extensão (e total SRC), Público Atendido (participações e pessoas distintas) + Certificados emitidos + Carga horária total, Extensionistas distintos (coordenadores + equipe de execução), Ações com Fomento Externo, Pendências de Relatório (`flag_relatorio_aprovado = 0`) e Ações sem Participação registrada.
  - **Gráficos principais:** (1) Evolução anual de ações e público atendido; (2) Distribuição de ações por tipo (`tipo_acao`) e natureza (`natureza`); (3) Top temas / grandes áreas e distribuição de vínculos/papéis da equipe de execução (`vinculo` / `papel_membro`) + órgãos de fomento externo.
  - **Diretório/Listas pesquisáveis com paginação e busca textual local:** seletor de recorte alternando entre **Ações de Extensão**, **Fomento Externo**, **Pendências de Relatório**, **Ações sem Participação** e **Extensionistas / Equipe de Execução**.

### Exportação e Ponte com o Chat
- **FR09 (Exportação CSV e Excel `.xlsx`):** Cada tabela/lista pesquisável nas sub-abas *Pesquisa* e *Extensão* deve oferecer botão **"Exportar"** (CSV e Excel `.xlsx`) que exporta o recorte filtrado atual (com teto seguro documentado), reutilizando integralmente `exportarTabela` (`src/common/api/export.ts` + `src/common/utils/exportData.ts`), com toast de confirmação/erro.
- **FR10 (Ponte contextual com o Chat sem bloqueio na aba `Início`):**
  - A aba `Início` deve operar **100% funcional sem banners intrusivos** quando `user.llm_configured = false`.
  - Cada sub-aba deve oferecer atalhos contextuais (*"Aprofundar no Chat"* e sugestões de perguntas clicáveis aderentes à sub-aba e aos filtros ativos).
  - Ao acionar uma pergunta sugerida: se `user.llm_configured = true`, navega para `/chat` (`enviar=1`, `autoSend: true`), inicia uma nova conversa (se a atual não for vazia) e **envia a pergunta automaticamente**; o botão *"Aprofundar no Chat"* abre `/chat` diretamente. Se `user.llm_configured = false`, apresenta aviso não intrusivo com botão para **`Configurações → Provedor de IA`**.

### Camada Backend RPC (Somente Leitura)
- **FR11 (Endpoints RPC dedicados `inicio.*`):** Criar módulo RPC dedicado (`Adito/app/backend/nucleo/rpc/inicio.py`, registrado no servidor RPC) expondo métodos parametrizados somente-leitura sobre `dados.db`:
  - `inicio.filtros` — opções válidas de campus, anos, áreas, naturezas, programas e tipos disponíveis na base;
  - `inicio.visao_geral` — KPIs consolidados + série anual comparada + distribuição por grande área;
  - `inicio.pesquisa` — KPIs + séries de gráficos do domínio Pesquisa (Horizon);
  - `inicio.extensao` — KPIs + séries de gráficos do domínio Extensão (SRC);
  - `inicio.lista` — consulta paginada e filtrável com busca textual para cada entidade suportada em *Pesquisa* e *Extensão* (com suporte a modo exportação até teto seguro, ex.: `5.000` linhas).

---

## Business / Domain Rules

- **BR01 (Proteção de sigilo e anti-PII):** Nenhuma query de `inicio.*` pode consultar tabelas base 3FN fora das 8 views `vfact_*_resolved`, nem selecionar `flag_sigilo` (oculta em `views.json`), CPF, e-mail, telefone ou endereço residencial. Projetos sigilosos e orientações vinculadas já estão excluídos na definição das views (`WHERE COALESCE(pp.sigilo, 0) = 0`).
- **BR02 (Regra de filtro de `campus` e teto anual):**
  - A aba `Início` opera exclusivamente no **`Campus Serra`** (`CAMPUS_INICIO = "Serra"`) e com teto temporal **`<= 2026`** (`MAX_ANO_INICIO = 2026`, preservando `ano IS NULL` quando nenhum ano específico está filtrado).
  - Em `vfact_extensao_acao_resolved` e `vfact_extensao_equipe_execucao_resolved` (colunas multivalor `; `): filtrar campus com delimitação exata `('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'` (impedindo que `'Serra'` capture `'Centro-Serrano'`).
  - Nas demais 6 views: filtrar com `campus LIKE 'Serra'` (sem `%`).
- **BR03 (Contagem de obras únicas no Lattes):** Em `vfact_producao_cientifica_resolved`, toda contagem de produções/obras deve usar `COUNT(DISTINCT id_producao)` (nunca `SUM(flag_obra_unica)` com filtros), e autores distintos via `COUNT(DISTINCT id_pessoa_autor)`.
- **BR04 (Transparência financeira e limites da base):**
  - Valores monetários de bolsas (`SUM(investimento_total_estimado)`) devem sempre exibir indicação explícita de **estimativa calculada** (não folha de pagamento comprovada).
  - Extensão não possui valores monetários nem `data_fim` (recorte temporal usa `ano_cadastro`/`data_cadastro`).
  - Em projetos de pesquisa, manter ambos os registros (`CADASTRO_COMPLETO_SIGPESQ` e `INFERIDO_DE_ORIENTACAO`) no total geral, informando discretamente que registros inferidos possuem datas `NULL` quando houver filtro por ano.
- **BR05 (Ações de Extensão vs. SRC e Pendências):**
  - Na sub-aba *Extensão*, preservar transparência entre ações de `natureza LIKE 'Extensão'` e o total SRC (permitindo filtrar por `natureza` sem restringir indevidamente `tipo_acao = 'Projeto'`).
  - **Pendência de relatório:** `flag_relatorio_aprovado = 0` em `vfact_extensao_acao_resolved`.
  - **Ação sem participação registrada:** `NOT EXISTS (SELECT 1 FROM vfact_extensao_participacao_resolved p WHERE p.id_acao = a.id_acao)`.
  - **Extensionistas distintos:** união deduplicada por pessoa (`id_pessoa_coordenador` em `vfact_extensao_acao_resolved` ∪ `id_pessoa_membro` em `vfact_extensao_equipe_execucao_resolved`), sem misturar público atendido.
- **BR06 (Grupos certificados e rótulos de ausência):** Grupos certificados usam `situacao_grupo LIKE 'CERTIFICADO%'` (incluindo `'CERTIFICADO_NAO_ATUALIZADO'`). Em gráficos/rankings categóricos, excluir rótulos sentinela de ausência (`'Não Informado'`, `'Recurso Próprio / Sem Fomento'`, `'Sem Parceiro Demandante'`, `'Sem Instituição Parceira'`, `'Sem Grupo de Pesquisa Vinculado'`) quando o objetivo for destacar fomento externo, parcerias ou áreas válidas.
- **BR07 (Consistência com `rules.md`):** Os indicadores exibidos em `Início` devem produzir números coerentes com as regras documentadas em `Adito/app/contexts/pesquisa-extensao-ifes/rules.md` para os mesmos filtros.
- **BR08 (Link público do Lattes):** Na lista de Pesquisadores (Lattes), o link do currículo é montado dinamicamente como `http://lattes.cnpq.br/<id_lattes>` apenas quando `id_lattes` estiver preenchido (16 dígitos).

---

## Non-Functional Requirements

- **NFR01 (Desempenho local):** Os endpoints agregados (`inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao`) e paginados (`inicio.lista`) devem responder em `< 300 ms` (p95 local sobre `dados.db` de ~17k linhas) usando consultas SQLite parametrizadas e agregadas no banco, evitando trafegar tabelas completas desnecessariamente no STDIO.
- **NFR02 (Experiência visual e temas):** Seguir estritamente a identidade visual e tokens de cores do Adito (`style.css`: `bg-accent-light`, `text-accent`, `bg-accent`, `bg-surface`, `bg-surface-elevated`), suportar integralmente **tema claro e tema escuro**, layouts responsivos (`max-w-6xl`) e reutilizar `ChatResultChart.vue` com seletor de 5 formatos (*Barras verticais, Barras horizontais, Linhas, Área e Pizza*) idêntico ao Chat.
- **NFR03 (Acessibilidade):** Sub-abas com `role="tablist"` / `role="tab"` / `aria-selected`, botões/selects rotulados com `aria-label`, paginação navegável por teclado e estados explícitos de carregamento (`loading`), vazio (`empty state`) e erro com botão "Tentar novamente".
- **NFR04 (Segurança e validação de entrada):** Todos os parâmetros de `inicio.*` validados via `rpc/params.py` (allowlist de entidades, ordenação e limites de paginação); nenhuma interpolação direta de input do usuário em SQL (apenas `?` parametrizado e identificadores vindos de allowlist interna); execução estritamente em `connect_dados()` (`mode=ro`).
- **NFR05 (Zero novas dependências externas):** Não adicionar pacotes em `package.json`, `pyproject.toml` ou `Cargo.toml` (Regra 6 do `AGENTS.md`).
- **NFR06 (Compatibilidade retroativa de testes/scripts internos):** Manter os métodos legados `dashboard.kpis`, `dashboard.top_projects` e `dashboard.charts` em `rpc/dashboard.py` funcionais para não quebrar `scripts/teste_contrato.py` e `scripts/bench_backend.py`, bem como preservar 100% dos endpoints de `Meu painel`.

---

## User Scenarios

### Main flow
1. Usuário instala ou abre o Adito (já tendo baixado o `dados.db` com a chave institucional, mas **sem configurar chave de API de IA**).
2. O app abre automaticamente na aba **`Início`** (`/inicio`), sub-aba **`Visão Geral`**, com escopo fixo **`Campus Serra`** e **`Todos os anos`** (até `2026`).
3. O usuário vê os KPIs consolidados de Pesquisa e Extensão e o gráfico de evolução anual comparada (série histórica a partir de `2015` quando em *Todos os anos*, ou ano exato quando selecionado, inclusive `< 2015`).
4. O usuário clica na sub-aba **`Pesquisa e Produção`**, filtra por ano `2024`, alterna formatos de gráfico (`Barras`, `Linhas`, `Área`, `Pizza`), digita `"Robótica"` na busca local da lista de Grupos/Projetos e exporta o resultado filtrado para **Excel (`.xlsx`)**.
5. O usuário alterna para **`Extensão e Comunidade`**, confere os indicadores de público atendido e pendências de relatório (`flag_relatorio_aprovado = 0`), e exporta a lista de pendências em **CSV**.
6. Desejando fazer uma pergunta cruzada mais específica (ex.: *"Quais bolsistas de pesquisa também atuaram na equipe de extensão?"*), o usuário clica em uma pergunta sugerida ou em **"Aprofundar no Chat"**: se já tiver IA configurada, clicar em uma sugestão abre `/chat` em nova conversa e **envia a pergunta automaticamente**; se não tiver, vê orientação clara com link direto para `Configurações → Provedor de IA`.

### Alternative / Error / Edge cases
- **Primeiro uso sem `dados.db`:** `PrimeiroUsoDados` continua bloqueando/guiando o download da base antes da exibição da aba `Início`.
- **Filtro sem resultados:** quando a combinação de filtros (ex.: Campus + Ano + busca textual) retornar 0 registros, KPIs mostram `0`, gráficos exibem estado vazio amigável e tabela mostra mensagem clara com botão **"Limpar filtros"** (botão Exportar fica desabilitado).
- **Cancelamento de requisições concorrentes:** alternar rapidamente entre sub-abas ou filtros cancela requisições anteriores via `AbortController` (mesmo padrão de `useDashboardData`), evitando race conditions na UI.
- **Acesso à URL legada `#/dashboard`:** redireciona transparentemente para `#/inicio`.
- **Recarga de base após auto-update:** `dadosReloadSeq` dispara atualização silenciosa dos dados da sub-aba ativa mantendo os filtros válidos.
- **Exportação com caracteres especiais / fórmulas (`=`, `+`, `-`, `@`):** sanitizada automaticamente via `neutralizeFormulaText` em `exportData.ts`.

---

## Business / Domain Context
- Inspirado nos portais públicos do **IFES Serra Lab** (`ifesserra-lab.github.io/horizon` e `ifesserra-lab.github.io/src`), consolidando em um único desktop offline o que hoje exige navegar em dois sites separados.
- Alinhado às 8 views do `dados.db` (pós-EPIC-21 e PR #156) e às regras de `Adito/app/contexts/pesquisa-extensao-ifes/rules.md`.

## Technical Context & Constraints
- **Backend:** Python (`Adito/app/backend/nucleo/rpc/inicio.py` registrado em `rpc/registry.py`), utilizando `connect_dados()` (`core/datastore.py`) com `LIKE` case/acento-insensível nativo do Adito e validação via `rpc/params.py`.
- **Frontend:** Vue 3 (`<script setup lang="ts">`), Tailwind CSS, `ChatResultChart.vue` (`vue3-apexcharts`), `lucide-vue-next`, `src/common/api/core.ts` (`call()`), `src/common/api/export.ts` (`exportarTabela()`), `src/common/composables/useAtualizacoes.ts` (`dadosReloadSeq`) e `src/modules/auth/composables/useAuth.ts` (`user.llm_configured`).
- **Módulo no frontend:** `src/modules/inicio/` (separando `Início` de `Meu painel`), com composable `useInicioData.ts` e componentes focados por responsabilidade (`InicioFiltersBar`, `InicioKpiGrid`, `InicioChartCard`, `InicioEntityTable`, `InicioChatBridge`, `InicioVisaoGeralTab`, `InicioPesquisaTab`, `InicioExtensaoTab`).
- **Testes:** `Adito/app/backend/nucleo/core/test_inicio_rpc.py` (incluído em `make test-core`), Vitest (`tests/unit/InicioView.spec.ts`, `tests/unit/InicioEntityTable.spec.ts`) e Playwright (`tests/e2e/inicio.spec.ts`, `tests/e2e/live-core.spec.ts` + atualização do `tauriMock.ts` com handlers `inicio.*`).

## Quality Attributes
- **Testability:** consultas RPC desacopladas de UI e testáveis diretamente sobre SQLite sintético e `dados.db` real; componentes Vue testáveis com Vitest (`getByRole`/`getByLabel`) e fluxos principais cobertos no Playwright mock.
- **Maintainability:** helpers SQL reutilizáveis para cláusulas de campus/ano por view no backend e componentes modulares por sub-aba no frontend (evitando monolito de >1000 linhas em um único `.vue`).
- **Reliability:** proteção contra race conditions (`AbortController`), fallback gracioso se alguma view estiver vazia e tratamento explícito de erros RPC.
- **Security:** queries parametrizadas + allowlist rígida + somente leitura sobre as 8 views fato (sem sigilo nem PII).

## Assumptions
- **A01:** Os endpoints legados `dashboard.kpis`, `dashboard.top_projects` e `dashboard.charts` permanecem no backend (`rpc/dashboard.py`) para compatibilidade com `teste_contrato.py` e `bench_backend.py`, enquanto a UI antiga `DashboardView.vue` é substituída pela rota `/inicio` (com redirect `/dashboard → /inicio`).
- **A02:** O teto padrão de exportação CSV/Excel para listas filtradas na aba `Início` será de até **5.000 linhas** por exportação (avisando caso o recorte exceda esse teto), suficiente para todas as tabelas de projetos/ações/grupos/pesquisadores e boa parte das produções sem travar o webview.
- **A03:** A paginação padrão das listas pesquisáveis será de **10 ou 20 linhas por página** (com busca debounced ~300 ms), evitando poluição visual na página de dashboard.
- **A04:** Os testes E2E existentes que abrem `/` esperando cair em `/chat` serão atualizados para navegar para `/chat` (ou validar `/inicio` como entrada), preservando 100% da cobertura anterior.
- **A05:** No ambiente Tauri, links externos do Lattes (`http://lattes.cnpq.br/<id_lattes>`) abrem com `target="_blank" rel="noopener noreferrer"` (mesmo padrão seguro já usado no app).

## Out of Scope
- Módulo **Egressos** do Horizon (não existe no `dados.db`).
- Grafos interativos de rede/coautoria (`PeopleNetworkOverview`) e páginas/fichas individuais detalhadas por entidade.
- Botão *"Fixar no Meu painel"* nos gráficos de `Início` e exportação em PDF.
- Embed/iframe de páginas web externas ou uso de LLM para renderizar a aba `Início`.
- Mudanças no DDL de `04_fatos_views.sql` ou adição de dependências externas.

## Open Questions
- Nenhuma pergunta bloqueante aberta.

## Key Decisions Proposed
1. **Namespace RPC dedicado (`inicio.*`) mantendo `dashboard.*` legado intacto:** evita quebrar `scripts/teste_contrato.py`, `scripts/bench_backend.py` e `tests/unit/core.spec.ts`, ao mesmo tempo que entrega uma API limpa e orientada às 8 views.
2. **Arquitetura modular no frontend (`src/modules/inicio/`):** separar `Início` (painel institucional fixo) de `Meu painel` (`src/modules/dashboard/views/MeuDashboardView.vue`), com componentes pequenos e focados por sub-aba + componente reutilizável de tabela pesquisável/paginada/exportável.
3. **Alinhamento estrito de regras de negócio no backend:** centralizar em `rpc/inicio.py` os helpers de filtro de campus (multivalor delimitado por `; ` em `extensao_acao`, `extensao_participacao` e `extensao_equipe_execucao` vs. único nas demais views, fixado em `Campus Serra` e `<= 2026`), defesa em profundidade de `flag_sigilo` e métricas (`COUNT(DISTINCT id_producao)`, preservação de agregados na busca local) para garantir paridade exata com `rules.md`.
4. **Rota padrão `/` → `/inicio` + redirect `/dashboard` → `/inicio`:** transforma o Adito em ferramenta útil imediatamente para qualquer usuário sem token de API, mantendo o Chat a 1 clique na sidebar ou pelos atalhos contextuais.

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado sem alterações no Checkpoint R1 (2026-12-07).

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
