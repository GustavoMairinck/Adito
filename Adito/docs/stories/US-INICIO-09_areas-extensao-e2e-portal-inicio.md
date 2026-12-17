# User Story: US-INICIO-09 Áreas de Conhecimento, Extensão e Comunidade e Suíte E2E Completa do Portal

**Epic:** EPIC-25 — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (slice 4)
**Story Points:** 5
**Sprint:** A definir
**Status:** Backlog
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou comunidade externa)
**Eu quero** explorar **Áreas de Conhecimento** transversalmente e consultar o catálogo e as fichas detalhadas de **Ações de Extensão e Comunidade** do Campus Serra
**Para que** o portal offline cubra 100% das frentes de Pesquisa e Extensão disponíveis no `dados.db`, com navegação ponta a ponta validada por testes E2E.

### Contexto Adicional

- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-horizon.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-horizon.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR11`–`FR12`, `FR13` (item 7), `BR01`–`BR03`, `BR06`–`BR07`, `NFR01`–`NFR05`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (Áreas de Conhecimento — `/inicio/areas` e `/inicio/areas/:slug` — FR11, BR01–BR03):** RPCs em `rpc/inicio_portal.py` agregam transversalmente `grande_area` e `area_conhecimento` entre pesquisadores, grupos, projetos (não sigilosos), bolsas e ações de extensão do Campus Serra (`<= 2026`); a tela `/inicio/areas` exibe os cards/contadores por grande área e `/inicio/areas/:slug` exibe o drill-down com acesso rápido às entidades relacionadas daquela área.
- [ ] **Criterio 2 (Catálogo e Detalhe de Extensão e Comunidade — `/inicio/extensao` e `/inicio/extensao/:id` — FR12, FR13.7, BR01, BR02, BR06, BR07):** aplica o filtro multivalor do SRC (`('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'`, sem capturar `Centro-Serrano`); `/inicio/extensao` oferece busca e filtros (ano de cadastro, tipo, natureza, grande área, fomento/relatório); `/inicio/extensao/:id` exibe título, ação pai, processo, cadastro, tipo/natureza/área, órgão de fomento, status do relatório aprovado, `url_detalhe` validada (`https?://`), coordenador (clicável quando possuir perfil), KPIs da ação (público atendido distinto, participações, certificados emitidos, carga horária total) e equipe de execução (papel, vínculo, período).
- [ ] **Criterio 3 (Integração completa dos 8 catálogos + Busca Global — FR02, FR03):** todos os 8 cards-atalho da Home e todas as categorias da Busca Global navegam ponta a ponta para seus catálogos e páginas de detalhe sem nenhuma rota pendente ou link quebrado.
- [ ] **Criterio 4 (Suíte E2E completa — NFR05):** cobertura Playwright mock (`inicio.spec.ts` + `tauriMock.ts`) e live (`live-core.spec.ts`) validando Home, Busca Global, navegação pelos catálogos, abertura de páginas de detalhe, cruzamento entre entidades, alternância para `/inicio/painel` e ponte para `/chat?novo=1`; todas as suítes (`core.test_inicio*`, `teste_contrato.py`, `npm run build`, `npm run test:unit`, `npm run test:e2e`, `make test-e2e-live`) 100% verdes.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Fechamento de catálogos/detalhes somente-leitura e suíte E2E do módulo `inicio`, sem boundary público externo.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec — requisitos consolidados em `Adito/docs/requirements/portal-inicio-horizon.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract YAML externo — contrato RPC interno validado por `referencia.json` e `teste_contrato.py`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** `ApiError(404)` para área/ação inexistente ou fora do Campus Serra
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/rpc/inicio_portal.py`
  - `Adito/app/backend/nucleo/core/test_inicio_portal.py`
  - `Adito/app/scripts/contrato/referencia.json`
  - `Adito/app/frontend-vue/src/router/`
  - `Adito/app/frontend-vue/src/modules/inicio/` (views de Áreas de Conhecimento e Extensão e Comunidade)
  - `Adito/app/frontend-vue/tests/unit/`
  - `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts`
  - `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/live-core.spec.ts`

---

## Notas Tecnicas

- **Slug de `grande_area`:** normalizar sem acento/minúsculo (ou passar `grande_area` via parâmetro/slug canônico resolvido no backend com `unaccent_lower`) para evitar problemas de encoding na URL.
- **Filtro multivalor SRC:** garantir nos testes unitários que ações de `'Centro-Serrano'` nunca entrem no catálogo nem no detalhe de Extensão.

---

## Plano de Testes

- [ ] **Unitário Backend (`core.test_inicio_portal`):** agregação transversal de `areas`, drill-down por área, catálogo e detalhe de `extensao` (KPIs de participação/certificados/carga horária, equipe de execução, exclusão de `Centro-Serrano` e `404` para ID fora do campus).
- [ ] **Contrato (`scripts/teste_contrato.py`):** 100% dos métodos `inicio.*` validados.
- [ ] **Unitário Frontend (Vitest):** views de Áreas e Extensão, validação de `url_detalhe`, estados vazios e 404.
- [ ] **E2E (Playwright mock + live):** jornada completa Home → Busca Global → Catálogo → Detalhe → Cruzamento → Painel Analítico → Chat.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Implementar RPCs de `areas` e `extensao` (catálogo + detalhe) em `rpc/inicio_portal.py` + `core/test_inicio_portal.py` + `referencia.json`
- [ ] **[TASK-002]** Criar views de Áreas de Conhecimento (`/inicio/areas`, `/inicio/areas/:slug`) e Extensão e Comunidade (`/inicio/extensao`, `/inicio/extensao/:id`) e registrar rotas
- [ ] **[TASK-003]** Expandir `tauriMock.ts`, `inicio.spec.ts` e `live-core.spec.ts` para cobertura ponta a ponta do portal e rodar toda a suíte de validação

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios, contrato, E2E (mock + live) e build passando
- [ ] Documentacao atualizada (`US-INICIO-09`, `product_backlog.md`)
