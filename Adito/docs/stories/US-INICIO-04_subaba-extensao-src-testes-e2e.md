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

- [x] **Critério 1 (KPIs de Extensão e Comunidade — FR08, BR04, BR05):** Exibe KPIs de Ações cadastradas, Público Atendido (participações + pessoas distintas + certificados + carga horária), Extensionistas distintos (coordenadores + equipe de execução, sem público atendido), Ações com Fomento Externo, Pendências de Relatório (`flag_relatorio_aprovado = 0`) e Ações sem Participação registrada, com aviso claro sobre ausência de valores R$ e colunas de ano utilizadas (`ano_cadastro`, `ano_participacao` e `ano_inicio`).
- [x] **Critério 2 (Filtros próprios e gráficos padrão Adito — FR04, FR08, NFR02):** Oferece filtros específicos de Extensão (natureza, tipo de ação, grande área) integrados ao Ano global e ao escopo Campus Serra, mais 4 gráficos via `InicioChartCard.vue` (`ChatResultChart.vue` + seletor de 5 formatos): evolução anual de ações e público, ações por tipo, temas/grandes áreas e equipe de execução por vínculo.
- [x] **Critério 3 (Listas pesquisáveis e exportação CSV/Excel — FR08, FR09):** Reutiliza `InicioEntityTable.vue` alternando entre **Ações de Extensão**, **Fomento Externo**, **Pendências de Relatório**, **Ações sem Participação** e **Extensionistas e equipe**, com busca textual local (inclusive por papel `"Coordenador"`), paginação e exportação CSV/Excel (`.xlsx`) via `exportarTabela`.
- [x] **Critério 4 (Atalhos para o Chat — FR10):** Perguntas sugeridas contextuais de Extensão e Comunidade integradas ao `InicioChatBridge.vue` com envio automático em nova conversa quando há IA configurada.
- [x] **Critério 5 (Mock E2E e cobertura automatizada completa — NFR03, SC05):**
  - Atualizado `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts` com handlers `inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao` e `inicio.lista`.
  - Atualizados `dashboard.spec.ts`, `navigation.spec.ts` e `live-core.spec.ts` para a nova rota padrão `/` e redirect `/dashboard` → `/inicio`.
  - Adicionado `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts` cobrindo: abertura padrão em `/inicio` sem token de API (`llm_configured = false`), badge `Campus Serra`, navegação nas 3 sub-abas, troca de tipo de gráfico, busca local, link Lattes, exportação CSV e ponte/auto-envio para `/chat`.
- [x] **Critério 6 (Todas as suítes verdes — SC05):** `core.test_inicio_rpc` (7/7), `npm run build` (0 erros), `npm run test:unit` (158/158), `npm run test:e2e` (43/43) e `make test-e2e-live` (2/2) passando 100% verdes.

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

- [x] `US-INICIO-01`, `US-INICIO-02` e `US-INICIO-03` concluídas.

### Consideracoes de Performance

- Carregamento lazy da sub-aba *Extensão* apenas ao selecioná-la; paginação server-side em `inicio.lista` mantém renderização leve mesmo com 6,7k participações.

---

## Plano de Testes

### Testes Unitarios

- [x] `InicioView.spec.ts` + `InicioEntityTable.spec.ts`: alternância para *Extensão e Comunidade*, recarga pelo botão *Atualizar*, formatação de ano e exportação via `exportarTabela`.

### Testes de Integracao / E2E

- [x] `tests/e2e/inicio.spec.ts`: abertura padrão em `/inicio` sem chave de API, 3 sub-abas, troca de tipo de gráfico, busca local, link Lattes, exportação CSV e ponte/auto-envio para `/chat`.
- [x] `tests/e2e/live-core.spec.ts`: validação ponta a ponta contra núcleo Python real + `dados.db` (`make test-e2e-live` 2/2).
- [x] Regressão completa: `core.test_inicio_rpc`, `npm run build`, `npm run test:unit`, `npm run test:e2e` e `make test-e2e-live`.

### Testes Manuais

- [x] Validada abertura inicial sem token de API, paleta oficial do Adito e alternância entre temas claro e escuro.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Implementar `InicioExtensaoTab.vue` (filtros de Extensão, KPIs, 4 gráficos `InicioChartCard`, integração com `InicioEntityTable` e atalhos para o Chat) e conectar em `InicioView.vue` (3h)
- [x] **[TASK-002]** Atualizar `tests/e2e/helpers/tauriMock.ts` com handlers `inicio.*` e ajustar `dashboard.spec.ts`, `navigation.spec.ts` e `live-core.spec.ts` para a rota padrão `/` → `/inicio` (2h)
- [x] **[TASK-003]** Criar `tests/e2e/inicio.spec.ts` e ampliar testes unitários Vitest cobrindo toda a jornada sem token de API (3h)
- [x] **[TASK-004]** Executar validação final completa (`core.test_inicio_rpc`, `npm run build`, `npm run test:unit`, `npm run test:e2e` e `make test-e2e-live`) (1h)

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Todas as suites passando (`core.test_inicio_rpc`, `npm run build`, `npm run test:unit`, `npm run test:e2e` e `make test-e2e-live`)
- [x] `Behavior change` documentado no PR
