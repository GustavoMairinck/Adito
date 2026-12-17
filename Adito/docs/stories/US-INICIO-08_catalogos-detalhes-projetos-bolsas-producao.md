# User Story: US-INICIO-08 Catálogos e Páginas de Detalhe de Projetos, Bolsas/Orientações e Produção Científica

**Epic:** EPIC-25 — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (slice 3)
**Story Points:** 8
**Sprint:** A definir
**Status:** Backlog
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou parceiro)
**Eu quero** pesquisar, filtrar e abrir fichas detalhadas de **Projetos de Pesquisa**, **Bolsas e Orientações** e **Produção Científica** do Campus Serra
**Para que** eu acompanhe projetos aprovados, investimento estimado em fomento, planos de trabalho e obras científicas únicas com navegação cruzada entre coordenadores, orientandos e coautores.

### Contexto Adicional

- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-horizon.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-horizon.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR08`–`FR10`, `FR13` (itens 4–6), `BR01`–`BR07`, `NFR01`–`NFR05`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (RPCs paginados de catálogo e detalhe — FR08–FR10, FR13, BR01–BR04, NFR02):** adicionar em `rpc/inicio_portal.py` (e registrar em `referencia.json`) os métodos somente-leitura para listagem paginada e detalhe por ID de:
  - **Projetos de Pesquisa** (`id_projeto`, sempre com `COALESCE(flag_sigilo, 0) = 0`, sem expor `flag_sigilo`, retornando `404` para projeto sigiloso ou de outro campus);
  - **Bolsas e Orientações** (`id_orientacao`, respeitando teto `<= 2026`);
  - **Produção Científica** (`id_producao`, deduplicado por `id_producao` na listagem e trazendo lista consolidada de coautores no detalhe).
- [ ] **Criterio 2 (Catálogo e Detalhe de Projetos — FR08, FR13.4, BR03, BR07):** `/inicio/projetos` oferece busca e filtros (ano de início, natureza, grande área, parecer/aprovado); `/inicio/projetos/:id` exibe origem, natureza, parecer, status de aprovação, período/duração, grande área/área, palavras-chave, coordenador clicável, parceiros demandantes, grupos vinculados e bolsas/planos de trabalho vinculados (clicáveis).
- [ ] **Criterio 3 (Catálogo e Detalhe de Bolsas e Orientações — FR09, FR13.5, BR05, BR07):** `/inicio/bolsas` oferece busca e filtros (ano, programa de fomento, modalidade, agência financiadora); `/inicio/bolsas/:id` exibe plano de trabalho, código, edital, programa, modalidade, agência, período/duração, valor mensal e investimento total **explicitamente rotulados como estimativa calculada**, status (cancelado/relatório enviado) e links clicáveis para orientador, estudante e projeto.
- [ ] **Criterio 4 (Catálogo e Detalhe de Produção Científica — FR10, FR13.6, BR04, BR06, BR07):** `/inicio/producoes` lista obras únicas com busca (título, autores, veículo, DOI/ISSN) e filtros (ano, tipo macro, subtipo); `/inicio/producoes/:id` exibe tipo/subtipo, ano, natureza do artigo, veículo/periódico, link DOI (`https://doi.org/...` validado), ISSN/ISBN e lista de coautores (clicáveis quando no campus).
- [ ] **Criterio 5 (Qualidade e testes — NFR03–NFR05):** auto-reload via `dadosReloadSeq`, breadcrumbs, acessibilidade e testes unitários backend/frontend + contrato + build passando.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Catálogos e fichas somente-leitura consumidos internamente pelo frontend desktop do Adito.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec — requisitos consolidados em `Adito/docs/requirements/portal-inicio-horizon.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract YAML externo — contrato RPC interno validado por `referencia.json` e `teste_contrato.py`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** `ApiError(404)` para IDs inexistentes/sigilosos/fora do escopo
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/rpc/inicio_portal.py`
  - `Adito/app/backend/nucleo/core/test_inicio_portal.py`
  - `Adito/app/scripts/contrato/referencia.json`
  - `Adito/app/frontend-vue/src/router/`
  - `Adito/app/frontend-vue/src/modules/inicio/` (views/componentes de Projetos, Bolsas e Produção Científica)
  - `Adito/app/frontend-vue/tests/unit/` e `tests/e2e/helpers/tauriMock.ts`

---

## Notas Tecnicas

- **Proteção contra sigilo (BR03):** validar no teste backend que tentar abrir `/inicio/projetos/:id` com `flag_sigilo = 1` retorna `404` e que projetos sigilosos não aparecem na listagem nem em relacionamentos cruzados de bolsas/pesquisadores.
- **Deduplicação de produção (BR04):** usar `GROUP BY id_producao` com `GROUP_CONCAT(DISTINCT nome_autor)` (formatado com `', '`) na listagem, mantendo a contagem total igual a `COUNT(DISTINCT id_producao)`.

---

## Plano de Testes

- [ ] **Unitário Backend (`core.test_inicio_portal`):** catálogos e detalhes de `projetos`, `bolsas` e `producoes`, bloqueio de projeto sigiloso (`404`), deduplicação de obras e teto `<= 2026`.
- [ ] **Contrato (`scripts/teste_contrato.py`):** novos métodos registrados e coerentes.
- [ ] **Unitário Frontend (Vitest):** filtros, paginação, rotulagem explícita de estimativa em bolsas, link DOI seguro e navegação cruzada entre projeto ↔ orientador ↔ estudante ↔ bolsa.
- [ ] **Build (`npm run build`):** sem erros de TypeScript/Vite.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Implementar RPCs de catálogo e detalhe de `projetos`, `bolsas` e `producoes` em `rpc/inicio_portal.py` + `core/test_inicio_portal.py` + `referencia.json`
- [ ] **[TASK-002]** Criar views de catálogo e detalhe para Projetos, Bolsas/Orientações e Produção Científica sob `src/modules/inicio/` e registrar rotas
- [ ] **[TASK-003]** Conectar cruzamentos com Pessoas/Grupos, atualizar mocks/testes Vitest e validar suíte

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios, contrato e build passando
- [ ] Documentacao atualizada (`US-INICIO-08`, `product_backlog.md`)
