# Discovery — Navegação em 2 Níveis no Início e Portal de Extensão Offline

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (entrevista `/grill-me` + análise de `ifesserra-lab/extensoes` + `dados.db` local + implementação atual da `EPIC-25` na branch `feat/melhorias-aba-inicio`)

## Intent
Reorganizar a aba **`Início`** em uma **navegação hierárquica de 2 níveis** — **Visão Geral**, **Pesquisa e Produção** e **Extensão e Comunidade** no 1º nível, com sub-barras dedicadas dentro de Pesquisa (8 sub-abas) e dentro de Extensão (7 sub-abas inspiradas em `ifesserra-lab/extensoes`) — mantendo 100% da operação nativa e offline sobre o `dados.db` local (Campus Serra, `<= 2026`, sem token de IA e sem alterar o ETL).

## Problem
- A barra horizontal atual de 9 abas no topo mistura o `Painel` com os catálogos de Pesquisa e `Extensão`, competindo com as 3 grandes frentes (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`).
- Enquanto **Pesquisa e Produção** já possui 7 catálogos navegáveis com 4 KPIs, gráficos trocáveis e fichas de detalhe, **Extensão e Comunidade** oferece apenas o catálogo de *Ações*, sem sub-abas dedicadas para **Extensionistas** (com perfil individual), **Temas**, **Comunidade** (público e funil da jornada), **Fomento** e **Pendências**.

## Current Situation (Números reais no `dados.db`, Campus Serra `<= 2026`)
- **Pesquisa e Produção:** 16 grupos, 62 pesquisadores (Lattes), 438 estudantes, 202 projetos públicos, 653 orientações/bolsas, 3.143 obras únicas.
- **Extensão e Comunidade (`vfact_extensao_*_resolved`, filtro multivalor `'; Serra; '`):**
  - **Ações:** `207`
  - **Extensionistas distintos (coordenadores + equipe):** `858`
  - **Temas (grandes áreas):** `8`
  - **Comunidade / Jornada:** `4.419` pessoas distintas · `6.741` participações → `6.080` aprovados → `5.787` certificados · `191.791 h`
  - **Fomento:** `46` ações com fomento externo (`22,2%`), `161` recurso próprio, `5` órgãos distintos
  - **Pendências:** `56` relatórios pendentes (`flag_relatorio_aprovado = 0`), `114` ações sem participação registrada

## Desired Outcome
1. **Cabeçalho fixo** (`Início` + *"Indicadores de Pesquisa e Extensão do IFES Campus Serra."* + `Atualizar`) preservado em todas as rotas `/inicio/*`.
2. **1º nível com 3 abas principais:** `Visão Geral` (`/inicio`, padrão), `Pesquisa e Produção` (`/inicio/pesquisa`) e `Extensão e Comunidade` (`/inicio/extensao`).
3. **2º nível dentro de `Pesquisa e Produção` (8 sub-abas):** `Resumo` (padrão) · `Grupos` · `Pesquisadores` · `Estudantes` · `Áreas` *(exclusivo de Pesquisa)* · `Projetos` · `Orientações` · `Publicações`.
4. **2º nível dentro de `Extensão e Comunidade` (7 sub-abas):** `Resumo` (padrão) · `Ações` · `Extensionistas` *(com página de perfil)* · `Temas` *(exclusivo de Extensão + drill-down)* · `Comunidade` *(público + funil da jornada)* · `Fomento` *(órgãos de fomento sem inventar R$)* · `Pendências` *(relatório pendente e sem participação)*.
5. **Padrão visual único** em todas as sub-abas de catálogo/diretório: barra de filtros com busca compacta à direita → 4 KPI cards (`InicioKpiGrid`) → gráficos trocáveis (`InicioChartCard`: 2 lado a lado, ou 1 amplo em `Áreas`/`Temas`) → diretório limpo em card único clicável para a ficha de detalhe.

## Scope

### IN
- Navegação em 2 níveis (`InicioPortalNav.vue`) substituindo a barra única de 9 abas, mantendo compatibilidade de rotas/redirects.
- Separação de escopo entre **`Áreas`** (exclusivo Pesquisa) e **`Temas`** (exclusivo Extensão).
- 5 novas sub-abas de Extensão no backend (`rpc/inicio_portal.py`) e frontend (`src/modules/inicio/`): `Extensionistas` (+ perfil `/inicio/extensao/extensionistas/:id`), `Temas` (+ drill-down `/inicio/extensao/temas/:id`), `Comunidade`, `Fomento` e `Pendências`.
- Atualização dos testes unitários backend (`core.test_inicio_portal`), contrato (`teste_contrato.py`), Vitest e Playwright (mock + live).

### OUT
- Alterações no ETL (`Adito/etl/`) ou schema do `dados.db`.
- Grafo visual interativo de rede (`NetworkGraph`), página separada de *Buscar* ou *Dados abertos* (coberto por `Explorar dados`).
- Referências a "Horizon" ou "SRC" nos rótulos visíveis ao usuário final.
- Novas dependências npm/Python.

### LATER
- Grafo de colaboração entre extensionistas/pesquisadores e exportação em lote direta nos diretórios.

## Constraints & Risks
- **Regras obrigatórias:** exclusivo Campus Serra (filtro multivalor `'; Serra; '` nas 3 views de Extensão, sem `Centro-Serrano`), teto `<= 2026`, `COALESCE(flag_sigilo, 0) = 0`, zero PII, `COUNT(DISTINCT id_producao)`, transparência de estimativa em bolsas, auto-reload via `dadosReloadSeq`, zero menções a "Horizon"/"SRC" na UI.
- **Risco principal:** quebra de links internos existentes (ex.: `/inicio/grupos`, `/inicio/extensao/:id`) ao mover sub-abas sob `/inicio/pesquisa/*` e `/inicio/extensao/*` → **Mitigação:** padronizar as rotas canônicas (mantendo `/inicio/pesquisa` e `/inicio/extensao` para os resumos e rotas claras para cada sub-aba + redirects de compatibilidade se necessário) e atualizar todos os links cruzados em `InicioDetalheView.vue` e nos testes.

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado sem ajustes adicionais no Checkpoint D1 (`2026-12-16`).

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim (`2026-12-16`)
