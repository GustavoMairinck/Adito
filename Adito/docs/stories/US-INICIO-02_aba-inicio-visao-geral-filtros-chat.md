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

- [x] **Critério 1 (Navegação e rota padrão — FR01, FR02):** Adicionar **`Início`** (`/inicio`) no topo de `SidebarNav.vue`; redirecionar `/` e `/:pathMatch(.*)*` para `/inicio`; redirecionar `/dashboard` → `/inicio`, mantendo **`Meu painel`** (`/meu-dashboard`) 100% intacto (arquivos físicos legados de `DashboardView.vue` preservados para limpeza futura por causa de 3 testes legados).
- [x] **Critério 2 (Shell de 3 sub-abas acessíveis — FR03, NFR03):** `InicioView.vue` (`src/modules/inicio/`) apresenta 3 sub-abas com `role="tablist"` / `role="tab"` / `aria-selected`: **`Visão Geral`**, **`Pesquisa e Produção`** e **`Extensão e Comunidade`**, preservando o filtro de Ano ao alternar entre elas.
- [x] **Critério 3 (Escopo Campus Serra, filtros e reatividade — FR04, FR05):** Barra de filtros com badge fixo **`Campus Serra`** e seletor de **`Ano`** (padrão `Todos os anos`, teto `<= 2026`) + botão *"Limpar filtros"*; botão *"Atualizar"* recarregando filtros, KPIs/gráficos e tabela; cancelamento de requisições concorrentes via `AbortController`; recarga automática quando `dadosReloadSeq` (`useAtualizacoes`) incrementa.
- [x] **Critério 4 (Sub-aba `Visão Geral` completa — FR06, NFR02):** Exibe KPIs consolidados das 4 bases na paleta oficial do Adito (`style.css`), gráficos no padrão do Chat via `InicioChartCard.vue` (`ChatResultChart.vue` + seletor de 5 formatos: *Barras verticais, Barras horizontais, Linhas, Área e Pizza*) compatíveis com temas claro/escuro.
- [x] **Critério 5 (Experiência sem token de API e ponte com o Chat — FR10):** Com `user.llm_configured = false`, a aba `Início` opera 100% livre sem banners intrusivos nem bloqueios. Clicar em perguntas sugeridas com IA configurada abre `/chat` em nova conversa e **envia a pergunta automaticamente**; sem IA configurada, exibe indicação clara com link para `Configurações → Provedor de IA`.
- [x] **Critério 6 (Estados de UI e build limpo — NFR03, NFR05):** Estados explícitos de `loading`, `empty` e `error` (com botão *"Tentar novamente"*); zero novas dependências; `npm run build` (`vue-tsc -b && vite build`) passa sem erros.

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

- [x] `US-INICIO-01` concluída.

### Consideracoes de Performance

- Usar `AbortController` no composable `useInicioData.ts` e carregar sob demanda os dados da sub-aba ativa (lazy por sub-aba com cache leve por chave de filtro).

---

## Plano de Testes

### Testes Unitarios

- [x] `InicioView.spec.ts`: carregamento padrão `Campus Serra` sem token (`llm_configured = false`), troca de sub-abas (`tablist`), seletor de tipo de gráfico, botão *Atualizar* (filtros + aba + lista) e navegação contextual/auto-envio para `/chat`.

### Testes de Integracao

- [x] Redirecionamento `/` → `/inicio` e `/dashboard` → `/inicio` sem quebrar `/meu-dashboard` (`dashboard.spec.ts`, `navigation.spec.ts` e `live-core.spec.ts`).

### Testes Manuais

- [x] Validados temas claro e escuro, paleta oficial do Adito, responsividade (`max-w-6xl`) e tooltips de gráficos.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Criar módulo `src/modules/inicio/` (`types.ts`, `router/index.ts`, `composables/useInicioData.ts`) e configurar rotas (`/` e `/dashboard` → `/inicio`) + `SidebarNav.vue` (3h)
- [x] **[TASK-002]** Implementar `InicioView.vue`, `InicioFiltersBar.vue`, `InicioKpiGrid.vue`, `InicioChartCard.vue` e `InicioChatBridge.vue` (3h)
- [x] **[TASK-003]** Implementar `InicioVisaoGeralTab.vue` (KPIs das 4 bases, gráfico de evolução anual comparada e grandes áreas) + auto-envio em `ChatEstrategicoView.vue` (3h)
- [x] **[TASK-004]** Criar testes unitários Vitest (`InicioView.spec.ts`) e validar `npm run build` (2h)

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Testes unitarios e build passando (`npm run build`, `npm run test:unit`)
- [x] `Behavior change` documentado no PR
