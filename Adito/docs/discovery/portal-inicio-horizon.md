# Discovery — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)

**Status:** PROBLEM_READY
**Classificacao de Processo:** HEAVY PROCESS
**Origem:** hibrido (entrevista `/grill-me` + análise de `ifesserra-lab/horizon` + `dados.db` local + código atual da aba `Início`)

## Intent
Evoluir a aba **`Início`** do Adito (na branch `feat/melhorias-aba-inicio`) de um painel executivo exclusivamente de KPIs/gráficos para um **portal completo de descoberta acadêmica e institucional 100% offline** inspirado no **IFES Serra Lab / Horizon** (`https://github.com/ifesserra-lab/horizon`), integrando busca global unificada, 8 catálogos navegáveis/filtráveis, páginas de perfil/detalhe clicáveis e o Painel Analítico atual — tudo sobre as 8 views do `dados.db` local, sem exigir chave de API de IA nem alterar o ETL.

## Problem
- Hoje, após o refinamento da `EPIC-24`, a aba `Início` oferece um painel executivo limpo (4 KPIs + gráficos por sub-aba), mas **não permite pesquisar nem inspecionar entidades individuais** (um pesquisador, um estudante, um grupo de pesquisa, um projeto específico, uma bolsa, uma produção científica, uma área de conhecimento ou uma ação de extensão).
- Para qualquer consulta específica, o usuário precisa recorrer ao **Chat** (que exige chave de API configurada) ou ao **Explorar dados** (ferramenta técnica voltada a tabelas/SQL/construtor de gráficos, sem visão unificada de perfil).
- Quem já conhece o portal **IFES Serra Lab / Horizon** espera encontrar no Adito a mesma fluidez de descoberta: digitar um nome/tema numa busca central, navegar pelos catálogos e abrir a ficha completa de cada pessoa, grupo, projeto ou produção — agora com a vantagem de funcionar 100% offline e incluir também a frente de **Extensão e Comunidade**.

## Users / Stakeholders relevantes
- **Gestores do IFES Campus Serra (diretoria, coordenadorias de pesquisa e extensão):** precisam consultar rapidamente indicadores consolidados no Painel e inspecionar projetos, grupos, fomento e ações sem depender de token de IA ou de SQL.
- **Docentes, pesquisadores e estudantes:** desejam buscar colegas, grupos de pesquisa, linhas de pesquisa, orientações, bolsas e produções científicas, com links cruzados entre perfis e currículo Lattes.
- **Comunidade externa e parceiros demandantes:** buscam competências, áreas de conhecimento, grupos certificados e ações de extensão do Campus Serra.
- **Equipe de desenvolvimento e manutenção do Adito:** precisa de uma arquitetura modular, performática sobre SQLite local, sem novas dependências externas, com fatiamento incremental em vertical slices e cobertura de testes unitários, contrato e E2E.

## Current Situation
- **Aba `Início` atual (`/inicio`):** exibe 3 sub-abas (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`) com 4 KPI cards + gráficos (`InicioChartCard` / `ChatResultChart`), filtro por `Ano` (e filtros secundários por sub-aba), tratamento de `anos_minimos` (`—` / `Sem registro`), link discreto para `/explorar` e ponte `"Perguntar no Chat"` (`/chat?novo=1`).
- **Backend atual (`Adito/app/backend/nucleo/rpc/inicio.py`):** 4 RPCs somente-leitura (`inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao`), exclusivos do **Campus Serra** com teto `<= 2026`.
- **Volume real disponível no `dados.db` atual (Campus Serra, `<= 2026`, projetos sigilosos excluídos):**
  - **Pesquisadores (Lattes):** `62` currículos (além de pesquisadores/coordenadores/líderes cruzáveis por `id_pessoa`)
  - **Estudantes / Orientandos:** `438` estudantes distintos (`vfact_orientacao_bolsa_resolved`)
  - **Grupos de Pesquisa:** `16` grupos certificados (`vfact_grupo_pesquisa_membro_resolved`)
  - **Projetos de Pesquisa:** `202` projetos (`vfact_projeto_pesquisa_resolved`)
  - **Bolsas e Orientações:** `653` registros (`vfact_orientacao_bolsa_resolved`)
  - **Produção Científica:** `3.143` obras únicas (`COUNT(DISTINCT id_producao)` em `vfact_producao_cientifica_resolved`)
  - **Grandes Áreas de Conhecimento:** `9` grandes áreas transversais
  - **Ações de Extensão e Ensino:** `207` ações (`vfact_extensao_acao_resolved`)
- **Gap factual frente ao repositório `ifesserra-lab/horizon`:** o `dados.db` local cobre ~85–90% do Horizon; não possui métricas externas OpenAlex (citações, FWCI, h-index), painel de Egressos (`egressos_summary`), Prêmios (`awards`) nem relatórios de curadoria/proveniência.

## Desired Outcome
- Ao abrir o Adito (`/inicio`), o usuário encontra uma **Home estilo Horizon com identidade visual do Adito**:
  - **Busca Global Unificada** em destaque (sem acento/caixa, agrupando resultados por tipo e abrindo direto o detalhe de qualquer entidade);
  - **Grade de cards-atalho** com contadores reais para os **8 catálogos** (*Pesquisadores*, *Estudantes*, *Grupos de Pesquisa*, *Projetos*, *Bolsas e Orientações*, *Produção Científica*, *Áreas de Conhecimento* e *Extensão e Comunidade*);
  - **Acesso destacado ao Painel Analítico (`/inicio/painel`)**, preservando integralmente as 3 sub-abas atuais de KPIs e gráficos (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`);
  - **Bloco discreto "Perguntar no Chat"** (`/chat?novo=1`).
