# Discovery — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API

**Status:** PROBLEM_READY  
**Classificacao de Processo:** NORMAL PROCESS  
**Origem:** hibrido (usuario + codigo + referencia `ifesserra-lab.github.io` / `src` e `horizon`)  
**Branch:** `feat/integrar-ifes-serra-lab` (base `development` `ca2d5e8`)  
**Data:** 2026-12-07

## Intent
Tornar as principais informações institucionais de **Pesquisa (Horizon)** e **Extensão (SRC)** do IFES Campus Serra acessíveis diretamente no **Adito** logo ao abrir o aplicativo — de forma **100% nativa, local e offline sobre o `dados.db`**, **sem exigir chave de API de IA** —, reservando o **Chat** como camada complementar opcional para perguntas específicas e análises exploratórias livres.

## Problem
Hoje o Adito abre diretamente na tela `/chat`, cuja utilidade depende de um provedor/token de IA configurado (`llm_configured = true`). Como resultado:
- Usuários sem chave de API (ou que ainda não configuraram um provedor BYOK/Ollama) encontram o chat desativado e não têm uma visão executiva amigável da produção de pesquisa e extensão do campus.
- A aba `Explorar dados` funciona sem IA, mas é voltada a consultas tabulares/SQL técnicas sobre views individuais (`vfact_*_resolved`), não substituindo os painéis gerenciais que hoje ficam dispersos nos portais externos do IFES Serra Lab (`ifesserra-lab.github.io/horizon` e `ifesserra-lab.github.io/src`).
- A rota legada `/dashboard` (`DashboardView.vue`) está oculta na sidebar e exibe apenas 4 KPIs e 2 gráficos restritos a bolsas (`vfact_orientacao_bolsa_resolved`), sem cobrir Extensão, Projetos de Pesquisa completos, Produção Científica (Lattes) nem Grupos de Pesquisa (CNPq).

## Users / Stakeholders relevantes
- **Gestores acadêmicos, coordenadores e diretoria do IFES Campus Serra:** precisam consultar rapidamente indicadores consolidados de pesquisa, extensão, fomento, produção científica, grupos e pendências de relatório sem precisar configurar chave de API.
- **Docentes, pesquisadores, extensionistas e estudantes:** desejam buscar ações, projetos, grupos e pesquisadores/currículos Lattes com filtros simples e exportar listas em CSV/Excel.
- **Usuários com chave de API configurada:** continuam usando o Chat para perguntas ad-hoc complexas, agora podendo partir direto de indicadores/sugestões da aba `Início`.
- **Equipe técnica do Adito:** precisa manter a arquitetura 100% local (SQLite + RPC STDIO), sem quebrar a segurança (`ReadPolicy`, exclusão de projetos sigilosos, anti-PII) nem a compatibilidade com `Meu painel` e `Explorar dados`.

## Current Situation
- Rota padrão atual: `/` → `/chat` (`Adito/app/frontend-vue/src/common/router/index.ts`).
- Menu lateral (`SidebarNav.vue`): `Chat`, `Meu painel`, `Explorar dados`, `Configurações`.
- `DashboardView.vue` (`/dashboard`) existe mas não aparece no menu; consome `dashboard.kpis`, `dashboard.top_projects` e `dashboard.charts` em `rpc/dashboard.py` (restritos a `vfact_orientacao_bolsa_resolved`).
- O `dados.db` local já consolida as **8 views fato** (`vfact_extensao_acao_resolved`, `vfact_extensao_participacao_resolved`, `vfact_extensao_equipe_execucao_resolved`, `vfact_projeto_pesquisa_resolved`, `vfact_orientacao_bolsa_resolved`, `vfact_producao_cientifica_resolved`, `vfact_pesquisador_curriculo_resolved`, `vfact_grupo_pesquisa_membro_resolved`), com projetos sigilosos excluídos na própria view (`WHERE COALESCE(pp.sigilo, 0) = 0`) e `flag_sigilo` oculta em `views.json`.
- O frontend já possui utilitário pronto de exportação CSV (UTF-8 BOM, `;`, anti-formula injection) e Excel `.xlsx` nativo em `src/common/utils/exportData.ts` + `src/common/api/export.ts` (sem novas dependências) e mecanismo de recarga reativa da base (`dadosReloadSeq` em `useAtualizacoes`).

## Desired Outcome
Ao abrir o Adito (após a carga inicial do `dados.db`), qualquer pessoa — com ou sem chave de API configurada — aterrissa na nova aba **`Início`** (`/inicio`), podendo:
1. Visualizar imediatamente o panorama consolidado de Pesquisa e Extensão em **3 sub-abas**: **Visão Geral**, **Pesquisa** *(Horizon)* e **Extensão** *(SRC)*.
2. Filtrar por **Campus** (iniciando em **Campus Serra**, com opção para **Todos os campi** ou outro campus específico), **Ano/Período** e filtros próprios de cada domínio.
3. Buscar registros localmente nas principais listas/rankings (projetos, bolsas, produções, pesquisadores/Lattes, grupos CNPq, ações de extensão, fomento, pendências de relatório e ações sem participação) e **exportar as tabelas em CSV ou Excel (`.xlsx`)**.
4. Acionar atalhos contextuais (*"Aprofundar no Chat"* / perguntas sugeridas) quando quiser explorar algo mais específico via IA — sem nenhum bloqueio ou banner intrusivo na aba `Início` caso ainda não tenha chave de API.

