# Requirements — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/portal-inicio-horizon.md` (`PROBLEM_READY`)
**Classificacao de Processo:** HEAVY PROCESS

## Intent Summary
Transformar a aba **`Início`** (`/inicio`) do Adito em um **portal de descoberta acadêmica e institucional 100% offline** inspirado no **IFES Serra Lab / Horizon** sobre as 8 views do `dados.db` local (Campus Serra, teto `<= 2026`, sem token de IA e sem alterar o ETL), combinando **Busca Global Unificada**, **8 catálogos filtráveis/paginados**, **7 páginas de perfil/detalhe clicáveis** com cruzamento entre entidades, **drill-down de Áreas de Conhecimento**, preservação integral do **Painel Analítico** (`/inicio/painel`) e a ponte **"Perguntar no Chat"** (`/chat?novo=1`).

---

## Functional Requirements

### Navegação, Home e Painel Analítico
- **FR01 (Navegação unificada em `/inicio/*`):** Manter o item único **`Início`** na sidebar (`SidebarNav.vue`) ativo em todas as rotas `/inicio/*`, preservar o redirecionamento `/` → `/inicio` e `/dashboard` → `/inicio`, e oferecer um alternador em 1 clique no topo (ex.: **`Explorar`** | **`Painel Analítico`**) além de breadcrumbs nas páginas de catálogo e detalhe para retorno imediato à Home ou à listagem anterior.
- **FR02 (Home do Portal em `/inicio`):** Exibir na rota padrão `/inicio`:
  1. Cabeçalho enxuto com identidade do Adito (claro/escuro) e botão `Atualizar`;
  2. **Busca Global Unificada** em destaque;
  3. **Grade de 8 cards-atalho** com contadores reais do Campus Serra (`<= 2026`, não sigilosos): **Pesquisadores**, **Estudantes**, **Grupos de Pesquisa**, **Projetos de Pesquisa**, **Bolsas e Orientações**, **Produção Científica**, **Áreas de Conhecimento** e **Extensão e Comunidade**;
  4. **Acesso direto ao Painel Analítico (`/inicio/painel`)**;
  5. **Bloco discreto "Perguntar no Chat"** (`/chat?novo=1`) reutilizando `InicioChatBridge.vue`.
- **FR03 (Busca Global Unificada):** Permitir digitar um termo (com debounce e normalização sem acento/caixa) e retornar resultados agrupados por categoria (**Pesquisadores**, **Estudantes**, **Grupos**, **Projetos**, **Bolsas**, **Produções**, **Áreas** e **Ações de Extensão**), com limite controlado por grupo, contagem/resumo de correspondências, estado vazio amigável e clique direto para a página de detalhe (ou filtro da área).
- **FR04 (Preservação integral do Painel Analítico em `/inicio/painel`):** Mover/expor o painel executivo atual (sub-abas `Visão Geral`, `Pesquisa e Produção` e `Extensão e Comunidade`, filtros por ano/secundários, 4 KPIs por sub-aba, gráficos trocáveis `InicioChartCard`, tratamento `anos_minimos` e ponte para o Chat) em `/inicio/painel` sem regressão funcional nem visual.