- Cada catálogo oferece busca local, filtros próprios, paginação/listagem limpa e navegação para **páginas de detalhe clicáveis** com cruzamento entre entidades (ex.: do Pesquisador para seus Projetos/Grupos/Produções/Ações; do Projeto para seu Coordenador e Bolsas; da Produção para seus Coautores).

## Success Criteria
1. `/inicio` abre 100% funcional sem token de IA e sem internet, exibindo a **Busca Global Unificada**, os **8 cards-atalho** com contadores reais do Campus Serra (`<= 2026`), acesso ao **Painel Analítico** (`/inicio/painel`) e o bloco **"Perguntar no Chat"**.
2. `/inicio/painel` preserva integralmente os 3 painéis executivos atuais (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`), filtros, gráficos trocáveis e tratamento `anos_minimos` sem nenhuma regressão.
3. Os **8 catálogos** (`/inicio/<catalogo>`) permitem pesquisar, filtrar e paginar dados reais do Campus Serra com latência ágil sobre SQLite local.
4. As **7 páginas de detalhe** (`/inicio/pesquisadores/:id`, `/inicio/estudantes/:id`, `/inicio/grupos/:id`, `/inicio/projetos/:id`, `/inicio/bolsas/:id`, `/inicio/producoes/:id`, `/inicio/extensao/:id`) + drill-down de **Áreas de Conhecimento** exibem fichas completas, links cruzados entre entidades, rankings de coautores/parceiros e link público Lattes (apenas 16 dígitos numéricos) / URL CNPq quando válidos.
5. Todas as regras de segurança e domínio são respeitadas: exclusivo **Campus Serra** (sem capturar `Centro-Serrano`), teto `<= 2026`, `flag_sigilo = 0`, zero PII, `COUNT(DISTINCT id_producao)`, transparência de estimativa monetária em bolsas e auto-reload via `dadosReloadSeq`.
6. Suíte completa de validação passando (`core.test_inicio*`, `teste_contrato.py`, `npm run build`, `npm run test:unit`, `npm run test:e2e` mock e `make test-e2e-live`), sem novas dependências externas.

## Scope

### IN
- **Home do Início (`/inicio`):** Busca Global Unificada + grade de 8 cards-atalho com contadores reais + atalho para Painel Analítico + bloco "Perguntar no Chat".
- **Painel Analítico (`/inicio/painel`):** preservação integral dos 3 painéis executivos atuais (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`) com botão de retorno/navegação limpa entre Home, Painel e Catálogos.
- **8 Catálogos filtráveis/paginados (`/inicio/<catalogo>`):**
  1. Pesquisadores
  2. Estudantes / Orientandos
  3. Grupos de Pesquisa
  4. Projetos de Pesquisa
  5. Bolsas e Orientações
  6. Produção Científica
  7. Áreas de Conhecimento
  8. Extensão e Comunidade
- **7 Páginas de Detalhe (`/inicio/<catalogo>/:id`):** Pesquisador, Estudante, Grupo, Projeto, Bolsa/Orientação, Produção Científica e Ação de Extensão, com cruzamento clicável entre entidades e listas/rankings de colaboração (coautores, orientadores/orientandos, membros do grupo).
- **Backend modular (`rpc/inicio.py` + novos submódulos enxutos, ex.: `rpc/inicio_catalogo.py`):** RPCs específicos e somente-leitura para resumo da Home, busca global, listagem/filtros por catálogo e detalhe por entidade.
- **Testes:** cobertura unitária no backend (sintético + `dados.db` real), testes unitários no frontend (Vitest) e testes E2E (Playwright mock + live).

### OUT
- Métricas externas do OpenAlex (citações, FWCI, h-index), Egressos (`egressos_summary`), Prêmios (`awards`) e relatórios de curadoria/proveniência (não existem no `dados.db` atual).
- Alterações no ETL (`Adito/etl/`) ou no schema do `dados.db`.
- Grafo visual interativo de rede de colaboração (nós/arestas tipo `PeopleNetworkOverview`).
- Seletor multi-campus ou dados além do teto `<= 2026`.
- Adição de dependências externas (npm ou Python) sem aprovação explícita.

### LATER
- Grafo interativo visual de rede de colaboração (coautoria, orientação e grupos) sem dependência pesada ou com biblioteca aprovada.
- Enriquecimento futuro no ETL (ex.: citações OpenAlex, Egressos, Prêmios) caso a equipe decida incorporar essas fontes ao `dados.db`.
- Botão "Fixar no Meu painel" a partir de visualizações dos catálogos/perfis.

