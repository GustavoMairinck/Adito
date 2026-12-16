# Requirements — Navegação em 2 Níveis no Início e Portal de Extensão Offline

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/portal-inicio-extensao-2niveis.md` (`PROBLEM_READY`)
**Classificacao de Processo:** NORMAL PROCESS

## Intent Summary
Reorganizar a aba **`Início`** em **2 níveis limpos** (`Visão Geral`, `Pesquisa e Produção` e `Extensão e Comunidade` no 1º nível; sub-barras dedicadas no 2º nível) e incorporar em **`Extensão e Comunidade`** as 5 novas frentes inspiradas em `ifesserra-lab/extensoes` (`Extensionistas` + perfil, `Temas` + drill-down, `Comunidade` com funil da Jornada, `Fomento` e `Pendências`), 100% offline sobre o `dados.db` local (Campus Serra, `<= 2026`).

## Functional Requirements

- **FR01 (Cabeçalho fixo e 1º nível com 3 abas principais):** Manter cabeçalho idêntico (`Início` + *"Indicadores de Pesquisa e Extensão do IFES Campus Serra."* + `Atualizar`) em todas as telas `/inicio/*`, e exibir no 1º nível exatamente **3 abas principais**:
  1. **Visão Geral** (`/inicio`) — abertura padrão (4 KPIs, 2 gráficos, ponte para o Chat, sem sub-barra de 2º nível e sem barra de busca).
  2. **Pesquisa e Produção** (`/inicio/pesquisa`) — abre no `Resumo` e exibe a sub-barra de Pesquisa.
  3. **Extensão e Comunidade** (`/inicio/extensao`) — abre no `Resumo` e exibe a sub-barra de Extensão.
- **FR02 (2º nível de `Pesquisa e Produção` — 8 sub-abas):** Exibir a sub-barra `Resumo` (`/inicio/pesquisa`) · `Grupos` (`/inicio/grupos`) · `Pesquisadores` (`/inicio/pesquisadores`) · `Estudantes` (`/inicio/estudantes`) · `Áreas` (`/inicio/areas`) · `Projetos` (`/inicio/projetos`) · `Orientações` (`/inicio/bolsas`) · `Publicações` (`/inicio/producoes`), preservando os 4 KPIs, gráficos trocáveis, filtros com busca compacta à direita, diretório em card único e páginas de detalhe já existentes.
- **FR03 (Separação de escopo em `Áreas` de Pesquisa):** Ajustar o catálogo e o detalhe de **`Áreas`** (`/inicio/areas` e `/inicio/areas/:id`) para agregar exclusivamente as frentes de **Pesquisa** (Pesquisadores, Grupos, Projetos e Orientações/Bolsas), removendo Extensão dessa visão.
- **FR04 (2º nível de `Extensão e Comunidade` — 7 sub-abas):** Exibir a sub-barra `Resumo` (`/inicio/extensao`) · `Ações` (`/inicio/extensao/acoes`) · `Extensionistas` (`/inicio/extensao/extensionistas`) · `Temas` (`/inicio/extensao/temas`) · `Comunidade` (`/inicio/extensao/comunidade`) · `Fomento` (`/inicio/extensao/fomento`) · `Pendências` (`/inicio/extensao/pendencias`), mantendo o mesmo padrão visual (`barra de filtros com busca compacta à direita → 4 KPIs → gráficos trocáveis → diretório em card único`).
- **FR05 (Sub-aba `Extensionistas` + Perfil individual):**
  - Catálogo paginado/filtrável (`ano`, `vinculo`, `papel` + busca por nome/ação) reunindo pessoas distintas (coordenadores + equipe de execução) no Campus Serra (`<= 2026`).
  - 4 KPIs: *Extensionistas distintos*, *Coordenadores*, *Equipe de execução*, *Ações com equipe*.
  - 2 gráficos: *Extensionistas por vínculo* (`horizontal_bar`) e *Extensionistas ativos por ano* (`bar`).
  - Página de detalhe (`/inicio/extensao/extensionistas/:id`): nome, vínculos/papéis, KPIs pessoais (ações coordenadas, atuações na equipe, período), links cruzados para ficha de Pesquisador/Estudante quando existirem e lista clicável das ações em que atuou.
- **FR06 (Sub-aba `Temas` + Drill-down exclusivo de Extensão):**
  - Agregação exclusiva de Extensão por `grande_area` (`vfact_extensao_acao_resolved` + `participacao` + `equipe`).
  - 4 KPIs: *Temas (grandes áreas)*, *Ações mapeadas*, *Público atendido*, *Certificados emitidos*.
  - 1 gráfico comparativo amplo: *Ações e certificados por tema* (`horizontal_bar`).
  - Drill-down (`/inicio/extensao/temas/:id`) com KPIs do tema e lista clicável das ações daquela grande área.
- **FR07 (Sub-aba `Comunidade` com funil da Jornada):**
  - Filtros (`ano`, `tipo_acao`, `natureza`, `grande_area` + busca por ação/coordenador).
  - 4 KPIs: *Público atendido (pessoas distintas)*, *Participações registradas*, *Certificados emitidos*, *Carga horária total (h)*.
  - 2 gráficos: **Funil da Jornada** (*Participações → Aprovados → Certificados*, `bar`) e *Público atendido e certificados por ano* (`line`).
  - Diretório paginado de ações ordenadas por alcance (`publico_atendido DESC`, exibindo público, certificados e carga horária, clicáveis para o detalhe da ação).
- **FR08 (Sub-aba `Fomento` — sem inventar valores monetários):**
  - Filtros (`ano`, `orgao_fomento`, `tipo_acao`, `grande_area` + busca).
  - 4 KPIs: *Ações com fomento externo*, *Recurso próprio*, *Órgãos de fomento*, *% fomentado*.
  - 2 gráficos: *Ações por órgão de fomento* (`horizontal_bar`, excluindo recurso próprio) e *Fomento externo vs. recurso próprio por ano* (`bar` multi-série).
  - Diretório paginado de ações com fomento externo (exibindo órgão de fomento, ano, tipo e coordenador, clicáveis para o detalhe da ação).
- **FR09 (Sub-aba `Pendências` — relatórios e participações):**
  - Filtros (`tipo_pendencia`: *Todas*, *Relatório pendente*, *Sem participação registrada* + `ano`, `tipo_acao` + busca).
  - 4 KPIs: *Relatórios pendentes*, *Sem participação registrada*, *Relatórios aprovados (%)*, *Total de ações monitoradas*.
  - 2 gráficos: *Pendências por ano de cadastro* (`bar`, 2 séries: Relatório pendente vs. Sem participação) e *Pendências por tipo de ação* (`horizontal_bar`).
  - Diretório paginado indicando claramente qual(is) pendência(s) cada ação possui, clicável para o detalhe da ação.

## Business / Domain Rules
- **BR01 (Campus Serra multivalor SRC):** Todas as consultas de Extensão aplicam `('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'` (nunca capturando `Centro-Serrano`).
- **BR02 (Teto temporal `<= 2026`):** Respeitar `MAX_ANO_INICIO = 2026` em todas as sub-abas (com série histórica `>= 2015` quando `ano is None`, e ano exato quando filtrado).
- **BR03 (Sem valores monetários inventados em Extensão):** A sub-aba `Fomento` exibe exclusivamente contagens de ações e órgãos (`orgao_fomento`), nunca exibindo `R$` para Extensão.
- **BR04 (Sem "Horizon"/"SRC" na UI e zero PII):** Nenhum rótulo visível ao usuário deve mencionar "Horizon" ou "SRC"; nunca expor CPF/e-mail/telefone nem `flag_sigilo`.
- **BR05 (Links cruzados seguros):** Na ficha de `Extensionista`, gerar link para `/inicio/pesquisadores/:id` ou `/inicio/estudantes/:id` somente quando o `id_pessoa` existir na respectiva base do Campus Serra.

## Non-Functional Requirements
- **NFR01 (100% offline e sem token de IA):** Toda a árvore `/inicio/*` opera com `llm_configured = false` e sem internet.
- **NFR02 (Reutilização e modularidade):** Reaproveitar `InicioKpiGrid`, `InicioChartCard`, `InicioCatalogoView`, `InicioDetalheView` e `rpc/inicio_portal.py` (estendendo os tipos suportados em `inicio.catalogo` e `inicio.detalhe`), com auto-reload via `dadosReloadSeq`.
- **NFR03 (Zero novas dependências):** Nenhum pacote npm ou Python novo.
- **NFR04 (Validação completa):** `core.test_inicio_portal`, `core.test_inicio_rpc`, `scripts/teste_contrato.py`, `npm run build`, `npm run test:unit` e `npm run test:e2e` (mock + live) passando.

## Assumptions
- **A01** — As rotas de Pesquisa mantêm os caminhos limpos já criados (`/inicio/grupos`, `/inicio/pesquisadores`, `/inicio/estudantes`, `/inicio/areas`, `/inicio/projetos`, `/inicio/bolsas`, `/inicio/producoes` e seus `:id`) enquanto o resumo fica em `/inicio/pesquisa`; em Extensão, o resumo fica em `/inicio/extensao`, as sub-abas em `/inicio/extensao/{acoes,extensionistas,temas,comunidade,fomento,pendencias}` e os detalhes em `/inicio/extensao/acoes/:id`, `/inicio/extensao/extensionistas/:id` e `/inicio/extensao/temas/:id` (com compatibilidade para `/inicio/extensao/:id` numérico redirecionando para `/inicio/extensao/acoes/:id`).
- **A02** — Os 5 novos catálogos de Extensão são servidos pelo mesmo RPC `inicio.catalogo` (`tipo` em `ext_extensionistas`, `ext_temas`, `ext_comunidade`, `ext_fomento`, `ext_pendencias`) e os novos detalhes pelo mesmo RPC `inicio.detalhe` (`tipo` em `extensionista`, `tema_extensao`), mantendo o contrato enxuto e uniforme.

## Key Decisions Proposed
1. **Navegação em 2 níveis limpa:** 1º nível = `Visão Geral` · `Pesquisa e Produção` · `Extensão e Comunidade`; 2º nível aparece apenas quando `Pesquisa e Produção` ou `Extensão e Comunidade` está ativo (Visão Geral fica 100% limpa).
2. **Reuso total de `inicio.catalogo` / `inicio.detalhe` + `InicioCatalogoView` / `InicioDetalheView`:** garante 100% de padronização visual (cabeçalho fixo, barra de filtros com busca compacta à direita, 4 KPIs, gráficos trocáveis e diretório em card único) com baixo custo de manutenção.
3. **Rotas retrocompatíveis:** `/inicio/extensao/:id(\\d+)` redireciona para `/inicio/extensao/acoes/:id` e `?aba=pesquisa` / `?aba=extensao` em `/inicio` redirecionam para `/inicio/pesquisa` e `/inicio/extensao`.

## Review & Adjust

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado sem ajustes adicionais no Checkpoint R1 (`2026-12-16`).

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim (`2026-12-16`)