### Catálogos Filtráveis e Paginados (`/inicio/<catalogo>`)
- **FR05 (Catálogo de Pesquisadores — `/inicio/pesquisadores`):** Listar pesquisadores do Campus Serra com busca textual (nome, áreas, linhas de pesquisa, titulação), filtros (titulação, bolsista de produtividade PQ, grande área), paginação, resumo quantitativo por pessoa (projetos, orientações, produções, grupos) e clique para o perfil (`/inicio/pesquisadores/:id`).
- **FR06 (Catálogo de Estudantes / Orientandos — `/inicio/estudantes`):** Listar estudantes distintos do Campus Serra (`vfact_orientacao_bolsa_resolved`) com busca textual (nome, curso, orientador), filtros (nível de treinamento, curso, modalidade/programa, ano), paginação e clique para o perfil (`/inicio/estudantes/:id`).
- **FR07 (Catálogo de Grupos de Pesquisa — `/inicio/grupos`):** Listar grupos de pesquisa do Campus Serra (`vfact_grupo_pesquisa_membro_resolved`) com busca textual (nome, sigla, linhas de pesquisa, líderes, parceiros), filtros (situação, grande área), paginação, contagem de membros ativos/líderes e clique para o detalhe (`/inicio/grupos/:id`).
- **FR08 (Catálogo de Projetos de Pesquisa — `/inicio/projetos`):** Listar projetos de pesquisa não sigilosos do Campus Serra (`vfact_projeto_pesquisa_resolved`) com busca textual (título, coordenador, palavras-chave, parceiros, grupos), filtros (ano de início, natureza, grande área, parecer/aprovado), paginação e clique para o detalhe (`/inicio/projetos/:id`).
- **FR09 (Catálogo de Bolsas e Orientações — `/inicio/bolsas`):** Listar bolsas e orientações do Campus Serra (`vfact_orientacao_bolsa_resolved`) com busca textual (plano de trabalho, projeto, orientador, estudante, edital), filtros (ano, programa de fomento, modalidade, agência financiadora), paginação, indicação transparente de investimento estimado e clique para o detalhe (`/inicio/bolsas/:id`).
- **FR10 (Catálogo de Produção Científica — `/inicio/producoes`):** Listar **obras únicas** do Campus Serra (deduplicadas por `id_producao` em `vfact_producao_cientifica_resolved`) com busca textual (título, autores, veículo/periódico, DOI/ISSN), filtros (ano, tipo macro, subtipo), paginação e clique para o detalhe (`/inicio/producoes/:id`).
- **FR11 (Catálogo e Drill-down de Áreas de Conhecimento — `/inicio/areas` e `/inicio/areas/:slug`):** Agregar transversalmente as grandes áreas (`grande_area`) e áreas de conhecimento (`area_conhecimento`) presentes nas bases do Campus Serra, exibindo contadores por frente (pesquisadores, grupos, projetos, bolsas e ações de extensão) e permitindo abrir o drill-down da área com acesso rápido às entidades relacionadas.
- **FR12 (Catálogo de Extensão e Comunidade — `/inicio/extensao`):** Listar ações de extensão e ensino do Campus Serra (`vfact_extensao_acao_resolved` enriquecido com agregações de participações e equipe) com busca textual (título, coordenador, processo, órgão de fomento), filtros (ano de cadastro, tipo de ação, natureza, grande área, fomento/relatório), paginação e clique para o detalhe (`/inicio/extensao/:id`).

### Páginas de Perfil e Detalhe Clicáveis (`/inicio/<catalogo>/:id`)
- **FR13 (7 Páginas de Detalhe com cruzamento entre entidades):** Disponibilizar fichas completas, somente-leitura e interligadas:
  1. **Pesquisador (`/inicio/pesquisadores/:id`):** nome, titulação, bolsa PQ (categoria), link Lattes público (quando 16 dígitos válidos), data de atualização do CV, formações acadêmicas, idiomas, grandes áreas/áreas de atuação/linhas de pesquisa, projetos coordenados (clicáveis), orientações/estudantes (clicáveis), grupos CNPq (clicáveis), produções científicas agrupadas/listadas (clicáveis), ranking de **coautores frequentes** e ações de extensão (coordenador/equipe, clicáveis).
  2. **Estudante / Orientando (`/inicio/estudantes/:id`):** nome, cursos, níveis de treinamento, orientadores (clicáveis), histórico de bolsas/voluntariado (clicáveis), projetos vinculados (clicáveis) e participação em grupos CNPq / extensão quando houver vínculo por `id_pessoa`.
  3. **Grupo de Pesquisa (`/inicio/grupos/:id`):** nome, sigla, situação, ano de formação, data da situação/último envio, link URL CNPq (quando válido), grande área, área de conhecimento, linhas de pesquisa, instituições parceiras, líderes e membros (ativos/egressos, clicáveis quando houver perfil) e projetos relacionados.
  4. **Projeto de Pesquisa (`/inicio/projetos/:id`):** título, origem do registro, natureza, parecer da diretoria, status de aprovação, período (`data_inicio` / `data_fim` / `duracao_meses_prevista`), grande área/área, palavras-chave, coordenador (clicável), parceiros demandantes, grupos de pesquisa vinculados (clicáveis quando no campus) e bolsas/planos de trabalho vinculados (clicáveis).
  5. **Bolsa / Orientação (`/inicio/bolsas/:id`):** título do plano de trabalho, código, edital, programa de fomento, modalidade, agência financiadora, período e duração, valor mensal e investimento total **estimado** (com rótulo explícito de estimativa), status (cancelado/relatório enviado), orientador (clicável), estudante (clicável) e projeto vinculado (clicável).
  6. **Produção Científica (`/inicio/producoes/:id`):** título, ano, tipo macro e subtipo, natureza do artigo, veículo/periódico, DOI (link `https://doi.org/...` quando válido) e ISSN/ISBN, lista de coautores (clicáveis quando possuírem perfil no campus).
  7. **Ação de Extensão (`/inicio/extensao/:id`):** título, ação pai (quando houver), processo, data/ano de cadastro, tipo, natureza, grande área, órgão de fomento, status do relatório aprovado, URL de detalhe (quando válida), coordenador (clicável quando possuir perfil), KPIs da ação (público atendido distinto, participações, certificados emitidos, carga horária total) e equipe de execução (papel, vínculo, período).