## Constraints / Feasibility
- **100% local e offline:** todas as consultas rodam sobre `dados.db` via `connect_dados()` (SQLite somente-leitura), sem acesso à internet nem LLM.
- **Regras de domínio obrigatórias:**
  - Campus Serra: `campus LIKE 'Serra'` nas views de campus único e `('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'` nas 3 views do SRC.
  - Teto temporal `<= 2026` (`MAX_ANO_INICIO`).
  - Defesa em profundidade contra sigilo (`COALESCE(flag_sigilo, 0) = 0`), nunca expor `flag_sigilo` nem PII.
  - Obras únicas por `COUNT(DISTINCT id_producao)`.
  - Transparência de estimativa monetária em valores de bolsas (`investimento_total_estimado`, `valor_bolsa_mensal`).
  - Links externos (Lattes/CNPq/DOI) validados antes de renderizar (`^\d{16}$` para Lattes; `https?://` para URLs).
- **Performance em SQLite local:** volume atual (~6,7k participações, ~6,4k autorias, ~680 bolsas, ~202 projetos) é compacto; consultas parametrizadas com `LIMIT`/`OFFSET` e deduplicação eficiente rodam em poucos milissegundos.
- **Viabilidade:** alta, desde que entregue em **vertical slices incrementais** (evitando PR monolítico difícil de revisar).

## Assumptions
- [ASSUMPTION] A barra lateral (`SidebarNav.vue`) mantém o item único **`Início`** (`/inicio`) destacado como ativo em todas as sub-rotas `/inicio/*` (Home, Painel, Catálogos e Detalhes), com breadcrumb/navegação interna clara para voltar à Home ou alternar para o Painel.
- [ASSUMPTION] A rota legada `/dashboard` continua redirecionando para `/inicio` (e `/inicio/painel` pode ser acessada diretamente ou por query/sub-rota).
- [ASSUMPTION] Em **Pesquisadores**, listamos primariamente os currículos Lattes do Campus Serra (`vfact_pesquisador_curriculo_resolved`, 62 pesquisadores) e permitimos abrir perfil também de coordenadores/orientadores/líderes com `id_pessoa` presente nas demais views do campus, enriquecendo cada ficha com todas as 8 views.
- [ASSUMPTION] A entrega será fatiada em **4 vertical slices** no backlog (ex.: Slice 1 = Home estilo Horizon + Busca Global + Painel em `/inicio/painel`; Slice 2 = Catálogos + Perfis de Pessoas e Grupos; Slice 3 = Catálogos + Perfis de Projetos, Bolsas e Produção; Slice 4 = Áreas de Conhecimento + Extensão e Comunidade + E2E completo), podendo ser executados sequencialmente na branch `feat/melhorias-aba-inicio` ou em PRs separados por slice.

## Risks
- **Escopo grande em um único bloco (fadiga de revisão / regressão):** implementar 8 catálogos + 7 páginas de detalhe de uma só vez gera diffs enormes → **Mitigação:** fatiar em vertical slices independentes e testáveis, começando pela Home + Busca Global + Painel preservado.
- **Quebra de testes E2E existentes (`inicio.spec.ts`, `live-core.spec.ts`, `navigation.spec.ts`):** hoje esses testes esperam KPIs diretamente em `/#/inicio` → **Mitigação:** atualizar explicitamente os testes existentes no Slice 1 (validando a nova Home em `/#/inicio` e o Painel em `/#/inicio/painel`) e manter `make test-e2e-live` verde em cada slice.
- **Crescimento excessivo de `rpc/inicio.py`:** concentrar todos os RPCs de catálogos e perfis num único arquivo tornaria o módulo difícil de manter → **Mitigação:** manter `rpc/inicio.py` focado no Painel/filtros e organizar os novos RPCs em submódulo coeso (ex.: `rpc/inicio_portal.py` ou pacote `rpc/inicio/`), mantendo o padrão de registro automático em `rpc/registry.py`.
- **Inconsistência de `id_pessoa` entre fontes ou links externos inválidos:** alguns registros têm `id_pessoa` nulo ou `id_lattes` não numérico → **Mitigação:** tratar `id_pessoa IS NULL` sem gerar links quebrados e validar estritamente URLs/Lattes antes de exibir link clicável.

## Open Questions
- [BLOCKING? nao] Na navegação de `/inicio`, prefere manter o **Painel Analítico** acessível por um botão/aba proeminente no topo da Home (ex.: `Explorar` | `Painel Analítico`) para alternância em 1 clique? *(Assumido como sim; pode ajustar neste Review & Adjust.)*
- [BLOCKING? nao] Você prefere entregar todos os slices na mesma branch `feat/melhorias-aba-inicio` ou abrir PRs incrementais por slice? *(Pode decidir após ver o fatiamento das Stories.)*

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado sem ajustes adicionais no Checkpoint D1 (`2026-12-14`). Alternador em 1 clique (`Explorar` | `Painel Analítico`) confirmado.

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim (`2026-12-14`)