## Success Criteria
- **SC01 (Valor sem token de IA):** Um usuário com `llm_configured = false` consegue abrir o app diretamente em `/inicio`, navegar pelas 3 sub-abas (*Visão Geral*, *Pesquisa*, *Extensão*), aplicar filtros, pesquisar nas listas e exportar CSV/Excel sem ver bloqueios nem depender de internet/API externa.
- **SC02 (Cobertura Horizon + SRC sobre as 8 views):** Os KPIs, gráficos e tabelas refletem corretamente as 8 views do `dados.db`, preservando regras de domínio (sigilo excluído, obras únicas via `COUNT(DISTINCT id_producao)`, `campus` multivalor em Extensão vs. valor único nas outras 6 views, e transparência de estimativa financeira em bolsas).
- **SC03 (Ponte fluida com o Chat):** Clicar em qualquer atalho/pergunta sugerida abre `/chat` com a pergunta pré-preenchida; se `llm_configured = false`, o usuário recebe orientação clara com link para `Configurações → Provedor de IA`.
- **SC04 (Reatividade e integridade):** A aba `Início` recarrega automaticamente quando `dadosReloadSeq` incrementa (auto-update da base), `Meu painel` (`/meu-dashboard`) continua 100% intacto e `/dashboard` redireciona para `/inicio`.
- **SC05 (Qualidade verificável):** Build (`vue-tsc -b && vite build`), testes do núcleo Python (`make test-core`), testes unitários Vue (`npm run test:unit`) e testes E2E Playwright (`npm run test:e2e`) passam 100% verdes.

## Scope

### IN
- Nova aba **`Início`** (`/inicio`) no topo da sidebar (`SidebarNav.vue`) e nova rota padrão `/` → `/inicio`.
- Substituição da tela legada `DashboardView.vue` (com redirect `/dashboard` → `/inicio` e limpeza de código/endpoints antigos sem uso), preservando integralmente **`Meu painel`** (`/meu-dashboard`).
- 3 sub-abas internas em `Início`:
  - **Visão Geral:** KPIs consolidados das 4 bases (Pesquisa, Extensão, Produção Científica Lattes e Grupos CNPq), gráfico de evolução anual comparada e atalhos para o Chat.
  - **Pesquisa (Horizon):** KPIs + gráficos (ApexCharts, temas claro/escuro, tooltips limpos e acessibilidade `role="img"`/`aria-label`) + listas/rankings com busca textual local e exportação CSV/Excel cobrindo Projetos de Pesquisa, Orientações e Bolsas (com aviso de estimativa R$), Produção Científica (obras únicas), Pesquisadores/Currículos Lattes (incluindo link `http://lattes.cnpq.br/<id_lattes>`) e Grupos de Pesquisa CNPq.
  - **Extensão (SRC):** KPIs + gráficos + listas/rankings com busca textual local e exportação CSV/Excel cobrindo Ações de Extensão (tipo/natureza/temas), Público atendido/certificados/carga horária, Equipe de execução/extensionistas, Fomento externo (`orgao_fomento`), Pendências de relatório (`flag_relatorio_aprovado = 0`) e Ações sem participação registrada.
- Filtros interativos: **Campus** (padrão `Campus Serra`, com opção `Todos os campi` e campi específicos), **Período/Ano** e filtros específicos por sub-aba.
- Novos métodos RPC somente-leitura no backend Python (`Adito/app/backend/nucleo/rpc/`) lendo exclusivamente as 8 views fato do `dados.db`.
- Exportação CSV e Excel (`.xlsx`) nas tabelas/listas da aba `Início`, reutilizando `exportData.ts` / `api/export.ts`.
- Ponte contextual com o Chat (`router.push({ path: '/chat', state: { initialQuery } })`) respeitando `user.llm_configured`.
- Recarga automática via `dadosReloadSeq` (`useAtualizacoes`).
- Cobertura de testes unitários (Python + Vitest) e E2E (Playwright mock).

### OUT
- Módulo **Egressos** do Horizon (não existe nas 8 views atuais do `dados.db`).
- Embed/iframe ou requisições HTTP para páginas externas do GitHub Pages (`ifesserra-lab.github.io`).
- Qualquer uso de LLM/embeddings para renderizar a aba `Início`.
- Alteração no schema do `dados.db` ou nas 8 views SQLite (`04_fatos_views.sql`).
- Adição de novas dependências externas em npm, Python ou Rust.

### LATER
- Grafos interativos de rede/coautoria (`PeopleNetworkOverview`) e páginas/fichas individuais detalhadas por entidade (projeto, grupo, pesquisador, ação, atividade).
- Botão **"Fixar no Meu painel"** diretamente a partir dos gráficos da aba `Início`.
- Exportação em **PDF** do resumo executivo da aba `Início`.
- Evolução futura caso o módulo de **Egressos** venha a ser integrado ao ETL e ao `dados.db`.