---

## Business / Domain Rules

- **BR01 (Recorte exclusivo Campus Serra):** Todas as consultas da Home, Busca Global, Catálogos, Perfis e Painel restringem-se ao **Campus Serra**:
  - Views de campus único (`vfact_projeto_pesquisa_resolved`, `vfact_orientacao_bolsa_resolved`, `vfact_pesquisador_curriculo_resolved`, `vfact_producao_cientifica_resolved`, `vfact_grupo_pesquisa_membro_resolved`): `campus LIKE 'Serra'`.
  - Views multivalor do SRC (`vfact_extensao_acao_resolved`, `vfact_extensao_participacao_resolved`, `vfact_extensao_equipe_execucao_resolved`): `('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'` (sem capturar `'Centro-Serrano'`).
- **BR02 (Teto temporal `<= 2026`):** Nenhum registro com ano superior a `2026` (`MAX_ANO_INICIO = 2026`) entra nas contagens, buscas, catálogos ou perfis, mantendo consistência com o Painel Analítico (registros sem ano permanecem elegíveis quando a entidade não depende de ano, ex.: currículo Lattes ou grupo sem filtro de ano).
- **BR03 (Exclusão de projetos sigilosos e zero PII):** Aplicar sempre `COALESCE(flag_sigilo, 0) = 0` em `vfact_projeto_pesquisa_resolved`; nunca retornar `flag_sigilo` nem campos pessoais sensíveis (CPF, e-mail, telefone) em nenhum payload RPC.
- **BR04 (Deduplicação de produção científica):** Toda contagem, busca e listagem de produções científicas deve deduplicar por `id_producao` (`COUNT(DISTINCT id_producao)` / agrupamento por `id_producao`), evitando multiplicar obras com múltiplos coautores.
- **BR05 (Transparência de estimativa financeira):** Todo valor monetário de bolsa (`valor_bolsa_mensal`, `investimento_total_estimado`, `investimento_previsto_original`) deve ser rotulado explicitamente como **estimativa calculada** na UI.
- **BR06 (Validação de links externos e segurança):**
  - Link Lattes somente é renderizado quando `id_lattes` tiver exatamente 16 dígitos numéricos (`^\d{16}$`), apontando para `http://lattes.cnpq.br/<id_lattes>` com `rel="noopener noreferrer"`.
  - URLs externas (`url_cnpq`, `url_detalhe`, `doi`) só viram links clicáveis após validação de esquema seguro (`https://` ou `http://`, ou DOI normalizado para `https://doi.org/...`), nunca renderizando `javascript:` ou HTML bruto.
- **BR07 (Identificadores nulos / entidades fora do campus):** Quando `id_pessoa` ou `id_projeto` for nulo (ou o coautor/membro pertencer a outro campus/externo sem ficha no Campus Serra), exibir o nome como texto simples (sem link quebrado para 404).

---

## Non-Functional Requirements

