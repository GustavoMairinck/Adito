# User Story: [US-INICIO-02] Nova aba `Início` como tela padrão (`/ → /inicio`), `Visão Geral`, filtros globais e ponte com o Chat

**Epic:** EPIC-22 — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta (Vertical Slice 1)  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Review  
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito sem chave de API de IA configurada  
**Eu quero** que o aplicativo abra diretamente na nova aba **`Início`** (`/inicio`) exibindo a **Visão Geral** de Pesquisa e Extensão (padrão `Campus Serra`), filtros de campus/período e atalhos contextuais para o Chat  
**Para que** eu obtenha valor imediato ao abrir o Adito sem depender de token de API, mantendo o Chat a um clique quando precisar aprofundar alguma pergunta.

### Contexto Adicional

Origem: [inicio-pesquisa-extensao.md](../discovery/inicio-pesquisa-extensao.md) e [inicio-pesquisa-extensao.md](../requirements/inicio-pesquisa-extensao.md) (`FR01`–`FR06`, `FR10`, `NFR02`, `NFR03`, `NFR05`, `NFR06`). Fecha o **Vertical Slice 1** junto com `US-INICIO-01`, redirecionando `/dashboard` → `/inicio` enquanto mantém `Meu painel` (`/meu-dashboard`) intacto. **Refinamentos aprovados em revisão:** sub-abas nomeadas como `Visão Geral`, `Pesquisa e Produção` e `Extensão e Comunidade` (sem `Horizon`/`SRC`), escopo fixo `Campus Serra` (badge sem seletor de campus), paleta 100% nos tokens do Adito, gráficos no padrão `ChatResultChart` com seletor de 5 formatos e envio automático das perguntas sugeridas em nova conversa no Chat quando há IA configurada.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Critério 1 (Navegação e rota padrão — FR01, FR02):** Adicionar **`Início`** (`/inicio`) no topo de `SidebarNav.vue`; redirecionar `/` e `/:pathMatch(.*)*` para `/inicio`; redirecionar `/dashboard` → `/inicio` removendo o uso legado de `DashboardView.vue` (e componentes exclusivos órfãos), mantendo **`Meu painel`** (`/meu-dashboard`) 100% intacto.
- [ ] **Critério 2 (Shell de 3 sub-abas acessíveis — FR03, NFR03):** `InicioView.vue` (`src/modules/inicio/`) apresenta 3 sub-abas com `role="tablist"` / `role="tab"` / `aria-selected`: **`Visão Geral`**, **`Pesquisa`** e **`Extensão`**, preservando filtros globais (Campus e Ano) ao alternar entre elas.
- [ ] **Critério 3 (Filtros globais e reatividade — FR04, FR05):** Barra de filtros com `Campus` iniciando em **`Campus Serra`** (mais `Todos os campi` e campi retornados por `inicio.filtros`) e `Ano` (padrão `Todos os anos`) + botão *"Limpar filtros"*; cancelamento de requisições concorrentes via `AbortController`; recarga automática quando `dadosReloadSeq` (`useAtualizacoes`) incrementa.
- [ ] **Critério 4 (Sub-aba `Visão Geral` completa — FR06, NFR02):** Exibe KPIs consolidados das 4 bases (Projetos de Pesquisa, Ações de Extensão/Ensino, Orientações/Bolsas com rótulo de estimativa R$, Obras Únicas Lattes, Pesquisadores Lattes, Grupos Certificados CNPq), gráfico ApexCharts de evolução anual comparada e distribuição por grande área — compatíveis com temas claro/escuro, `accessibility: { enabled: false }`, `role="img"` + `aria-label`, `overflow-visible`, `followCursor: true` e tooltips limpos.
- [ ] **Critério 5 (Experiência sem token de API e ponte com o Chat — FR10):** Com `user.llm_configured = false`, a aba `Início` opera 100% livre sem banners intrusivos nem bloqueios. Atalhos contextuais (*"Aprofundar no Chat"* e perguntas sugeridas) navegam para `/chat` com `state.initialQuery` preenchida; quando não houver IA configurada, exibem indicação clara com link para `Configurações → Provedor de IA`.
- [ ] **Critério 6 (Estados de UI e build limpo — NFR03, NFR05):** Estados explícitos de `loading` (skeleton/indicador), `empty` (com botão *"Limpar filtros"*) e `error` (com botão *"Tentar novamente"*); zero novas dependências; `npm run build` (`vue-tsc -b && vite build`) passa sem erros.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Mudança de interface e navegação interna sobre RPCs locais já definidos na `US-INICIO-01`, sem novo boundary externo.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US não exige Spec governada; o comportamento observável está especificado nos Requirements aprovados (`FR01`–`FR06`, `FR10`, `NFR02`, `NFR03`).
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US não exige Contract governado; consome os endpoints internos `inicio.filtros` e `inicio.visao_geral`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/frontend-vue/src/common/router/index.ts`, `Adito/app/frontend-vue/src/common/components/navigation/SidebarNav.vue`, `Adito/app/frontend-vue/src/modules/dashboard/router/index.ts`, `Adito/app/frontend-vue/src/modules/inicio/**`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `src/common/router/index.ts`, `SidebarNav.vue`, `src/modules/dashboard/router/index.ts`, novo módulo `src/modules/inicio/` (`views/InicioView.vue`, `composables/useInicioData.ts`, `components/InicioFiltersBar.vue`, `components/InicioKpiGrid.vue`, `components/InicioVisaoGeralTab.vue`, `components/InicioChatBridge.vue`, `router/index.ts`, `types.ts`).
- **APIs necessarias:** `inicio.filtros`, `inicio.visao_geral` (da `US-INICIO-01`).
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** N/A.
- **Erros observaveis esperados:** falha RPC exibe alerta com botão "Tentar novamente".

### Dependencias

- [ ] `US-INICIO-01` concluída.

### Consideracoes de Performance

- Usar `AbortController` no composable `useInicioData.ts` e carregar sob demanda os dados da sub-aba ativa (lazy por sub-aba com cache leve por chave de filtro).

---

## Plano de Testes

### Testes Unitarios

- [ ] `useInicioData.spec.ts`: padrão `Campus Serra`, troca de filtros, cancelamento via `AbortController`, recarga via `dadosReloadSeq`.
- [ ] `InicioView.spec.ts`: renderização sem token (`llm_configured = false`), troca de sub-abas (`tablist`), navegação contextual para `/chat` com `initialQuery`.

### Testes de Integracao

- [ ] Redirecionamento `/` → `/inicio` e `/dashboard` → `/inicio` sem quebrar `/meu-dashboard`.

### Testes Manuais

- [ ] Validar temas claro e escuro, responsividade (`max-w-6xl`) e hover dos gráficos sem recorte de tooltip.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Criar módulo `src/modules/inicio/` (`types.ts`, `router/index.ts`, `composables/useInicioData.ts`) e configurar rotas (`/` e `/dashboard` → `/inicio`) + `SidebarNav.vue` (3h)
- [ ] **[TASK-002]** Implementar `InicioView.vue`, `InicioFiltersBar.vue`, `InicioKpiGrid.vue` e `InicioChatBridge.vue` (3h)
- [ ] **[TASK-003]** Implementar `InicioVisaoGeralTab.vue` (KPIs das 4 bases, gráfico de evolução anual comparada e grandes áreas) + limpeza de referências legadas de `DashboardView.vue` (3h)
- [ ] **[TASK-004]** Criar testes unitários Vitest para `useInicioData` e `InicioView` e validar `npm run build` (2h)

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios e build passando (`npm run build`, `npm run test:unit`)
- [ ] `Behavior change` documentado no PR
