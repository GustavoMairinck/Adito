# User Story: [US-INICIO-03] Sub-aba `Pesquisa` (Horizon): KPIs, gráficos, busca local e exportação CSV/Excel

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

**Como** gestor, docente ou pesquisador do IFES  
**Eu quero** explorar projetos de pesquisa, orientações/bolsas (com estimativa de fomento), produção científica, pesquisadores (com link do Lattes) e grupos CNPq na sub-aba **`Pesquisa`** com filtros, busca textual local e exportação CSV/Excel  
**Para que** eu tenha a visão consolidada do Horizon direto no Adito sem precisar de chave de API nem sair do aplicativo.

### Contexto Adicional

Origem: [inicio-pesquisa-extensao.md](../discovery/inicio-pesquisa-extensao.md) e [inicio-pesquisa-extensao.md](../requirements/inicio-pesquisa-extensao.md) (`FR04`, `FR07`, `FR09`, `FR10`, `BR01`–`BR04`, `BR06`–`BR08`, `NFR02`, `NFR03`, `NFR05`). Também entrega o componente reutilizável `InicioEntityTable.vue` (busca debounced, paginação e exportação CSV/Excel via `exportarTabela`) que será aproveitado pela sub-aba *Extensão e Comunidade* (`US-INICIO-04`). **Refinamentos aprovados em revisão:** rótulo da UI atualizado para *Pesquisa e Produção* (sem menção a `Horizon`), gráficos via `InicioChartCard` (`ChatResultChart` + seletor de 5 formatos) e paleta 100% alinhada ao Adito.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Critério 1 (KPIs e transparência de Pesquisa — FR07, BR03, BR04):** Exibe KPIs de Projetos de Pesquisa (indicando completos vs. inferidos + nota discreta quando filtrado por ano), Orientações/Bolsas + Investimento Total Estimado (explicitamente rotulado como *estimativa calculada*), Obras Científicas Únicas (`COUNT(DISTINCT id_producao)`), Pesquisadores com CV Lattes (e bolsistas PQ) e Grupos de Pesquisa Certificados (CNPq).
- [ ] **Critério 2 (Filtros próprios e gráficos ApexCharts — FR04, FR07, NFR02):** Oferece filtros específicos do domínio (grande área, natureza do projeto, programa de fomento) integrados ao Campus/Ano globais, além de gráficos ApexCharts (tema claro/escuro, tooltips limpos, `accessibility.enabled = false`, `role="img"` + `aria-label`, `overflow-visible`, `followCursor: true`): (1) evolução anual de projetos, bolsas e obras únicas; (2) bolsas e investimento estimado por programa/modalidade; (3) obras únicas por tipo e projetos por natureza/parecer.
- [ ] **Critério 3 (Componente reutilizável `InicioEntityTable.vue` — FR07, A03):** Implementa diretório pesquisável/paginado (busca debounced ~300 ms, paginação 10/20 itens, estados loading/empty/error) alternando entre **Projetos de Pesquisa**, **Orientações e Bolsas**, **Produção Científica**, **Pesquisadores (Lattes)** e **Grupos de Pesquisa (CNPq)**.
- [ ] **Critério 4 (Link público do Lattes — BR08, A05):** Na lista de Pesquisadores (Lattes), exibe link clicável `http://lattes.cnpq.br/<id_lattes>` com `target="_blank" rel="noopener noreferrer"` apenas quando `id_lattes` estiver preenchido (16 dígitos).
- [ ] **Critério 5 (Exportação CSV e Excel `.xlsx` — FR09, A02, NFR05):** Botão **"Exportar"** (CSV / Excel `.xlsx`) no cabeçalho da tabela consulta `inicio.lista` em modo exportação (até 5.000 linhas) e reutiliza integralmente `exportarTabela` (`src/common/api/export.ts` + `src/common/utils/exportData.ts`), exibindo toast de confirmação (ou aviso caso truncado no teto de 5.000 linhas) e desabilitando quando há 0 registros.
- [ ] **Critério 6 (Atalhos para o Chat — FR10):** Perguntas sugeridas contextuais de Pesquisa (ex.: parcerias, coautoria, bolsistas vigentes) integradas ao `InicioChatBridge.vue`.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Evolução de interface sobre endpoints internos `inicio.pesquisa` e `inicio.lista` + reutilização do utilitário de exportação já existente (`exportarTabela`).
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US não exige Spec governada; regras e métricas já definidas nos Requirements aprovados (`FR07`, `FR09`, `BR01`–`BR04`, `BR06`–`BR08`).
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US não exige Contract governado; usa os RPCs internos `inicio.pesquisa` e `inicio.lista`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/frontend-vue/src/modules/inicio/components/InicioPesquisaTab.vue`, `Adito/app/frontend-vue/src/modules/inicio/components/InicioEntityTable.vue`, `Adito/app/frontend-vue/src/modules/inicio/views/InicioView.vue`, `Adito/app/frontend-vue/tests/unit/InicioEntityTable.spec.ts`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `InicioPesquisaTab.vue`, `InicioEntityTable.vue`, `InicioView.vue`, `useInicioData.ts`.
- **APIs necessarias:** `inicio.pesquisa`, `inicio.lista`, `exportarTabela` (`src/common/api/export.ts`).
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** `vfact_projeto_pesquisa_resolved`, `vfact_orientacao_bolsa_resolved`, `vfact_producao_cientifica_resolved`, `vfact_pesquisador_curriculo_resolved`, `vfact_grupo_pesquisa_membro_resolved`.
- **Erros observaveis esperados:** toast de erro se exportação falhar ou alerta inline com retry se `inicio.pesquisa`/`inicio.lista` falhar.

### Dependencias

- [ ] `US-INICIO-01` concluída.
- [ ] `US-INICIO-02` concluída.

### Consideracoes de Performance

- Debounce de ~300 ms na busca textual e paginação server-side via `inicio.lista`; exportação busca o lote filtrado apenas quando o usuário aciona Exportar.

---

## Plano de Testes

### Testes Unitarios

- [ ] `InicioEntityTable.spec.ts`: troca de entidade, busca debounced, paginação, renderização de link Lattes (`rel="noopener noreferrer"`), exportação CSV/Excel via `exportarTabela` e aviso de truncamento.
- [ ] `InicioPesquisaTab.spec.ts`: KPIs com rótulo de estimativa R$, gráficos com `accessibility.enabled = false` e `role="img"`, filtros específicos.

### Testes Manuais

- [ ] Validar exportação CSV (Excel PT-BR `;` + BOM) e `.xlsx` de Projetos, Pesquisadores e Produções, além do tema escuro.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Criar `InicioEntityTable.vue` (busca debounced, paginação, slots de link Lattes e dropdown Exportar CSV/Excel com `exportarTabela`) (3h)
- [ ] **[TASK-002]** Criar `InicioPesquisaTab.vue` (filtros de Pesquisa, KPIs, 3 gráficos ApexCharts, integração com `InicioEntityTable` e atalhos para o Chat) (4h)
- [ ] **[TASK-003]** Conectar `InicioPesquisaTab.vue` em `InicioView.vue` e adicionar testes unitários Vitest (2h)

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios e build passando (`npm run build`, `npm run test:unit`)
- [ ] `Behavior change` documentado no PR