- **NFR01 (100% offline e livre de token de IA):** Toda a árvore `/inicio/*` funciona sem internet e com `llm_configured = false`, sem banners intrusivos nem bloqueios.
- **NFR02 (Desempenho e paginação controlada):** Todas as listagens de catálogos devem ser paginadas no backend (`page`, `page_size` com limite máximo seguro, ex.: `50`) e a busca global deve limitar resultados por categoria (ex.: `limit` padrão `5` por tipo, máximo `15`), garantindo resposta ágil sobre SQLite local sem carregar milhares de linhas de uma vez na memória do frontend.
- **NFR03 (Arquitetura modular e auto-reload):**
  - Backend: manter `rpc/inicio.py` focado no Painel Analítico e criar submódulo dedicado (ex.: `rpc/inicio_portal.py`) registrado em `rpc/registry.py`, reutilizando helpers comuns de filtro/campus/sigilo/normalização sem duplicação.
  - Frontend: manter modularização sob `src/modules/inicio/` (composables, sub-views/componentes de Home, Busca, Catálogos e Detalhes), reagindo automaticamente a `dadosReloadSeq` (`useAtualizacoes`).
- **NFR04 (Identidade visual, temas e acessibilidade):** Seguir rigorosamente a paleta, tipografia e componentes do Adito nos temas claro e escuro; incluir `data-testid` estáveis, navegação por teclado, `aria-label` em campos de busca/filtros/paginação e `type="button"` em botões não-submit.
- **NFR05 (Zero novas dependências e cobertura de testes):** Nenhuma dependência externa nova (npm ou Python); manter passando `core.test_inicio*`, `teste_contrato.py`, `npm run build`, `npm run test:unit`, `npm run test:e2e` (mock) e `make test-e2e-live` ao final de cada vertical slice.

---

## User Scenarios

### Main Flows
1. **Descoberta pela Busca Global:** Usuário abre o Adito em `/inicio`, digita `"inteligencia artificial"` ou o nome de um docente (sem acento), vê resultados agrupados por tipo (Pesquisadores, Grupos, Projetos, Produções, Ações de Extensão) e clica direto em um pesquisador para abrir sua ficha completa.
2. **Navegação por Catálogo + Cruzamento:** Usuário clica no card **Grupos de Pesquisa (16)** → filtra por grande área → abre um grupo → clica em um líder → navega para a ficha do Pesquisador → clica em um projeto coordenado → consulta as bolsas/estudantes daquele projeto.
3. **Alternância para o Painel Analítico:** Usuário na Home (`/inicio`) clica em **Painel Analítico** (`/inicio/painel`), consulta os 4 KPIs e gráficos interativos de `Visão Geral`, `Pesquisa e Produção` ou `Extensão e Comunidade`, e volta em 1 clique para **Explorar** (`/inicio`).
4. **Ponte para o Chat:** Usuário quer cruzar algo fora dos catálogos padrão, clica em **"Perguntar no Chat"** (ou numa sugestão) e vai para `/chat?novo=1` com nova conversa limpa.

### Alternative / Error / Edge Cases
- **Busca sem resultados:** Exibe estado vazio claro sugerindo outro termo ou explorar os catálogos / perguntar no Chat.
- **ID inexistente ou projeto sigiloso acessado via URL (`/inicio/projetos/999999`):** Backend retorna `404` (`ApiError`); frontend exibe estado amigável *"Registro não encontrado no Campus Serra"* com botão para voltar ao catálogo ou à Home.
- **Termo com acentos, maiúsculas ou espaços extras:** Busca normalizada (case-insensitive e accent-insensitive, ex.: `"joao"` encontra `"João"`, `"extensao"` encontra `"Extensão"`).
- **Recarga de base (`dadosReloadSeq`):** Após atualização do `dados.db` nas Configurações, a Home, o catálogo aberto ou a ficha de detalhe recarregam automaticamente os dados atualizados.
- **Sem provedor de IA (`llm_configured = false`):** Toda a experiência `/inicio/*` opera normalmente; apenas o clique em "Perguntar no Chat" exibe o aviso discreto com atalho para `Configurações → Provedor de IA`.

---

## Data & Technical Context

