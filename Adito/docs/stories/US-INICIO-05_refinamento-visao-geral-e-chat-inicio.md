# User Story: US-INICIO-05 Refinar Visão Geral (4 KPIs, 2 gráficos alinhados, layout clean) e chamada do Chat nas 3 sub-abas do Início

**Epic:** EPIC-24 — Refinamento Visual e de Conteúdo da Aba Início
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta
**Story Points:** 5
**Sprint:** Refinamento pós-EPIC-22
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou visitante do IFES Campus Serra)
**Eu quero** abrir o aplicativo em uma **Visão Geral** mais limpa — com 4 indicadores centrais, 2 gráficos coerentes com esses temas, sem botões redundantes — e com uma chamada mais clara para o **Chat com IA**
**Para que** eu consiga ler os principais resultados do campus imediatamente e entender de forma óbvia que posso fazer perguntas específicas em linguagem natural ao Adito.

### Contexto Adicional

A entrega da `EPIC-22` (PR #159) inaugurou a aba `Início` como tela padrão sem necessidade de token de API. No uso prático, identificou-se que a sub-aba **Visão Geral** concentra excesso de cards (8 KPIs), dois botões grandes redundantes com as sub-abas do topo, textos técnicos no cabeçalho/cards e dois gráficos que não acompanham os 4 temas prioritários (*Projetos de pesquisa*, *Ações de extensão e ensino*, *Orientações e bolsas* e *Público atendido*). Além disso, o bloco *"Aprofundar no Chat"* nas 3 sub-abas precisava comunicar de forma mais direta que o usuário pode fazer perguntas abertas ao Chat com IA do Adito.

- **Discovery de origem:** `Adito/docs/discovery/refinar-aba-inicio.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/refinar-aba-inicio.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR01`–`FR12`, `BR01`–`BR04`, `NFR01`–`NFR04`, `A01`–`A03`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Cabeçalho clean e destaque das sub-abas — FR01):** o texto abaixo do título **Início** em `InicioView.vue` é exibido em 1 frase curta e direta; as sub-abas destacam a aba ativa em verde institucional sólido (`bg-accent` com texto branco), mantendo barra de filtros e botão `Atualizar` limpos no padrão do Adito.
- [x] **Criterio 2 (4 KPI cards limpos na Visão Geral — FR02, FR03, BR01, BR02, BR04):** `InicioVisaoGeralTab.vue` exibe exatamente 4 cards em 1 linha (`Projetos de pesquisa`, `Ações de extensão e ensino`, `Orientações e bolsas`, `Público atendido`), removendo os outros 4 cards, sem jargões técnicos (*"SigPesq (sigilosos excluídos)"*, *"Registros consolidados de extensão"*) e sem badge repetido *"Estimativa"* (mantendo transparência *"Fomento estimado: R$ ..."* no subtítulo de *Orientações e bolsas*).
- [x] **Criterio 3 (Remoção dos 2 botões grandes de atalho — FR04):** os cards-botão *"Explorar projetos..."* e *"Explorar ações..."* foram removidos da Visão Geral.
- [x] **Criterio 4 (Gráfico 1 — Evolução anual comparada — FR05, BR03):** exibe 3 séries (*Projetos de pesquisa*, *Ações de extensão e ensino*, *Orientações e bolsas*) em linha por padrão, com seletor de formato do `InicioChartCard`, sem *Obras científicas*.
- [x] **Criterio 5 (Gráfico 2 — Público atendido por ano — FR06, BR02, BR03):** substitui *Principais grandes áreas* por 1 série limpa de *Público atendido (pessoas distintas)* por ano (`ano_participacao`), em barras verticais por padrão com seletor de formato, respeitando `>= 2015` em *"Todos os anos"*, ano exato quando `< 2015` e teto `<= 2026`.
- [x] **Criterio 6 (Backend `inicio.*` enxuto e remoção de `inicio.lista` — FR07, NFR01):** `inicio.visao_geral` retorna `publico_atendido` na `evolucao_anual` e remove queries de itens retirados (`obras_unicas`, `pesquisadores_lattes`, `grupos_certificados`, `grandes_areas`); `inicio.pesquisa` e `inicio.extensao` removem KPIs/consultas não exibidos (`pesquisadores_lattes`, `bolsistas_produtividade`, `projetos_completos`, `projetos_inferidos`, `autores_distintos`, `projetos_por_natureza`, `acoes_fomento_externo`, `pendencias_relatorio`, `acoes_sem_participacao`); o RPC obsoleto `inicio.lista` é removido do núcleo e coberto por teste garantindo sua ausência no registry.
- [x] **Criterio 7 (Bloco do Chat claro e direto nas 3 sub-abas — FR08):** `InicioChatBridge.vue` mantém o card discreto, troca o botão para **"Perguntar no Chat"** (iniciando uma nova conversa no `/chat` sem sobrescrever conversas anteriores) e exibe chamadas diretas nas 3 sub-abas (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`), preservando sugestões clicáveis com auto-envio e o aviso quando sem IA configurada.
- [x] **Criterio 8 (Pesquisa e Extensão com 4 KPIs, gráficos sem mistura de escalas e sem tabelas — FR09, FR10):** `InicioPesquisaTab.vue` exibe 4 cards (*Projetos de pesquisa*, *Orientações e bolsas*, *Produção científica*, *Grupos certificados*) + 4 gráficos limpos (*Projetos e orientações por ano*, *Produção científica por ano*, *Orientações por programa*, *Produção por tipo*); `InicioExtensaoTab.vue` exibe 4 cards (*Ações cadastradas*, *Público atendido*, *Certificados emitidos*, *Extensionistas distintos*) + 4 gráficos limpos (*Ações cadastradas por ano*, *Ações por tipo*, *Temas e grandes áreas*, *Equipe por vínculo — pessoas distintas*); `InicioEntityTable.vue` removido em favor de link discreto para `/explorar`.
- [x] **Criterio 9 (Anos sem registro temporal por base — FR11):** `inicio.visao_geral`, `inicio.pesquisa` e `inicio.extensao` retornam `anos_minimos` por base (em 1 query consolidada); nos gráficos multi-série, anos anteriores ao `anos_minimos` de cada série são emitidos como `null` (sem linha/barra zerada falsa, com **`Sem registro`** no tooltip e nota dinâmica no subtítulo); nos KPIs das 3 sub-abas, anos filtrados anteriores a `anos_minimos` exibem **`—`** com subtítulo **`Sem registro por ano antes de <ano>`**; `canUsePie` rejeita séries contendo `null`.
- [x] **Criterio 10 (Tags de maturidade Beta/Alpha nos provedores de IA — FR12):** o campo `maturity` (`"beta"` para `gemini` e `mistral`; `"alpha"` para os demais provedores) é exposto de forma consistente no backend Python (`agents/providers.py`), na casca Rust (`src-tauri/src/lib.rs`) e no frontend (`llmKey.ts` / `ProviderSelect.vue` / `ConfiguracoesView.vue`), listando provedores `Beta` no topo do seletor, exibindo badges discretos `Beta`/`Alpha` e apresentando aviso informativo dinâmico quando um provedor `Alpha` estiver selecionado.
- [x] **Criterio 11 (Validação completa — NFR03, NFR04):** `core.tests`, `core.test_inicio_rpc`, `scripts/teste_contrato.py`, `npm run build`, `npm run test:unit` e `npm run test:e2e` passam sem novas dependências.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Comportamento observável de UI e ajuste interno em RPC consumido exclusivamente pela própria tela (`inicio.visao_geral`), sem boundary externo compartilhado.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec — requisitos consolidados em `Adito/docs/requirements/refinar-aba-inicio.md` e validados diretamente por testes unitários e E2E.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract — `inicio.visao_geral` é RPC interno desktop consumido apenas por `useInicioData.ts` / `InicioVisaoGeralTab.vue`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/agents/providers.py`
  - `Adito/app/backend/nucleo/rpc/inicio.py`
  - `Adito/app/backend/nucleo/core/test_inicio_rpc.py`
  - `Adito/app/backend/nucleo/core/tests.py`
  - `Adito/app/scripts/contrato/referencia.json`
  - `Adito/app/src-tauri/src/lib.rs`
  - `Adito/app/frontend-vue/src/common/api/llmKey.ts`
  - `Adito/app/frontend-vue/src/modules/chat/types.ts`
  - `Adito/app/frontend-vue/src/modules/chat/utils/chartType.ts`
  - `Adito/app/frontend-vue/src/modules/chat/composables/useChatHistory.ts`
  - `Adito/app/frontend-vue/src/modules/chat/components/ChatResultChart.vue`
  - `Adito/app/frontend-vue/src/modules/chat/views/ChatEstrategicoView.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/types.ts`
  - `Adito/app/frontend-vue/src/modules/inicio/utils/chartOptions.ts`
  - `Adito/app/frontend-vue/src/modules/inicio/views/InicioView.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/components/InicioVisaoGeralTab.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/components/InicioChatBridge.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/components/InicioPesquisaTab.vue`
  - `Adito/app/frontend-vue/src/modules/inicio/components/InicioExtensaoTab.vue`
  - `Adito/app/frontend-vue/src/modules/settings/components/ProviderSelect.vue`
  - `Adito/app/frontend-vue/src/modules/settings/views/ConfiguracoesView.vue`
  - `Adito/app/frontend-vue/tests/unit/InicioView.spec.ts`
  - `Adito/app/frontend-vue/tests/unit/ConfiguracoesView.spec.ts`
  - `Adito/app/frontend-vue/tests/unit/useChatHistory.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/inicio.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/live-core.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/navigation.spec.ts`
  - `Adito/app/frontend-vue/tests/e2e/helpers/tauriMock.ts`
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `InicioView.vue`, `InicioVisaoGeralTab.vue`, `InicioChatBridge.vue`, `InicioPesquisaTab.vue`, `InicioExtensaoTab.vue`, `types.ts`, `rpc/inicio.py`.
- **APIs necessarias:** RPC local `inicio.visao_geral` (atualização do payload de `kpis`, `evolucao_anual` e `avisos`).
- **Database changes:** Nenhuma (somente leitura nas views `vfact_*_resolved` existentes).
- **Referencias do modelo de dados:** `vfact_projeto_pesquisa_resolved`, `vfact_extensao_acao_resolved`, `vfact_orientacao_bolsa_resolved`, `vfact_extensao_participacao_resolved`.
- **Erros observaveis esperados:** Estados vazios amigáveis nos gráficos quando o filtro não retornar linhas; erro de carregamento já tratado por `errorTab` em `InicioView.vue`.

### Dependencias

- [x] `EPIC-22` (aba `Início` mergeada na `development` via PR #159).

### Consideracoes de Performance

- Remoção das queries de `obras_unicas`, `pesquisadores_lattes`, `grupos_certificados` e `grandes_areas` em `inicio.visao_geral`, somada à consolidação de `anos_minimos` em 1 query SQL, reduz a carga inicial de **12 para 9 queries** SQL locais no SQLite.

---

## Plano de Testes

### Testes Unitarios

- [x] `core.test_inicio_rpc`: validar `kpis` enxutos, série `publico_atendido` na `evolucao_anual` (em todos os anos e em ano `< 2015`) e `avisos` sem menções a Lattes/CNPq.
- [x] `tests/unit/InicioView.spec.ts`: validar 4 KPI cards, ausência dos 2 botões de atalho, 2 gráficos alinhados e botão **"Perguntar no Chat"**.

### Testes de Integracao / E2E

- [x] `tests/e2e/inicio.spec.ts` + `tauriMock.ts`: validar fluxo completo da aba `Início` (4 KPIs, troca de formato dos gráficos, filtros, envio automático ao Chat com botão **"Perguntar no Chat"**, e abas *Pesquisa* e *Extensão* intactas).

### Testes de Contract

- [x] N/A (RPC interno exclusivo da aba `Início`).

### Testes Manuais

- [x] `npm run build` sem erros de TypeScript ou Vite.

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Atualizar `inicio.visao_geral` em `rpc/inicio.py` e `core/test_inicio_rpc.py`
- [x] **[TASK-002]** Refinar `types.ts`, `InicioView.vue`, `InicioVisaoGeralTab.vue`, `InicioChatBridge.vue`, `InicioPesquisaTab.vue` e `InicioExtensaoTab.vue`
- [x] **[TASK-003]** Atualizar `InicioView.spec.ts`, `inicio.spec.ts`, `tauriMock.ts` e rodar suíte completa de testes e build

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Testes unitarios com cobertura adequada
- [x] Testes E2E e build passando
- [x] Documentacao atualizada (`US-INICIO-05`, `product_backlog.md`)
- [x] `Behavior change` documentado no PR
