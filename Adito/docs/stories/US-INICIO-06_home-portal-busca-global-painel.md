# User Story: US-INICIO-06 Home do Portal (`/inicio`), Busca Global Unificada e Painel Analítico em `/inicio/painel`

**Epic:** EPIC-25 — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (slice 1)
**Story Points:** 5
**Sprint:** A definir
**Status:** Concluída (UX evoluída em `US-INICIO-10`)
**Behavior Change Esperado:** YES

> **Nota de evolução:** Durante o refinamento visual com o usuário (`US-INICIO-10`), a abertura padrão de `/inicio` permaneceu no Painel (`Visão Geral`) com navegação em 2 níveis (`InicioPortalNav.vue`) e busca compacta posicionada no cabeçalho de cada diretório em `InicioCatalogoView.vue` (substituindo `InicioHomeView.vue`, `InicioGlobalSearch.vue` e os RPCs `inicio.portal_resumo`/`inicio.buscar`, removidos para evitar código morto). O composable `useInicioPortal.ts` concentra `inicio.catalogo` e `inicio.detalhe`.

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou visitante do IFES Campus Serra)
**Eu quero** abrir o aplicativo em uma **Home de descoberta estilo Horizon** (`/inicio`) com **Busca Global Unificada**, **8 cards-atalho com contadores reais** e alternador em 1 clique para o **Painel Analítico (`/inicio/painel`)**
**Para que** eu consiga pesquisar qualquer pessoa, grupo, projeto, bolsa, produção, área ou ação de extensão 100% offline e sem token de IA, preservando todos os gráficos e KPIs executivos já existentes.

### Contexto Adicional

- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-horizon.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-horizon.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR01`–`FR04`, `BR01`–`BR04`, `NFR01`–`NFR05`, `A01`, `A03`, `A04`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (Backend `rpc/inicio_portal.py` — `inicio.portal_resumo` e `inicio.buscar` — FR02, FR03, BR01–BR04, A01, A03):** criar submódulo `Adito/app/backend/nucleo/rpc/inicio_portal.py` registrado em `rpc/registry.py` e em `scripts/contrato/referencia.json`, expondo:
  - `inicio.portal_resumo`: retorna os contadores reais dos 8 catálogos do Campus Serra (`<= 2026`, `COALESCE(flag_sigilo, 0) = 0`, obras deduplicadas por `id_producao`, filtro multivalor `'; Serra; '` nas views do SRC sem capturar `Centro-Serrano`).
  - `inicio.buscar`: recebe `{ q, limit? }` (default `5`, máx. `15` por categoria), aplica normalização sem acento e sem caixa (`unaccent_lower`) e retorna resultados agrupados por tipo (`pesquisadores`, `estudantes`, `grupos`, `projetos`, `bolsas`, `producoes`, `areas`, `extensao`), sem expor `flag_sigilo` nem PII.
- [ ] **Criterio 2 (Navegação `/inicio/*` e Painel preservado em `/inicio/painel` — FR01, FR04):** manter item único **`Início`** ativo na `SidebarNav.vue` para todas as sub-rotas `/inicio/*`; preservar `/` → `/inicio` e `/dashboard` → `/inicio`; expor o Painel Analítico atual (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`, filtros, 4 KPIs, gráficos e `anos_minimos`) em `/inicio/painel` sem regressão, com alternador em 1 clique (**`Explorar`** | **`Painel Analítico`**) no topo.
- [ ] **Criterio 3 (Home do Portal em `/inicio` — FR02, FR03, NFR01, NFR04):** exibir cabeçalho enxuto + botão `Atualizar`, barra de **Busca Global Unificada** com debounce e resultados agrupados (incluindo estado vazio amigável), grade de **8 cards-atalho** com contadores reais e bloco discreto **"Perguntar no Chat"** (`/chat?novo=1`), 100% funcional sem chave de IA (`llm_configured = false`), nos temas claro e escuro, e reagindo a `dadosReloadSeq`.
- [ ] **Criterio 4 (Validação automatizada — NFR05):** testes unitários backend (`core.test_inicio_portal` / `core.test_inicio_rpc`), `scripts/teste_contrato.py`, `npm run build`, `npm run test:unit`, `npm run test:e2e` (`inicio.spec.ts`, `navigation.spec.ts`, `tauriMock.ts`) e `make test-e2e-live` (`live-core.spec.ts`) todos passando sem novas dependências externas.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Comportamento observável de UI e RPCs internos desktop consumidos exclusivamente pelo módulo `inicio` do frontend, sem boundary externo público.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec — requisitos consolidados em `Adito/docs/requirements/portal-inicio-horizon.md` e verificados por testes unitários, contrato interno e E2E.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract YAML externo — contrato RPC interno validado por `Adito/app/scripts/contrato/referencia.json` e `scripts/teste_contrato.py`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** `ApiError` do núcleo RPC (`rpc/errors.py`)
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/rpc/inicio.py` (helpers reutilizáveis de campus/sigilo/ano)
  - `Adito/app/backend/nucleo/rpc/inicio_portal.py` (novo)
  - `Adito/app/backend/nucleo/rpc/registry.py`
  - `Adito/app/backend/nucleo/core/test_inicio_portal.py` (novo)
  - `Adito/app/scripts/contrato/referencia.json`
  - `Adito/app/frontend-vue/src/router/` (rotas `/inicio` e `/inicio/painel`)
  - `Adito/app/frontend-vue/src/common/components/SidebarNav.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/` (`types.ts`, `composables/useInicioPortal.ts`, `views/InicioHomeView.vue`, `views/InicioView.vue`, `components/InicioNavBar.vue`, `components/InicioGlobalSearch.vue`)
  - `Adito/app/frontend-vue/tests/unit/InicioView.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts`
  - `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/navigation.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/live-core.spec.ts`

---

## Notas Tecnicas

- Reaproveitar `_campus_clause`, `_extensao_campus_clause`, `_nao_sigiloso_clause` e `MAX_ANO_INICIO` de `rpc/inicio.py` sem duplicação.
- Registrar função SQLite `unaccent_lower` (`unicodedata.normalize('NFKD', ...)`) na conexão somente-leitura usada por `inicio_portal.py` para busca accent-insensitive e case-insensitive.
- Em `InicioHomeView.vue`, enquanto os catálogos dos slices 2–4 não estiverem implementados, ou logo que existirem rotas dedicadas, manter navegação consistente sem links mortos.

---

## Plano de Testes

- [ ] **Unitário Backend (`core.test_inicio_portal`):** `inicio.portal_resumo` (contagens sintéticas + `dados.db` real, exclusão de sigilo, teto `<= 2026`, `Centro-Serrano` excluído) e `inicio.buscar` (busca sem acento, agrupamento por categoria, respeito a `limit`, consulta vazia).
- [ ] **Contrato (`scripts/teste_contrato.py`):** validar registro de `inicio.portal_resumo` e `inicio.buscar`.
- [ ] **Unitário Frontend (Vitest):** renderização da Home `/inicio`, busca global com debounce e estado vazio, alternador `Explorar` / `Painel Analítico`, preservação do Painel em `/inicio/painel`.
- [ ] **E2E (Playwright mock + live):** abertura em `/inicio`, busca global, navegação para `/inicio/painel`, filtros/gráficos do Painel e ponte para `/chat?novo=1`.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Criar `rpc/inicio_portal.py` (`inicio.portal_resumo`, `inicio.buscar`, `unaccent_lower`), registrar em `rpc/registry.py` e `referencia.json`, e criar `core/test_inicio_portal.py`
- [ ] **[TASK-002]** Criar `InicioHomeView.vue`, `InicioNavBar.vue`, `InicioGlobalSearch.vue`, `useInicioPortal.ts` e configurar rotas `/inicio` e `/inicio/painel` + estado ativo na `SidebarNav.vue`
- [ ] **[TASK-003]** Atualizar `tauriMock.ts`, `InicioView.spec.ts`, `inicio.spec.ts`, `navigation.spec.ts`, `live-core.spec.ts` e validar build + suíte completa

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios, contrato, E2E (mock + live) e build passando
- [ ] Documentacao atualizada (`US-INICIO-06`, `product_backlog.md`)