### Mapeamento das 8 views do `dados.db` (somente-leitura)
| Entidade / Frente | View principal | Chave de detalhe | Principais colunas utilizadas |
|---|---|---|---|
| Pesquisador | `vfact_pesquisador_curriculo_resolved` (+ cruzamento nas outras 7 views) | `id_pessoa_pesquisador` (`id_pessoa`) | `nome_pesquisador`, `id_lattes`, `titulacao`, `flag_bolsista_produtividade`, `categoria_bolsa_produtividade`, `data_atualizacao_cv`, `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas` |
| Estudante | `vfact_orientacao_bolsa_resolved` | `id_pessoa_orientado` (`id_pessoa`) | `nome_orientado`, `curso_orientado`, `nivel_treinamento_aluno`, `programa_fomento`, `modalidade`, `id_pessoa_orientador`, `nome_orientador`, `id_projeto`, `titulo_projeto` |
| Grupo de Pesquisa | `vfact_grupo_pesquisa_membro_resolved` | `id_grupo_pesquisa` | `nome_grupo`, `sigla_grupo`, `situacao_grupo`, `ano_formacao`, `url_cnpq`, `grande_area`, `area_conhecimento`, `linhas_pesquisa`, `instituicoes_parceiras`, `id_pessoa_membro`, `nome_membro`, `papel_membro`, `flag_ativo`, `flag_lider` |
| Projeto de Pesquisa | `vfact_projeto_pesquisa_resolved` | `id_projeto` | `titulo_projeto`, `origem_registro`, `natureza_projeto`, `parecer_diretoria`, `flag_aprovado`, `data_inicio`, `data_fim`, `ano_inicio`, `ano_fim`, `duracao_meses_prevista`, `grande_area`, `area_conhecimento`, `id_pessoa_coordenador`, `coordenador_nome`, `palavras_chave`, `parceiros_demandantes`, `grupos_pesquisa`, `grupos_externos` |
| Bolsa / Orientação | `vfact_orientacao_bolsa_resolved` | `id_orientacao` | `titulo_plano_trabalho`, `codigo_plano_trabalho`, `titulo_edital`, `ano`, `programa_fomento`, `modalidade`, `agencia_financiadora`, `data_inicio`, `data_fim`, `duracao_meses_efetiva`, `valor_bolsa_mensal`, `investimento_total_estimado`, `flag_cancelado`, `flag_relatorio_enviado`, `id_pessoa_orientador`, `id_pessoa_orientado`, `id_projeto` |
| Produção Científica | `vfact_producao_cientifica_resolved` | `id_producao` | `titulo_producao`, `ano`, `tipo_macro_producao`, `subtipo_producao`, `natureza_artigo`, `veiculo_publicacao`, `doi`, `issn_isbn`, `id_pessoa_autor`, `nome_autor` |
| Áreas de Conhecimento | Transversal (`pesquisador`, `grupo`, `projeto`, `orientacao`, `extensao_acao`) | `grande_area` (slug) | `grande_area`, `area_conhecimento` |
| Ação de Extensão | `vfact_extensao_acao_resolved` + `participacao` + `equipe_execucao` | `id_acao` | `titulo_acao`, `titulo_acao_pai`, `processo`, `data_cadastro`, `ano_cadastro`, `tipo_acao`, `natureza`, `grande_area`, `id_pessoa_coordenador`, `coordenador_nome`, `orgao_fomento`, `flag_relatorio_aprovado`, `url_detalhe`, `carga_horaria`, `flag_certificado`, `id_pessoa_participante`, `nome_membro`, `vinculo`, `papel_membro` |

### Integração de Backend e Frontend
- **Novos RPCs propostos (módulo `rpc/inicio_portal.py`, registrado em `rpc/registry.py`):**
  - `inicio.portal_resumo` — contadores reais dos 8 catálogos para a Home.
  - `inicio.buscar` — busca global unificada agrupada por categoria.
  - `inicio.catalogo` (ou RPCs específicos por frente) — listagem paginada + facetas/filtros de cada um dos 8 catálogos.
  - `inicio.detalhe` (ou RPCs específicos por entidade) — ficha completa + relacionamentos cruzados de cada uma das 7 entidades e drill-down de área.
