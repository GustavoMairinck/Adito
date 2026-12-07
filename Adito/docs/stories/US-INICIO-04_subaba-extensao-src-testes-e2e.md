# User Story: [US-INICIO-04] Sub-aba `Extensão` (SRC) + suíte completa de testes unitários e E2E (`Vitest` + `Playwright`)

**Epic:** EPIC-22 — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta (Vertical Slice 2)  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Review  
**Behavior Change Esperado:** YES

---

## Historia

**Como** coordenador, extensionista ou gestor do IFES  
**Eu quero** acompanhar ações de extensão, público atendido, certificados, equipe de execução, fomento externo, pendências de relatório e ações sem participação na sub-aba **`Extensão`**, com busca local, exportação CSV/Excel e suíte completa de testes automatizados  
**Para que** o painel do SRC esteja integrado ao Adito sem exigir chave de API e toda a nova jornada de entrada tenha regressão garantida.

### Contexto Adicional

Origem: [inicio-pesquisa-extensao.md](../discovery/inicio-pesquisa-extensao.md) e [inicio-pesquisa-extensao.md](../requirements/inicio-pesquisa-extensao.md) (`FR04`, `FR08`–`FR10`, `BR02`, `BR04`–`BR07`, `NFR02`, `NFR03`, `NFR05`). Fecha o `EPIC-22` com a sub-aba *Extensão e Comunidade* (sem menção a `SRC` na UI) reutilizando `InicioEntityTable.vue` e `InicioChartCard.vue`, atualização do mock E2E (`tauriMock.ts`) e validação completa (`build` + `core.test_inicio_rpc` + `test:unit` + `test:e2e`).

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Critério 1 (KPIs de Extensão/SRC — FR08, BR04, BR05):** Exibe KPIs de Ações (Extensão / total SRC), Público Atendido (participações + pessoas distintas + certificados + carga horária), Extensionistas distintos (coordenadores + equipe de execução, sem público atendido), Ações com Fomento Externo, Pendências de Relatório (`flag_relatorio_aprovado = 0`) e Ações sem Participação registrada, com indicação clara de que Extensão não possui valores R$ nem data de término.
- [ ] **Critério 2 (Filtros próprios e gráficos ApexCharts — FR04, FR08, NFR02):** Oferece filtros específicos de Extensão (natureza, tipo de ação, grande área) integrados ao Campus/Ano globais, mais gráficos ApexCharts (claro/escuro, tooltips limpos, `accessibility.enabled = false`, `role="img"` + `aria-label`, `overflow-visible`, `followCursor: true`): (1) evolução anual de ações e público atendido; (2) distribuição por tipo de ação e natureza; (3) top temas/grandes áreas, equipe por vínculo/papel e órgãos de fomento externo.
- [ ] **Critério 3 (Listas pesquisáveis e exportação CSV/Excel — FR08, FR09):** Reutiliza `InicioEntityTable.vue` alternando entre **Ações de Extensão**, **Fomento Externo**, **Pendências de Relatório**, **Ações sem Participação** e **Extensionistas / Equipe de Execução**, com busca textual local, paginação e exportação CSV/Excel (`.xlsx`) via `exportarTabela`.
- [ ] **Critério 4 (Atalhos para o Chat — FR10):** Perguntas sugeridas contextuais de Extensão (ex.: ações com maior público, extensão + pesquisa, fomento externo) integradas ao `InicioChatBridge.vue`.
- [ ] **Critério 5 (Mock E2E e cobertura automatizada completa — NFR03, SC05):**
  - Atualizar `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts` com handlers `inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao` e `inicio.lista`.
  - Atualizar specs E2E existentes impactados pela mudança de rota padrão `/` → `/inicio` sem perder cobertura.
  - Adicionar `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts` cobrindo: abertura padrão em `/inicio` sem token de API (`llm_configured = false`), navegação nas 3 sub-abas, troca de filtro de campus/ano, busca local, exportação CSV/Excel, redirect `/dashboard` → `/inicio` e clique em atalho para o Chat.
- [ ] **Critério 6 (Todas as suítes verdes — SC05):** `make test-core`, `npm run build`, `npm run test:unit` e `npm run test:e2e` passam 100% verdes.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Interface de Extensão sobre RPCs internos já entregues na `US-INICIO-01` + atualização da suíte automatizada existente (Vitest e Playwright mock).
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US não exige Spec governada; critérios e regras estão formalizados nos Requirements aprovados (`FR08`, `FR09`, `BR02`, `BR04`–`BR07`).
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US não exige Contract governado; usa os RPCs internos `inicio.extensao` e `inicio.lista`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/frontend-vue/src/modules/inicio/components/InicioExtensaoTab.vue`, `Adito/app/frontend-vue/src/modules/inicio/views/InicioView.vue`, `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts`, `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts`, specs E2E/unitários impactados pela rota padrão `/inicio`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `InicioExtensaoTab.vue`, `InicioView.vue`, `tests/e2e/helpers/tauriMock.ts`, `tests/e2e/inicio.spec.ts`, specs E2E existentes (`chat.spec.ts`, `dashboard.spec.ts`, etc., conforme auditoria).
- **APIs necessarias:** `inicio.extensao`, `inicio.lista`, `exportarTabela`.
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** `vfact_extensao_acao_resolved`, `vfact_extensao_participacao_resolved`, `vfact_extensao_equipe_execucao_resolved`.
- **Erros observaveis esperados:** estado de erro com retry se `inicio.extensao` ou `inicio.lista` falhar; toast em falha de exportação.

### Dependencias

- [ ] `US-INICIO-01`, `US-INICIO-02` e `US-INICIO-03` concluídas.

### Consideracoes de Performance

- Carregamento lazy da sub-aba *Extensão* apenas ao selecioná-la; paginação server-side em `inicio.lista` mantém renderização leve mesmo com 6,7k participações.

---

## Plano de Testes

### Testes Unitarios

- [ ] `InicioExtensaoTab.spec.ts`: KPIs de pendências/sem participação, filtros de natureza/tipo, gráficos acessíveis, integração com `InicioEntityTable`.

### Testes de Integracao / E2E

- [ ] `tests/e2e/inicio.spec.ts`: abertura padrão em `/inicio` sem chave de API, 3 sub-abas, filtros, busca local, exportação CSV/Excel, redirect `/dashboard` → `/inicio` e ponte para `/chat`.
- [ ] Regressão completa: `make test-core`, `npm run build`, `npm run test:unit`, `npm run test:e2e`.

### Testes Manuais

- [ ] Validar em `make desktop` (ou `npm run dev` + dados reais) a abertura inicial sem token de API e alternância entre temas claro e escuro.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Implementar `InicioExtensaoTab.vue` (filtros de Extensão, KPIs, gráficos ApexCharts, integração com `InicioEntityTable` e atalhos para o Chat) e conectar em `InicioView.vue` (3h)
- [ ] **[TASK-002]** Atualizar `tests/e2e/helpers/tauriMock.ts` com handlers `inicio.*` e ajustar specs E2E/unitários impactados pela nova rota padrão `/` → `/inicio` (2h)
- [ ] **[TASK-003]** Criar `InicioExtensaoTab.spec.ts` e `tests/e2e/inicio.spec.ts` cobrindo toda a jornada sem token de API (3h)
- [ ] **[TASK-004]** Executar validação final completa (`make test-core`, `npm run build`, `npm run test:unit`, `npm run test:e2e`) (1h)

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Todas as suites passando (`make test-core`, `npm run build`, `npm run test:unit`, `npm run test:e2e`)
- [ ] `Behavior change` documentado no PR