## Constraints / Feasibility
- **100% offline e somente leitura:** todas as consultas usam `connect_dados()` sobre o `dados.db` local e apenas as 8 views `vfact_*_resolved` (sem tabelas base 3FN, sem `flag_sigilo`, sem CPF/e-mail/telefone).
- **Regra de campus no SQLite:** em `vfact_extensao_acao_resolved` e `vfact_extensao_equipe_execucao_resolved`, `campus` é multivalor (`; `) → usar `LIKE '%Serra%'`; nas outras 6 views, `campus` é valor único → usar `LIKE 'Serra'` (sem `%`, para não capturar `'Centro-Serrano'`). No modo `Todos os campi`, excluir externos no Lattes (`campus NOT LIKE 'Externo%'`) quando apropriado.
- **Métricas sem distorção:** obras únicas no Lattes via `COUNT(DISTINCT id_producao)` (nunca `SUM(flag_obra_unica)` com filtros); projetos inferidos (`flag_projeto_completo = 0`) entram no total geral mas ficam fora de recortes por vigência (avisar de forma discreta); valores R$ em bolsas sempre rotulados como *estimativa calculada*; Extensão não possui valores R$ nem `data_fim`.
- **Zero dependências novas (Regra 6):** reutilizar Vue 3, Tailwind CSS, `lucide-vue-next`, `vue3-apexcharts` e o módulo existente `exportData.ts` / `api/export.ts`.
- **Compatibilidade com testes existentes:** atualizar specs unitários e E2E que hoje assumem `/` redirecionando para `/chat` ou que testavam o antigo `DashboardView.vue`.

## Assumptions
- **[ASSUMPTION]** O contrato das 8 views fato do `dados.db` (pós-PR #156, com sigilo filtrado na view) permanece estável e suficiente para todos os indicadores da v1, sem precisar regenerar DDL.
- **[ASSUMPTION]** Quando o `dados.db` ainda não foi baixado no primeiro acesso, o fluxo existente `PrimeiroUsoDados` em `MainLayout.vue` continua interceptando antes de exibir o conteúdo de `Início`.
- **[ASSUMPTION]** Nas listas pesquisáveis da aba `Início`, a busca/paginação ocorrerá via RPC no backend (SQLite parametrizado com `LIMIT`/`OFFSET` e busca case/acento-insensível via `LIKE` do Adito) para manter a UI rápida mesmo com milhares de registros (ex.: produções científicas e participações), e a exportação CSV/Excel poderá exportar o recorte filtrado completo (com teto seguro documentado).
- **[ASSUMPTION]** Os endpoints antigos `dashboard.kpis`, `dashboard.top_projects` e `dashboard.charts` em `rpc/dashboard.py` só eram usados pelo `DashboardView.vue` legado (verificar em Requirements antes de remover para garantir que nenhum teste de contrato ou widget dependa deles).

## Risks
- **Risco 1 (Quebra de testes E2E/unitários pela mudança de rota padrão `/` → `/inicio`):** testes existentes que abrem `/` esperando cair direto no `/chat` podem precisar ser ajustados para navegar explicitamente para `/chat` ou validar `/inicio`. *Mitigação:* auditar todos os specs em `tests/unit/` e `tests/e2e/` no início da implementação.
- **Risco 2 (Divergência de números entre aba `Início` e respostas do `Chat`):** se os SQLs dos endpoints RPC de `Início` usarem filtros diferentes das regras de `rules.md` (ex.: `tipo_acao = 'Projeto'` indevido ou `campus LIKE '%Serra%'` capturando `Centro-Serrano`), o usuário verá números diferentes entre `Início` e `Chat`. *Mitigação:* alinhar todas as queries RPC estritamente ao `rules.md` e validar com testes unitários sobre `dados.db`.
- **Risco 3 (Sobrecarga visual / excesso de cards por sub-aba):** tentar replicar todos os gráficos de Horizon e SRC de uma vez pode deixar a interface densa ou lenta. *Mitigação:* fatiar as 3 sub-abas com hierarquia clara (faixa de KPIs → 2–3 gráficos principais → tabela pesquisável com abas/seletor de entidade e botão Exportar).
- **Risco 4 (Performance em tabelas grandes na busca e exportação):** `vfact_extensao_participacao_resolved` (~6,7k linhas) e `vfact_producao_cientifica_resolved` (~6,4k linhas) exigem paginação e queries agregadas eficientes em SQLite. *Mitigação:* consultas parametrizadas com agregação em SQLite, paginação nas listas e `debounce` na caixa de busca.

## Open Questions
- Nenhuma pergunta bloqueante aberta (decisões principais de navegação, escopo, ponte com o Chat, filtro padrão de campus, legado `/dashboard` e exportação CSV/Excel já alinhadas na etapa de `/grill-me`).

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado sem alterações no Checkpoint D1 (2026-12-07).

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