- **Rotas frontend (`Adito/app/frontend-vue/src/router/`):**
  - `/inicio` (Home do Portal)
  - `/inicio/painel` (Painel Analítico preservado)
  - `/inicio/pesquisadores`, `/inicio/pesquisadores/:id`
  - `/inicio/estudantes`, `/inicio/estudantes/:id`
  - `/inicio/grupos`, `/inicio/grupos/:id`
  - `/inicio/projetos`, `/inicio/projetos/:id`
  - `/inicio/bolsas`, `/inicio/bolsas/:id`
  - `/inicio/producoes`, `/inicio/producoes/:id`
  - `/inicio/areas`, `/inicio/areas/:slug`
  - `/inicio/extensao`, `/inicio/extensao/:id`

---

## Assumptions
- **A01** — A busca sem acento em SQLite local será garantida via normalização consistente no backend Python (função customizada registrada na conexão ou filtragem normalizada sobre campos textuais), já que o `LOWER()` nativo do SQLite só cobre ASCII.
- **A02** — O perfil de **Pesquisador** (`/inicio/pesquisadores/:id`) aceita tanto `id_pessoa` presente em `vfact_pesquisador_curriculo_resolved` (62 currículos Lattes do Campus Serra) quanto `id_pessoa` de coordenadores/orientadores/líderes ativos nas demais views do campus, exibindo aviso discreto quando o currículo Lattes não estiver vinculado.
- **A03** — Os novos RPCs do portal serão registrados em `Adito/app/backend/nucleo/rpc/inicio_portal.py` (compartilhando helpers de campus/sigilo/ano com `rpc/inicio.py`) e refletidos no contrato `referencia.json` / `teste_contrato.py`.
- **A04** — A implementação será fatiada em **4 vertical slices** (EPIC-25):
  - **Slice 1:** Home estilo Horizon (`/inicio`), Busca Global Unificada (`inicio.portal_resumo`, `inicio.buscar`), Painel Analítico preservado em `/inicio/painel` e atualização dos E2E existentes.
  - **Slice 2:** Catálogos e páginas de detalhe de **Pesquisadores**, **Estudantes** e **Grupos de Pesquisa**.
  - **Slice 3:** Catálogos e páginas de detalhe de **Projetos de Pesquisa**, **Bolsas e Orientações** e **Produção Científica**.
  - **Slice 4:** **Áreas de Conhecimento** (catálogo + drill-down), **Extensão e Comunidade** (catálogo + detalhe) e suíte E2E completa (mock + live).

## Out of Scope
- OpenAlex (citações, FWCI, h-index), Egressos, Prêmios e curadoria/proveniência.
- Alterações no ETL (`Adito/etl/`) ou no schema do `dados.db`.
- Grafo visual interativo de nós/arestas (`PeopleNetworkOverview`).
- Exportação em lote nos novos catálogos (pode ser avaliada em fase futura; o `Explorar dados` continua oferecendo exportação CSV/Excel completa).
- Novas dependências npm/Python.

## Key Decisions Proposed
1. **Separação limpa Home × Painel:** `/inicio` vira a **Home de Descoberta** (Busca Global + 8 cards + atalho Painel + Chat) e `/inicio/painel` preserva 100% do Painel Analítico atual, com alternador em 1 clique no topo (`Explorar` | `Painel Analítico`).
2. **Normalização accent-insensitive no backend:** registrar função SQLite de normalização Unicode (`unaccent_lower`) na conexão do portal para que buscas por `"joao"`, `"extensao"`, `"producao"` funcionem instantaneamente em qualquer campo textual.
3. **Submódulo `rpc/inicio_portal.py`:** manter `rpc/inicio.py` limpo para o Painel Analítico e isolar os novos RPCs de portal/catálogos/detalhes em `rpc/inicio_portal.py`, compartilhando apenas os helpers de regras de domínio.
4. **Fatiamento em 4 vertical slices:** entregar valor testável e revisável a cada etapa, sem PR monolítico.

---

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito, regra ou decisão antes do Gate G1.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado sem ajustes adicionais no Checkpoint R1 (`2026-12-14`).

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim (`2026-12-14`)
