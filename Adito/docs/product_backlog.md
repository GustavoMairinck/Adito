# Product Backlog — Adito

Backlog do Adito no monorepo. As stories do porte desktop (US-001 a US-015) estão indexadas em [README.md](README.md); aqui fica o que veio depois do Discovery rev. 4.

## Epics

### EPIC-07: ETL do Adito
Extração do bruto de SRC, SigPesq, CNPq/DGP e Lattes, cruzamento das bases por nome normalizado em `Adito/etl/`. Origem: `docs/discovery/adito.md` (rev. 4 e rev. 5) e `docs/requirements/adito-etl.md` (rev. 1 e rev. 2).
- **Stories**: US-ETL-01 a US-ETL-07 (US-ETL-08 e US-ADITO-DUCKDB-01 substituídas pelo EPIC-08).

### EPIC-08: Migração da Arquitetura de Dados Acadêmicos para 100% SQLite (dados.db)
Unificação da camada relacional (42 tabelas 3FN do Modelo ASTA) e da camada analítica (6 VIEWs de fatos dinâmicas) em um único banco SQLite (`dados.db`) gerado diretamente por script Python (`sqlite3`), eliminando Docker, PostgreSQL, JSONs intermediários e DuckDB, e adaptando o backend núcleo com segurança estrita (`mode=ro`, `set_authorizer`), busca sem acentos e transpilação `sqlglot`. Origem: `docs/discovery/migracao-arquitetura-sqlite.md`, `docs/requirements/migracao-arquitetura-sqlite.md` e ADRs 0001 a 0004.
- **Stories**: US-SQLITE-01 a US-SQLITE-04.

### EPIC-09: Produtividade de Desenvolvimento & Automação Local (DevEx)
Criação de ponto de entrada único via Makefile na raiz do monorepo para unificar setup de ambientes virtuais e dependências, reconstrução do banco relacional com fatos em < 5s, inicialização do app desktop, execução consolidada das suítes de testes automatizados e resiliência de onboarding em ambientes limpos (Issues #83, #84, #87 e #88). Origem: `docs/discovery/automacao-makefiles-devex.md`, `docs/requirements/automacao-makefiles-devex.md`, `Adito/docs/discovery/correcao-onboarding-makefile-desktop.md` e `Adito/docs/requirements/correcao-onboarding-makefile-desktop.md`.
- **Stories**: US-DEVEX-01 a US-DEVEX-05.

### EPIC-10: Garantia de Qualidade — Testes Automatizados, Performance e Avaliação da IA (Issue #71)
Estruturação da suíte completa de qualidade do Adito: testes unitários no frontend Vue (Vitest + Vue Test Utils), testes E2E híbridos com Playwright (mock de `__TAURI_INTERNALS__` + bridge live com `desktop_server.py`), benchmark de performance/latência do núcleo local sobre o `dados.db` real com SLOs e avaliação híbrida de acurácia da IA (SQL gabarito executada + LLM-as-a-Judge) com dataset independente. Origem: `Adito/docs/discovery/testes-automatizados-qualidade.md` e `Adito/docs/requirements/testes-automatizados-qualidade.md`.
- **Stories**: US-QA-01 a US-QA-04.

### EPIC-11: Suporte Multi-Provedor de IA (BYOK)
Habilitação de múltiplos provedores de IA com suporte completo a Chat + Embeddings no Adito (Gemini, OpenAI, OpenRouter, Mistral AI, Z.AI/GLM, Together AI, Fireworks AI e Ollama local) usando apenas `langchain-openai` como nova dependência, com proteção de dimensão vetorial, fallback defensivo, cofre do SO isolado por provedor com retrocompatibilidade v0.1.0, empacotamento PyInstaller, dropdown customizado com indicador "Em uso" e avisos na Base de conhecimento. Origem: `Adito/docs/discovery/suporte-multi-provedor-llm.md` e `Adito/docs/requirements/suporte-multi-provedor-llm.md`.
- **Stories**: US-LLM-01 a US-LLM-04.

### EPIC-12: Cancelamento de Prompts e Streaming em Segundo Plano no Chat
Capacidade de abortar respostas em andamento no chat do Adito via botão **"Parar"** ou tecla **`Esc`** sem perder o texto já digitado nem gravar respostas incompletas no `app.db`, com execução em segundo plano independente por conversa/rota, indicador de carregamento na sidebar, filtro pós-abort no IPC (`core.ts`) e cancelamento cooperativo no `BIAgent` para economizar cota de API BYOK. Origem: `Adito/docs/discovery/abortar-prompt-chat.md` e `Adito/docs/requirements/abortar-prompt-chat.md`.
- **Stories**: US-CHAT-01 e US-CHAT-02.

### EPIC-13: Atualização Automática (Opt-in) e Auto-Reload de Telas
Evolução do sistema de distribuição desktop (`ADR-0006`/`ADR-0007`) com opção opt-in em Configurações (desligada por padrão) para verificação periódica/foco, download em segundo plano do executável com proteção de chat ativo e contagem regressiva de 10s (com "Reiniciar agora" e "Adiar"), auto-update de `dados.db` priorizando o executável e sinal reativo `dadosReloadSeq` para recarga automática de Dashboard, Meu painel, Contextos/Chat e Administração com toast discreto, sem reindexação automática de embeddings. Origem: `Adito/docs/discovery/auto-update-reload.md` e `Adito/docs/requirements/auto-update-reload.md`.
- **Stories**: US-UPD-01 e US-UPD-02.

### EPIC-14: Relatórios a partir das respostas do chat
Relatório montado por **modelo fixo**, sem LLM, a partir de respostas já recebidas no chat: botão **"Mais" (+)** → **Criar relatório**, seleção das perguntas da conversa como seções, relatório gravado como **mensagem da conversa** com os números recalculados sobre os dados atuais, e **exportação em PDF** com visual de documento formal: logo pequena com o nome "Adito" e número da página no topo, primeira página com os dados do relatório e o conteúdo, uma página por seção com Tabela N e Figura N (ou Quadro N) e a fonte, e o Apêndice A com o SQL (ajustado em 2026-11-26). Texto interpretativo por LLM fica para depois. Origem: `Adito/docs/discovery/relatorios-chat.md` e `Adito/docs/requirements/relatorios-chat.md` (HEAVY PROCESS).
- **Stories**: US-REL-01 a US-REL-04.

### EPIC-15: Exportação de Dados do Chat para CSV e Excel (`.xlsx`)
Exportação direta dos dados completos retornados em tabelas e gráficos das respostas do Chat para **CSV** (padrão Excel PT-BR: UTF-8 BOM, separador `;`, proteção contra Formula Injection) e **Excel nativo (`.xlsx` OOXML)** em TypeScript puro (zero novas dependências em npm/Python), com comando Rust `exportar_arquivo` usando o plugin oficial `tauri-plugin-dialog = "2"` (aprovado pelo usuário) para abrir o diálogo nativo **"Salvar como..."** do SO com gravação atômica, fallback `showSaveFilePicker`/`Blob` no navegador/E2E e botão dropdown acessível **"Exportar"** com toast de confirmação. Origem: `Adito/docs/discovery/exportar-dados-csv-excel.md` e `Adito/docs/requirements/exportar-dados-csv-excel.md`.
- **Stories**: US-EXP-01 e US-EXP-02.

### EPIC-16: Refatoração de Carga ETL e das 6 Views Analíticas (Issue #138)
Correção de integridade da carga ETL (`orientacao` deduplicada por `id_origem` com atualização de estado mutável e `etl-cruzar` automático no `make db`), refatoração das 6 views analíticas em `04_fatos_views.sql` (remoção de colunas redundantes/constantes, `flag_*`, chaves `id_pessoa_<papel>` e IDs estruturais, novos atributos sem *fan-out* e política única de ausentes), proteção de compatibilidade de schema no Tauri (`FORMATO = 2`) e alinhamento completo de contexto, validador SQL, dashboard, spec e testes. Origem: `Adito/docs/discovery/refatoracao-etl-views-analiticas.md` e `Adito/docs/requirements/refatoracao-etl-views-analiticas.md`.
- **Stories**: US-ETL-09 e US-SQLITE-05.

### EPIC-17: Embeddings locais no `dados.db` e respostas mais estáveis (PR #141)
Troca dos embeddings por API por um modelo local (`e5-small-int8`, fastembed/ONNX): os vetores dos valores são gerados na publicação do `dados.db` e completados na máquina do usuário no `app.db`, os exemplos e a Base de conhecimento deixam de usar API, os valores da pergunta são achados sem LLM e o validador recusa filtro com valor inexistente. Origem: [ADR-0009](../../Docs/ADR/ADR-0009-embeddings-locais-no-dados-db.md) e [ADR-0010](../../Docs/ADR/ADR-0010-contexto-da-conversa-no-gerador-de-sql.md).
- **Stories**: US-EMB-01 a US-EMB-05.

### EPIC-18: Padronização de Dropdowns, Cancelamento Seguro e Unificação de Configurações
Criação de componente reutilizável (`AppSelect.vue`) no padrão visual de cores, tema claro/escuro e acessibilidade do `ProviderSelect.vue` com posicionamento via `Teleport` para substituir os `<select>` nativos do aplicativo (Chat, Dashboard e Explorar Dados), confirmação prévia + botão **Cancelar** com confirmação + cancelamento cooperativo real via RPC `$cancel` (`threading.Event`) e guarda de rota em **Carregar e indexar contextos**, além da unificação de **Configurações** (`/configuracoes`) e **Administração** (`/admin`) em uma única tela **Configurações** com 4 abas (**Provedor de IA**, **Contextos de dados**, **Auditoria SQL** e **Sistema**), remoção completa da funcionalidade de **Base de conhecimento** (UI + RPCs `admin.trainings.*`) e limpeza da aba **Sistema** (versão real via Tauri `getVersion()`, status dos bancos, atualização automática e IA em operação, sem *SQLite Vec*). Origem: `Adito/docs/discovery/ux-dropdowns-e-cancelamento-indexacao.md`, `Adito/docs/requirements/ux-dropdowns-e-cancelamento-indexacao.md`, `Adito/docs/discovery/unificacao-configuracoes-administracao.md` e `Adito/docs/requirements/unificacao-configuracoes-administracao.md`.
- **Stories**: US-ADM-01 a US-ADM-05.

### EPIC-19: Explorar dados (Issue #134)
Redesenho da tela Explorar dados: tabela escolhida no topo, busca e colunas visíveis na lateral, cabeçalho e primeira coluna fixos e paginação sem piscar; abas de consulta SQL só com `SELECT` e sem IA (`explorer.sql`, até 1.000 linhas) com tabela, gráfico, valor único e fixar no painel; modo Gráfico mantido; nomes amigáveis das tabelas só no front; gráficos sem ID como métrica e com barras horizontais para categorias, também no chat, no Meu painel e no `dashboard_agent`. Origem: issue #134 e revisão de 2026-11-29.
- **Stories**: US-EXPL-01.

### EPIC-20: Correção do Extrator Lattes via Nova API Pública do CNPq (Issue #143)
Substituição do download quebrado baseado em `scriptLattes`/Playwright pelo consumo direto da nova API pública oficial do CNPq (`busca-cv-lattes-api.cnpq.br`, endpoints JSON + XML canônico sem reCAPTCHA nem Playwright) via `httpx`, preservando 100% do contrato JSON de `brutos/lattes/<id16>.json`, as garantias de LGPD/anti-PII, retries com backoff exponencial, falha isolada por currículo, gravação atômica, retrocompatibilidade de `adito-etl lattes-converter` e validação ponta a ponta até o `dados.db` (`vfact_producao_cientifica_resolved` e `vfact_pesquisador_curriculo_resolved`). Origem: `Adito/docs/discovery/extrator-lattes-api-cnpq.md` e `Adito/docs/requirements/extrator-lattes-api-cnpq.md`.
- **Stories**: US-ETL-10 e US-ETL-11.

### EPIC-21: Novas Views Analíticas e Ajustes de Consistência no `dados.db` (Issue #139)
Expansão da camada analítica do `dados.db` de 6 para 8 views (171 colunas líquidas, cobertura de 58/82 tabelas 3FN) com criação de `vfact_extensao_equipe_execucao_resolved` (16 colunas) e `vfact_pesquisador_curriculo_resolved` (14 colunas, `id_lattes` puro e `formacoes_academicas` limpa sem ruído de carga horária), correção unificada de `campus`/`instituicao_vinculo` em `vfact_producao_cientifica_resolved`, remoção da coluna redundante `area_conhecimento` em `vfact_extensao_acao_resolved`, atualização do ETL (`popular_banco.py`), contexto mínimo consistente (`views.json`, `rules.md` com URL dinâmica do Lattes, `examples.json`), embeddings locais (`multi_valor_columns`), nomes amigáveis no *Explorar Dados* e testes automatizados (mantendo `FORMATO = 2`). Origem: `Adito/docs/discovery/novas-views-analiticas.md` e `Adito/docs/requirements/novas-views-analiticas.md`.
- **Stories**: US-SQLITE-06 e US-SQLITE-07.

### EPIC-22: Aba Início — Painel Institucional de Pesquisa e Produção e Extensão e Comunidade sem Token de API
Integração nativa e 100% offline das principais informações de **Pesquisa e Produção** e **Extensão e Comunidade** do **IFES Campus Serra** diretamente sobre as 8 views fato do `dados.db` local (teto temporal `<= 2026`) — sem exigir chave de API de IA —, criando a nova aba **`Início`** (`/inicio`) como tela padrão do aplicativo (`/` e `/dashboard` → `/inicio`, preservando `Meu painel`), organizada em 3 sub-abas (**Visão Geral · Pesquisa e Produção · Extensão e Comunidade**), com gráficos no padrão do Chat (`ChatResultChart` + seletor de 5 formatos), identidade de cores oficial do Adito, diretórios pesquisáveis/paginados (incluindo link público Lattes de 16 dígitos numéricos, fomento externo, pendências de relatório e ações sem participação), exportação CSV/Excel (`.xlsx`) reutilizando `exportarTabela`, novos métodos RPC `inicio.*` somente-leitura, auto-reload via `dadosReloadSeq` e ponte contextual com o Chat (com envio automático ao clicar nas perguntas sugeridas quando há IA configurada). Origem: `Adito/docs/discovery/inicio-pesquisa-extensao.md` e `Adito/docs/requirements/inicio-pesquisa-extensao.md`.
- **Stories**: US-INICIO-01 a US-INICIO-04.

### EPIC-23: Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito
Reestruturação incremental da precisão semântica e de SQL do `bi_agent` em 6 vertical slices (Etapas 1, 2A, 2B, 3, 4 e 5, precedidos pela Etapa 0 de baseline com 13 perguntas reais): limpeza das views analíticas (`04_fatos_views.sql`, `FORMATO = 3`, embeddings no `make db`), arquitetura de `rules/core.md` + 8 `rules/<view>.md` + `semantic_dictionary.json` + auditoria de contradições, isolamento em commit próprio do `mapper.json` leve com inversão do grafo (Opção B pura: `value_resolver → context_selector [LLM curto] → query_extractor → sql_generator`), busca local de pessoas por `id_pessoa` unificado com detecção de homônimos, atualização do `eval_dataset.json` com prova comparativa e melhorias na síntese da resposta final (`answer_from_rows`, caveats, diagnóstico determinístico de `0` linhas e propagação de erros de API). Origem: `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` e `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.
- **Stories**: US-BI-01 a US-BI-06.

### EPIC-24: Refinamento Visual da Aba Início e Indicadores de Maturidade dos Provedores de IA
Simplificação visual e técnica da aba **`Início`** nas 3 sub-abas (4 KPI cards por sub-aba — incluindo **Grupos certificados** —, remoção dos 2 atalhos grandes e das tabelas `InicioEntityTable` com descontinuação do RPC `inicio.lista` e de KPIs/consultas não exibidos, gráficos sem mistura de escalas com `publico_atendido` anual na Visão Geral, tratamento de anos sem registro via `anos_minimos` nos KPIs e `null`/"Sem registro" nos gráficos, e chamada **"Perguntar no Chat"** abrindo nova conversa), além da exibição de tags de maturidade **`Beta`** (`Gemini`, `Mistral AI`, listados primeiro) e **`Alpha`** (demais provedores) com aviso informativo na tela de **Configurações → Provedor de IA** (alinhado entre Python, Rust e Vue). Origem: `Adito/docs/discovery/refinar-aba-inicio.md` e `Adito/docs/requirements/refinar-aba-inicio.md`.
- **Stories**: US-INICIO-05.

### EPIC-25: Portal Início em 2 Níveis — Catálogos e Perfis Offline de Pesquisa e Extensão
Evolução da aba **`Início`** (`/inicio`) para um portal completo de descoberta acadêmica e institucional 100% offline sobre as 8 views do `dados.db` (Campus Serra, teto `<= 2026`, sem token de IA e sem alterar o ETL), com navegação em **2 níveis** (**`Visão Geral`** como abertura padrão em `/inicio`, **`Pesquisa e Produção`** com 8 sub-abas e **`Extensão e Comunidade`** com 7 sub-abas), filtros minimalistas, **13 catálogos filtráveis/paginados** padronizados com 4 KPI cards + gráficos trocáveis + busca local no diretório, e **10 páginas de detalhe/perfil interligadas** (incluindo Pesquisador com coautores e Lattes, Estudante, Grupo CNPq, Projeto, Bolsa com transparência de estimativa, Produção com DOI, Área de Pesquisa, Ação de Extensão, Extensionista e Tema de Extensão) sobre `rpc/inicio_portal.py`, `rpc/inicio_extensao_portal.py` (`inicio.catalogo` e `inicio.detalhe`) e `src/modules/inicio/`. Origem: `Adito/docs/discovery/portal-inicio-horizon.md`, `Adito/docs/requirements/portal-inicio-horizon.md`, `Adito/docs/discovery/portal-inicio-extensao-2niveis.md` e `Adito/docs/requirements/portal-inicio-extensao-2niveis.md`.
- **Stories**: US-INICIO-06 a US-INICIO-11.

---

## User Stories Priorizadas

### 🗂️ EPIC-07 — ETL do Adito (aprovado em 10/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-ETL-01](stories/US-ETL-01_base-etl-acoes-src.md) | Base do `etl/` e extrator de ações do SRC | EPIC-07 | 3 | 🔴 Alta (slice 1) | — | FR01, FR07–09, BR06, NFR03, NFR05 | 🔍 Review |
| [US-ETL-02](stories/US-ETL-02_participacoes-src-sem-pii.md) | Participações do SRC sem CPF nem e-mail | EPIC-07 | 5 | 🔴 Alta (slice 1) | 01 | FR02, FR03, BR01, NFR02, NFR04, NFR06 | 🔄 In Progress |
| [US-ETL-03](stories/US-ETL-03_extrator-sigpesq.md) | Extrator do SigPesq | EPIC-07 | 5 | 🟠 Alta (slice 2) | 01 | FR04, BR01, A01, A04 | 🔄 In Progress |
| [US-ETL-06](stories/US-ETL-06_cruzamento-pessoas-por-nome.md) | Cruzamento de pessoas por nome normalizado | EPIC-07 | 5 | 🟠 Alta (slice 2) | 02 + 1 fonte | FR10, FR11, FR13, BR02, BR03, BR05, NFR06 | 🔍 Review |
| [US-ETL-04](stories/US-ETL-04_extrator-cnpq-dgp.md) | Extrator do CNPq/DGP | EPIC-07 | 3 | 🟡 Média | 03 | FR05, BR04 | Backlog |
| [US-ETL-05](stories/US-ETL-05_extrator-lattes.md) | Extrator do Lattes | EPIC-07 | 5 | 🟡 Média | 01 | FR06, A02, A05 | Backlog |
| [US-ETL-07](stories/US-ETL-07_ligacoes-grupo-orientacao.md) | Ligações de grupo e de orientação | EPIC-07 | 3 | 🟡 Média | 03, 04, 05, 06 | FR12 | Backlog |

> 10/11/2026: o usuário pediu para implementar os slices 1 e 2 direto, sem sprint planning ("sem esse trem de sprint"). Status por story na própria story.
>
> Total: 34 pts. Primeiro vertical slice: US-ETL-01 + US-ETL-02 (SRC completo até o bruto, 8 pts). Segundo: US-ETL-03 + US-ETL-06 (primeiro cruzamento SRC ↔ SigPesq, 10 pts). Terceiro: US-ETL-08 (ponte PostgreSQL `unificado` → JSON para as 6 views de fatos, 5 pts — posteriormente substituída pelo EPIC-08). Todas Nível ScrumAIDev 1, sem Spec nem Contract governados.

---

### 🗂️ EPIC-08 — Migração para 100% SQLite (dados.db) (Concluído em 18/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-SQLITE-01](stories/US-SQLITE-01_ddl-sqlite-tabelas-core-fatos-v2.md) | Modelagem DDL em SQLite (42 Tabelas Base 3FN e 6 Fatos v2.0) | EPIC-08 | 5 | 🔴 Alta (slice 1) | — | FR01, FR02, FR04–FR10, BR01–BR08 | ✅ Concluída |
| [US-SQLITE-02](stories/US-SQLITE-02_pipeline-carga-python-materializacao-fatos.md) | Pipeline de Carga Direta em Python/SQLite (`popular_banco.py`) e Validações | EPIC-08 | 5 | 🔴 Alta (slice 1) | US-SQLITE-01 | FR03, FR11, FR12, NFR01, NFR04, NFR07 | ✅ Concluída |
| [US-SQLITE-03](stories/US-SQLITE-03_backend-nucleo-datastore-sqlite-authorizer.md) | Adaptação do Backend Núcleo para SQLite (Datastore RO, Authorizer, LIKE, sqlglot) | EPIC-08 | 5 | 🟠 Alta (slice 2) | US-SQLITE-02 | FR13–FR18, NFR02, NFR03 | ✅ Concluída |
| [US-SQLITE-04](stories/US-SQLITE-04_descomissionamento-legados-testes-specs.md) | Descomissionamento de Legados, Atualização de Testes e Especificações | EPIC-08 | 3 | 🟡 Média (slice 2) | US-SQLITE-02, 03 | FR19, NFR05, NFR06 | ✅ Concluída |

> Total EPIC-08: 18 pts (100% Concluído em 18/11/2026).  
> - **Vertical Slice 1 (10 pts):** `US-SQLITE-01` + `US-SQLITE-02` (Geração e validação do banco `dados.db` 100% funcional em SQLite). Concluído.  
> - **Vertical Slice 2 (8 pts):** `US-SQLITE-03` + `US-SQLITE-04` (Integração segura com backend núcleo, agente de BI resiliente e expurgo de legados). Concluído.  

---

### 🗂️ EPIC-09 — Produtividade de Desenvolvimento & Automação Local (DevEx) (atualizado em 20/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-DEVEX-01](stories/US-DEVEX-01_automacao-comandos-makefile-unico.md) | Automação de Comandos do Desenvolvedor via Makefile Único | EPIC-09 | 3 | 🔴 Alta | — | FR01–FR09, BR01–BR04, NFR01–NFR03 | ✅ Concluída |
| [US-DEVEX-02](stories/US-DEVEX-02_geracao-automatica-lattes-csv.md) | Geração automática e segura de `entradas/lattes.csv` no `make etl-lattes` (Issue #83) | EPIC-09 | 2 | 🔴 Alta (slice 2) | — | FR01, FR02, FR09, BR01–BR03, NFR01, NFR04–NFR05, A01 | ✅ Concluída |
| [US-DEVEX-03](stories/US-DEVEX-03_guarda-cargo-e-checagens-modulares.md) | Guarda de Rust (`cargo`) e validações modulares de pré-requisitos (Issue #84) | EPIC-09 | 2 | 🔴 Alta (slice 2) | — | FR03, FR04, FR09, BR04, NFR01–NFR02, NFR04–NFR05 | ✅ Concluída |
| [US-DEVEX-04](stories/US-DEVEX-04_compatibilidade-snap-e-wayland-desktop.md) | Compatibilidade de `rodar_desktop.sh` com VS Code Snap e GNOME Wayland (Issue #87) | EPIC-09 | 2 | 🔴 Alta (slice 2) | US-DEVEX-03 | FR05, FR09, BR05, NFR01–NFR02, NFR05, A04 | ✅ Concluída |
| [US-DEVEX-05](stories/US-DEVEX-05_fluxo-all-guarda-brutos-e-check-etl-env.md) | Fluxo condicional em `make all`, guarda de `brutos/`, aviso de `.env` e `check-etl-env` granular (Issue #88) | EPIC-09 | 3 | 🟠 Alta (slice 3) | US-DEVEX-02, US-DEVEX-03 | FR06–FR09, BR01–BR03, BR06, NFR01–NFR05, A02–A03 | ✅ Concluída |

> Total EPIC-09: 12 pts (100% Concluído em 20/11/2026 — Issues #83, #84, #87 e #88).  
> - **Vertical Slice 1 (3 pts):** `US-DEVEX-01` (Makefile raiz, testes operacionais e README). Concluído.  
> - **Vertical Slice 2 (6 pts):** `US-DEVEX-02` + `US-DEVEX-03` + `US-DEVEX-04` (desbloqueio de `etl-lattes` e inicialização do desktop `rodar_desktop.sh`). Concluído.  
> - **Vertical Slice 3 (3 pts):** `US-DEVEX-05` (fluxo condicional `make all`, guarda de `brutos/`, aviso no `setup-etl` e `check-etl-env` granular). Concluído.

---

### 🗂️ EPIC-10 — Garantia de Qualidade: Testes Automatizados, Performance e Avaliação da IA (aprovado em 19/11/2026 — Issue #71)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-QA-01](stories/US-QA-01_testes-unitarios-frontend-vitest.md) | Testes Unitários de Frontend Vue (Vitest + Vue Test Utils) | EPIC-10 | 3 | 🔴 Alta (slice 1) | — | FR01, FR11, BR03, BR04, BR06, NFR01–NFR03 | ✅ Concluída |
| [US-QA-03](stories/US-QA-03_benchmark-performance-nucleo-local.md) | Benchmark de Performance e Latência do Núcleo Local (`dados.db`) | EPIC-10 | 3 | 🔴 Alta (slice 1) | — | FR04–FR06, FR11, BR04, NFR02–NFR04, A01 | ✅ Concluída |
| [US-QA-02](stories/US-QA-02_testes-e2e-hibridos-playwright.md) | Testes E2E Híbridos de Frontend com Playwright (Mock IPC + Live Bridge) | EPIC-10 | 5 | 🟠 Alta (slice 2) | US-QA-01 | FR02, FR03, FR11, BR03, BR06, NFR01–NFR03, A03–A04 | ✅ Concluída |
| [US-QA-04](stories/US-QA-04_avaliacao-acuracia-ia-llm-judge.md) | Avaliação Híbrida de Acurácia da IA & Consolidação Issue #71 | EPIC-10 | 5 | 🟠 Alta (slice 2) | US-QA-02, US-QA-03 | FR07–FR12, BR01–BR05, NFR03–NFR05, A01–A02 | ✅ Concluída |

> Total EPIC-10: 16 pts (100% Concluído em 19/11/2026).  
> - **Vertical Slice 1 (6 pts):** `US-QA-01` + `US-QA-03` (Testes unitários Vitest no frontend + Benchmark determinístico de performance do backend sobre `dados.db`). Concluído.  
> - **Vertical Slice 2 (10 pts):** `US-QA-02` + `US-QA-04` (Playwright E2E híbrido + Avaliação híbrida de acurácia com LLM Judge + Docs e evidências da Issue #71). Concluído.

---

### 🗂️ EPIC-11 — Suporte Multi-Provedor de IA (BYOK) (Concluído em 24/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-LLM-01](stories/US-LLM-01_catalogo-provedores-fabrica-validacao-rpc.md) | Catálogo de provedores, fábrica multi-provedor e validação RPC | EPIC-11 | 5 | 🔴 Alta (slice 1) | — | FR01, FR02, FR04, FR07, FR09, FR10, BR01, BR02, BR06, NFR01, NFR03–NFR06, A01, A02, A04 | ✅ Concluída |
| [US-LLM-02](stories/US-LLM-02_embeddings-hibridos-protecao-dimensao-fallback.md) | Embeddings híbridos, proteção de dimensão vetorial e fallback textual automático | EPIC-11 | 5 | 🔴 Alta (slice 1) | US-LLM-01 | FR05, FR07, FR08, BR04, BR05, NFR04, NFR05, A02 | ✅ Concluída |
| [US-LLM-03](stories/US-LLM-03_cofre-so-por-provedor-retrocompatibilidade-pyinstaller.md) | Cofre do SO por provedor, persistência local, retrocompatibilidade v0.1.0 e PyInstaller | EPIC-11 | 5 | 🟠 Alta (slice 2) | US-LLM-01 | FR03, FR10, BR01–BR03, BR06, NFR02, NFR05, A03 | ✅ Concluída |
| [US-LLM-04](stories/US-LLM-04_configuracoes-multi-provedor-avisos-base-testes-ui.md) | Tela de Configurações multi-provedor, avisos na Base de conhecimento e testes Frontend/E2E | EPIC-11 | 5 | 🟠 Alta (slice 2) | US-LLM-01, US-LLM-02, US-LLM-03 | FR06–FR08, FR10, BR02–BR04, BR06, NFR05 | ✅ Concluída |

> Total EPIC-11: 20 pts (100% Concluído em 24/11/2026 na branch `feat/multi-provedor-llm`).  
> - **Vertical Slice 1 (10 pts):** `US-LLM-01` + `US-LLM-02` (Núcleo multi-provedor com `langchain-openai`, validação RPC, contrato executável, embeddings híbridos, proteção de dimensão e fallback textual). Concluído.  
> - **Vertical Slice 2 (10 pts):** `US-LLM-03` + `US-LLM-04` (Cofre do SO por provedor no Tauri, retrocompatibilidade v0.1.0, empacotamento PyInstaller, tela Configurações multi-provedor, avisos na Base de conhecimento e testes Rust + Vitest + Playwright mock). Concluído.

---

### 🗂️ EPIC-12 — Cancelamento de Prompts e Streaming em Segundo Plano no Chat (Concluído em 25/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-CHAT-01](stories/US-CHAT-01_cancelamento-cooperativo-nucleo-e-ipc.md) | Cancelamento cooperativo no núcleo Python (`BIAgent` + checkpointer) e filtro pós-abort em `core.ts` | EPIC-12 | 3 | 🔴 Alta (slice 1) | — | FR04, FR08, BR01, BR04, BR05, NFR03, NFR04, A01, A02 | ✅ Concluída |
| [US-CHAT-02](stories/US-CHAT-02_ux-parar-segundo-plano-conversas-e-testes-e2e.md) | UX de "Parar" / `Esc`, segundo plano por conversa/rota e testes Frontend/E2E | EPIC-12 | 5 | 🔴 Alta (slice 2) | US-CHAT-01 | FR01–FR03, FR05–FR07, FR09, BR01–BR03, NFR01–NFR03, NFR05, A03 | ✅ Concluída |

> Total EPIC-12: 8 pts (100% Concluído em 25/11/2026 na branch `feat/abortar-prompt-chat`, Nível ScrumAIDev 1).  
> - **Vertical Slice 1 (3 pts):** `US-CHAT-01` (filtro pós-abort no `Channel` em `core.ts` + `cancel_event` cooperativo no `BIAgent` + integridade do checkpointer). Concluído.  
> - **Vertical Slice 2 (5 pts):** `US-CHAT-02` (estado compartilhado por conversa/rota, botão "Parar" + `Esc`, aviso discreto *"Resposta interrompida"*, indicador na sidebar, `tauriMock.ts`, Vitest e Playwright E2E). Concluído.

---

### 🗂️ EPIC-13 — Atualização Automática (Opt-in) e Auto-Reload de Telas (Aprovado em 25/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-UPD-01](stories/US-UPD-01_motor-auto-update-optin-configuracoes-adr.md) | Motor de auto-update opt-in, proteção de chat ativo, Configurações e adenda ADR-0006 | EPIC-13 | 5 | 🔴 Alta (slice 1) | — | FR01–FR06, FR08, FR09 (unit), BR01–BR06, NFR01–NFR04, A01–A03 | 🔍 Review |
| [US-UPD-02](stories/US-UPD-02_banner-auto-reload-telas-toast-e2e.md) | Banner de reinício, auto-reload reativo nas telas abertas, toast e testes E2E Playwright | EPIC-13 | 3 | 🔴 Alta (slice 2) | US-UPD-01 | FR04 (UI), FR07, FR09 (unit + E2E), BR03, NFR02, NFR04, NFR05 | 🔍 Review |

> Total EPIC-13: 8 pts (Nível ScrumAIDev 1, branch `feat/auto-update-reload`).  
> - **Vertical Slice 1 (5 pts):** `US-UPD-01` (separação `download()`/`install()`, preferência opt-in em Configurações, monitoramento 30 min / foco 15 min, proteção `useChatApi().isLoading`, contagem 10s, prioridade app > dados, backoff, `dadosReloadSeq`, adenda `ADR-0006` e Vitest).  
> - **Vertical Slice 2 (3 pts):** `US-UPD-02` (banner discreto de reinício + toast no `MainLayout.vue`, auto-reload reativo nas 4 telas abertas sem retrain automático e Playwright E2E em `atualizacoes.spec.ts`).

---

### 🗂️ EPIC-14 — Relatórios a partir das respostas do chat (Aprovado em 25/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-REL-01](stories/US-REL-01_gerar-e-ver-relatorio-no-chat.md) | Gerar e ver o relatório no chat | EPIC-14 | 8 | 🔴 Alta (slice 1) | — | FR01, FR02 (sem título de seção editável), FR04–FR10, BR01–BR08, NFR01 (chat), NFR05–NFR07 | 🔍 Review |
| [US-REL-03](stories/US-REL-03_spike-pdf-impressao-tauri.md) | Spike: PDF pela impressão do Tauri | EPIC-14 | 2 | 🔴 Alta (slice 1, em paralelo) | — | NFR02–NFR04 (insumo para FR12–FR18) | 🔍 Review |
| [US-REL-02](stories/US-REL-02_organizar-secoes-e-copiar-relatorio.md) | Organizar as seções e copiar o relatório | EPIC-14 | 3 | 🔴 Alta (slice 2) | US-REL-01 | FR02 (título de seção editável), FR03, FR11, BR04, BR06, NFR06, NFR07 | 🔍 Review |
| [US-REL-04](stories/US-REL-04_exportar-relatorio-pdf.md) | Exportar o relatório em PDF com acabamento | EPIC-14 | 5 | 🔴 Alta (slice 3) | US-REL-01, US-REL-03 | FR12–FR18, BR03, BR09, BR10, NFR01 (PDF), NFR02–NFR04, NFR07 | 🔍 Review |

> Total EPIC-14: 18 pts (Nível ScrumAIDev 1, branch `feat/relatorios-chat`).
> 25/11/2026: o usuário pediu para implementar o épico inteiro direto, sem sprint planning. Spike do PDF: `docs/resultados/spike-pdf-relatorio-2026-11-25.md` (Chromium verificado; WebKitGTK e janela de impressão do Windows a conferir no app).
> - **Vertical Slice 1 (10 pts):** `US-REL-01` (botão "Mais", formulário, relatório como mensagem da conversa com números atuais, componentes de gráfico/cartão/tabela compartilhados) com `US-REL-03` em paralelo (spike da impressão no Windows e no Linux).
> - **Vertical Slice 2 (3 pts):** `US-REL-02` (ordem e títulos das seções, "Copiar" em Markdown).
> - **Vertical Slice 3 (5 pts):** `US-REL-04` (PDF com visual de documento formal: abertura, tabelas, figuras e quadros numerados com a fonte e apêndice com o SQL), pelo caminho decidido no spike.

---

### 🗂️ EPIC-15 — Exportação de Dados do Chat para CSV e Excel (`.xlsx`) (Aprovado em 26/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-EXP-01](stories/US-EXP-01_gerador-csv-xlsx-comando-rust-exportacao.md) | Gerador CSV/OOXML `.xlsx` (TS puro), comando Rust `exportar_arquivo` e testes unitários | EPIC-15 | 5 | 🔴 Alta (slice 1) | — | FR03–FR07 (núcleo/API), FR08 (Rust + unit), BR01, BR03–BR06, NFR01, NFR03, NFR04, A01–A03 | 🔍 Review |
| [US-EXP-02](stories/US-EXP-02_ui-exportar-chat-toast-testes-e2e.md) | Botão dropdown "Exportar" no Chat, toast de feedback e testes Vitest + Playwright E2E | EPIC-15 | 3 | 🔴 Alta (slice 2) | US-EXP-01 | FR01–FR03, FR07 (UI/toast), FR08 (component + E2E), BR01, BR02, NFR02, NFR05 | 🔍 Review |

> Total EPIC-15: 8 pts (Nível ScrumAIDev 1, branch `feat/exportar-dados-csv-excel`).  
> - **Vertical Slice 1 (5 pts):** `US-EXP-01` (gerador CSV PT-BR + OOXML `.xlsx` em TS puro sem dependências npm/Python, comando Rust `exportar_arquivo` com diálogo nativo "Salvar como..." via `tauri-plugin-dialog = "2"` + fallback navegador, testes Rust e Vitest).  
> - **Vertical Slice 2 (3 pts):** `US-EXP-02` (botão dropdown acessível **"Exportar"** teleportado no Chat, toast de confirmação/erro com cancelamento silencioso e testes Vitest + Playwright E2E).

---

### 🗂️ EPIC-16 — Refatoração de Carga ETL e das 6 Views Analíticas (Aprovado em 28/11/2026 — Issue #138)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-ETL-09](stories/US-ETL-09_deduplicacao-orientacao-e-cruzar-automatico.md) | Deduplicação de orientações na carga e `etl-cruzar` automático no `make db` | EPIC-16 | 3 | 🔴 Alta (slice 1) | — | FR01, FR02, FR08, NFR02, NFR03, A02, KD01 | 🔍 Review |
| [US-SQLITE-05](stories/US-SQLITE-05_refatoracao-seis-views-analiticas-e-consistencia.md) | Refatoração das 6 views analíticas e consistência de contexto, validador e testes | EPIC-16 | 5 | 🔴 Alta (slice 2) | — | FR03–FR08, BR01–BR05, NFR01, NFR03, NFR04, A01, KD02, KD03 | 🔍 Review |

> Total EPIC-16: 8 pts (branch `refactor/138-etl-views-analiticas`, Discovery: `docs/discovery/refatoracao-etl-views-analiticas.md`, Requirements: `docs/requirements/refatoracao-etl-views-analiticas.md`).  
> - **Vertical Slice 1 (3 pts):** `US-ETL-09` (deduplicação de `orientacao` por `id_origem` preservando estado mutável mais recente em `popular_banco.py` + `etl-cruzar` automático no `make db` quando `brutos/` for mais novo que `pessoas.json`).  
> - **Vertical Slice 2 (5 pts):** `US-SQLITE-05` (limpeza de colunas redundantes, `flag_*`, IDs estruturais + `id_pessoa_<papel>`, novos atributos, política única de nulos, `FORMATO = 2` em `dados.rs`/`lib.rs` e atualização de consistência em `views.json`, `rules.md`, `examples.json`, `eval_dataset.json`, `sql_validator.py`, `dashboard.py`, spec e `core/tests.py`).

---

### 🗂️ EPIC-17 — Embeddings locais no `dados.db` e respostas mais estáveis (Em revisão no PR #141 desde 29/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-EMB-01](stories/US-EMB-01_modelo-local-e-vetores-no-dados-db.md) | Modelo de embedding local e vetores dos valores dentro do dados.db | EPIC-17 | 5 | 🔴 Alta (slice 1) | — | ADR-0009 (decisões 1 a 4) | 👀 Em revisão (PR #141) |
| [US-EMB-02](stories/US-EMB-02_exemplos-e-base-de-conhecimento-sem-api.md) | Exemplos e Base de conhecimento sem embeddings por API | EPIC-17 | 3 | 🔴 Alta (slice 1) | US-EMB-01 | ADR-0009 (decisão 5) | 👀 Em revisão (PR #141) |
| [US-EMB-03](stories/US-EMB-03_valores-da-pergunta-sem-llm-e-pergunta-original.md) | Valores da pergunta achados sem LLM, sinônimos do contexto e pergunta original até o SQL | EPIC-17 | 5 | 🔴 Alta (slice 2) | US-EMB-01 | ADR-0009 (decisão 6) | 👀 Em revisão (PR #141) |
| [US-EMB-04](stories/US-EMB-04_validador-recusa-valor-inexistente.md) | Validador recusa filtro com valor que não existe no dados.db | EPIC-17 | 2 | 🟠 Alta (slice 2) | US-EMB-01 | ADR-0009 (decisão 7) | 👀 Em revisão (PR #141) |
| [US-EMB-05](stories/US-EMB-05_comparar-modelos-e-calibrar-limites.md) | Comparar modelos de embedding e calibrar os limites de similaridade sem LLM | EPIC-17 | 2 | 🟠 Alta (slice 3) | US-EMB-01, US-EMB-03 | ADR-0009 (riscos) | 🚧 Em andamento |

> Total EPIC-17: 17 pts (Nível ScrumAIDev 1, branch `feat/embeddings-locais` no fork, uma branch com um commit por tarefa).  
> - **Vertical Slice 1 (8 pts):** `US-EMB-01` e `US-EMB-02` (modelo local, vetores gerados na publicação, Base de conhecimento sem API).  
> - **Vertical Slice 2 (7 pts):** `US-EMB-03` e `US-EMB-04` (resolvedor determinístico, sinônimos, pergunta original e conferência de valores no validador).  
> - **Vertical Slice 3 (2 pts):** `US-EMB-05` (comparação de modelos e calibração no `dados.db` real).

---

### 🗂️ EPIC-18 — Padronização de Dropdowns, Cancelamento Seguro e Unificação de Configurações (Atualizado em 29/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-ADM-01](stories/US-ADM-01_componente-appselect-padronizacao-dropdowns.md) | Componente `AppSelect` no padrão visual do Adito e substituição dos `<select>` nativos | EPIC-18 | 5 | 🔴 Alta (slice 1) | — | FR01–FR04, BR05, NFR01, NFR02, NFR04 | 🔍 Review |
| [US-ADM-02](stories/US-ADM-02_cancelamento-cooperativo-backend-indexacao.md) | Cancelamento cooperativo real no núcleo Python (`$cancel`) para indexação de contextos | EPIC-18 | 3 | 🔴 Alta (slice 2) | — | FR09, BR01, BR03, BR04, NFR01, NFR03, NFR04 | 🔍 Review |
| [US-ADM-03](stories/US-ADM-03_confirmacao-cancelamento-guarda-rota-admin.md) | Confirmação prévia, botão Cancelar com confirmação e guarda de rota em Contextos de dados | EPIC-18 | 3 | 🔴 Alta (slice 2) | US-ADM-02 | FR05–FR08, FR10, BR02, NFR01, NFR03, NFR04, A01–A03 | 🔍 Review |
| [US-ADM-04](stories/US-ADM-04_remocao-rpcs-trainings-simplificacao-system-status.md) | Remoção dos RPCs `admin.trainings.*` e simplificação de `admin.system_status` no núcleo Python | EPIC-18 | 3 | 🔴 Alta (slice 3) | — | FR09, FR10, BR01, NFR01, NFR04, A01 | 🔍 Review |
| [US-ADM-05](stories/US-ADM-05_unificacao-configuracoes-administracao-quatro-abas.md) | Unificação de Configurações e Administração em `/configuracoes` (4 abas), remoção da UI de Base de Conhecimento e nova aba Sistema | EPIC-18 | 5 | 🔴 Alta (slice 3) | US-ADM-04 | FR01–FR08, FR11, BR02–BR04, NFR01–NFR04, A02–A03 | 🔍 Review |

> Total EPIC-18: 19 pts (Nível ScrumAIDev 1, branch `feat/administracao-adito`).  
> - **Vertical Slice 1 (5 pts):** `US-ADM-01` (`AppSelect.vue` no padrão visual/cores do `ProviderSelect.vue`, `Teleport` com flip dinâmico, teclado/ARIA, substituição dos `<select>` nativos e testes Vitest).  
> - **Vertical Slice 2 (6 pts):** `US-ADM-02` + `US-ADM-03` (cancelamento cooperativo via `$cancel`/`threading.Event` em `admin.bootstrap` e `index_contexto` com integridade do `app.db`, proteção de concorrência 409, confirmação prévia, botão Cancelar com `ConfirmModal` e `onBeforeRouteLeave`).  
> - **Vertical Slice 3 (8 pts):** `US-ADM-04` + `US-ADM-05` (remoção dos RPCs `admin.trainings.*` e da UI de Base de Conhecimento, unificação em `/configuracoes` com 4 abas e deep-link `?aba=...`, redirect `/admin`, e aba *Sistema* enxuta com versão real via Tauri `getVersion()` e estado real da IA).

---

### 🗂️ EPIC-19 — Explorar dados (Em revisão no PR #144 desde 29/11/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-EXPL-01](stories/US-EXPL-01_explorar-dados-abas-sql.md) | Explorar dados redesenhado, com abas de consulta SQL | EPIC-19 | 8 | 🔴 Alta | — | Issue #134 | 👀 Em revisão (PR #144) |

> Total EPIC-19: 8 pts (Nível ScrumAIDev 1, branch `feat/explorar-dados-sql` no fork).

---

### 🗂️ EPIC-20 — Correção do Extrator Lattes via Nova API Pública do CNPq (Aprovado em 30/11/2026 — Issue #143)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-ETL-10](stories/US-ETL-10_cliente-httpx-mapeador-api-lattes.md) | Cliente `httpx` da nova API pública do CNPq e mapeador JSON/XML para `brutos/lattes/<id16>.json` | EPIC-20 | 5 | 🔴 Alta (slice 1) | — | FR02–FR04, FR07 (unit), BR01–BR05, NFR01, NFR03, NFR04, A01, A02, KD01–KD03 | 🔍 Review |
| [US-ETL-11](stories/US-ETL-11_orquestracao-resiliente-extrator-lattes-validacao-e2e.md) | Orquestração resiliente de `adito-etl lattes` sem `scriptLattes`/Playwright, gravação atômica e validação ponta a ponta no `dados.db` | EPIC-20 | 3 | 🔴 Alta (slice 2) | US-ETL-10 | FR01, FR05–FR07, BR01, BR02, NFR02, NFR05, A03, KD04, KD05 | 🔍 Review |

> Total EPIC-20: 8 pts (Nível ScrumAIDev 1, branch `feat/extrator-lattes`, Issue #143).  
> - **Vertical Slice 1 (5 pts):** `US-ETL-10` (cliente `httpx` da nova API pública do CNPq + mapeador puro JSON/XML para `brutos/lattes/<id16>.json` + LGPD/PII + testes offline via `httpx.MockTransport`).  
> - **Vertical Slice 2 (3 pts):** `US-ETL-11` (orquestração resiliente com backoff/retries, falha isolada por currículo, gravação atômica, remoção de `scriptLattes` do download mantendo `lattes = []` e `lattes-converter`, testes de resiliência e validação ponta a ponta real no `dados.db`).

---

### 🗂️ EPIC-21 — Novas Views Analíticas e Ajustes de Consistência no `dados.db` (Issue #139)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-SQLITE-06](stories/US-SQLITE-06_novas-views-equipe-curriculo-e-ajustes-consistencia.md) | Criação das views de Equipe de Execução e Currículo de Pesquisador, ajustes em views existentes e validação no ETL | EPIC-21 | 5 | 🔴 Alta (slice 1) | — | FR01–FR04, FR07, BR01–BR05, NFR01, NFR03, NFR04 | 🔍 Review |
| [US-SQLITE-07](stories/US-SQLITE-07_contexto-ia-embeddings-explorar-dados-oito-views.md) | Integração das 8 views no contexto de IA, embeddings locais, Explorar Dados e validação ponta a ponta | EPIC-21 | 3 | 🔴 Alta (slice 2) | US-SQLITE-06 | FR05, FR06, FR08, BR06, NFR01–NFR04, A01–A03 | 🔍 Review |

> Total EPIC-21: 8 pts (Nível ScrumAIDev 2, branch `feat/139-novas-views-analiticas`, Discovery: `Adito/docs/discovery/novas-views-analiticas.md`, Requirements: `Adito/docs/requirements/novas-views-analiticas.md`).  
> - **Vertical Slice 1 (5 pts):** `US-SQLITE-06` (`04_fatos_views.sql` com 8 views / 171 colunas líquidas, `popular_banco.py` / `validar_sanidade_banco`, `especificacao_resolucoes_fatos_v2.md` e `test_datastore_sqlite.py`).  
> - **Vertical Slice 2 (3 pts):** `US-SQLITE-07` (`views.json` com `multi_valor_columns`, `rules.md` mínimo consistente + URL dinâmica Lattes, `examples.json` com top-16 cobrindo as 8 views, embeddings locais na cópia `Adito/app/data/dados.db`, `friendlyNames` em `ExplorarDadosView.vue` e suíte completa de testes).

---

### 🗂️ EPIC-22 — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API (Aprovado em 07/12/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-INICIO-01](stories/US-INICIO-01_rpc-inicio-8-views-dados-db.md) | Camada RPC `inicio.*` somente-leitura sobre as 8 views do `dados.db` e testes de domínio | EPIC-22 | 5 | 🔴 Alta (slice 1) | — | FR04, FR06–FR08, FR11, BR01–BR08, NFR01, NFR04, NFR06 | 🔍 Review |
| [US-INICIO-02](stories/US-INICIO-02_aba-inicio-visao-geral-filtros-chat.md) | Nova aba `Início` como tela padrão (`/ → /inicio`), `Visão Geral`, filtros globais e ponte com o Chat | EPIC-22 | 5 | 🔴 Alta (slice 1) | US-INICIO-01 | FR01–FR06, FR10, NFR02, NFR03, NFR05, NFR06 | 🔍 Review |
| [US-INICIO-03](stories/US-INICIO-03_subaba-pesquisa-horizon-exportacao.md) | Sub-aba `Pesquisa` (Horizon): KPIs, gráficos, busca local e exportação CSV/Excel | EPIC-22 | 5 | 🔴 Alta (slice 2) | US-INICIO-01, US-INICIO-02 | FR04, FR07, FR09, FR10, BR01–BR04, BR06–BR08, NFR02, NFR03, NFR05 | 🔍 Review |
| [US-INICIO-04](stories/US-INICIO-04_subaba-extensao-src-testes-e2e.md) | Sub-aba `Extensão` (SRC) + suíte completa de testes unitários e E2E (`Vitest` + `Playwright`) | EPIC-22 | 5 | 🔴 Alta (slice 2) | US-INICIO-01, US-INICIO-02, US-INICIO-03 | FR04, FR08–FR10, BR02, BR04–BR07, NFR02, NFR03, NFR05 | 🔍 Review |

> Total EPIC-22: 20 pts (Nível ScrumAIDev 1, branch `feat/integrar-ifes-serra-lab`, Discovery: `Adito/docs/discovery/inicio-pesquisa-extensao.md`, Requirements: `Adito/docs/requirements/inicio-pesquisa-extensao.md`).  
> - **Vertical Slice 1 (10 pts):** `US-INICIO-01` + `US-INICIO-02` (camada RPC `inicio.*` somente-leitura sobre as 8 views limitada ao Campus Serra e `<= 2026` com `core/test_inicio_rpc.py` + nova tela padrão `/inicio` com **Visão Geral**, auto-reload e ponte com o Chat com envio automático de sugestões sem exigir token de API).  
> - **Vertical Slice 2 (10 pts):** `US-INICIO-03` + `US-INICIO-04` (sub-abas completas **Pesquisa e Produção** e **Extensão e Comunidade** com gráficos `ChatResultChart` + seletor de 5 tipos, `InicioEntityTable` com busca local/paginação/exportação CSV e Excel `.xlsx`, link público Lattes, pendências de relatório e suíte Vitest + Playwright E2E 100% verde).

---

### 🗂️ EPIC-23 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito (Aprovado em 08/12/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-BI-01](stories/US-BI-01_views-formato-3-embeddings-make-db.md) | Limpeza das views analíticas, bump `FORMATO = 3`, `views.json` e embeddings no `make db` *(Etapa 1)* | EPIC-23 | 3 | 🔴 Alta (slice 1) | *(Etapa 0 baseline)* | FR01–FR03, BR01, BR02, BR04, NFR02, NFR03, NFR05 | 🔍 Review |
| [US-BI-02](stories/US-BI-02_rules-por-fato-dicionario-auditoria-contradicoes.md) | Rules por fato (`rules/*.md`), `semantic_dictionary.json`, `PALAVRAS_VAZIAS` e auditoria de contradições *(Etapa 2A)* | EPIC-23 | 5 | 🔴 Alta (slice 2) | US-BI-01 | FR04, FR06, FR07, BR01–BR10, NFR01, NFR03–NFR05 | 🔍 Review |
| [US-BI-03](stories/US-BI-03_mapper-inversao-grafo-context-selector-llm.md) | `mapper.json` leve, inversão do grafo (Opção B) e seleção de views via LLM curto no `context_selector` *(Etapa 2B)* | EPIC-23 | 3 | 🔴 Alta (slice 3) | US-BI-02 | FR05, FR07 (grafo/orq), NFR01, NFR04, NFR05, KD01 | 🔍 Review |
| [US-BI-04](stories/US-BI-04_busca-local-pessoas-id-unificado-homonimos.md) | Busca local de pessoas (`local_search_columns` → `id_pessoa` unificado) com detecção de homônimos *(Etapa 3)* | EPIC-23 | 5 | 🔴 Alta (slice 4) | US-BI-03 | FR08, BR05, NFR01, NFR03–NFR05 | 🔍 Review |
| [US-BI-05](stories/US-BI-05_eval-dataset-casos-reais-comparativo.md) | Atualização do `eval_dataset.json` (41 casos) e comparativo contra baseline *(Etapa 4)* | EPIC-23 | 2 | 🔴 Alta (slice 5) | US-BI-06 | FR09, NFR04, NFR05 | 🔍 Review |
| [US-BI-06](stories/US-BI-06_qualidade-resposta-final-caveats-zero-linhas.md) | Melhorias de síntese da resposta final (`answer_from_rows`, caveats, `0` linhas, erro de API e `PREVIEW_ROWS`) *(Etapa 5)* | EPIC-23 | 3 | 🟡 Média (slice 6) | US-BI-04 | FR10–FR12, BR08, BR10, NFR01, NFR03, NFR05, KD03 | 🔍 Review |

> Total EPIC-23: 21 pts (Nível ScrumAIDev 1, branch `feat/acuracia-sql-rules-por-fato`, Discovery: `Adito/docs/discovery/acuracia-sql-rules-por-fato.md`, Requirements: `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`).  
> - **Pré-etapa (Etapa 0 — Baseline, sem commit):** rodada inicial sobre `development` com as 13 perguntas reais salvas em `Adito/app/data/reports/`.  
> - **Vertical Slice 1 (3 pts):** `US-BI-01` (Views limpas + `FORMATO = 3` + `views.json` + embeddings no `make db`).  
> - **Vertical Slice 2 (5 pts):** `US-BI-02` (`rules/core.md` + 8 `rules/<view>.md` + `semantic_dictionary.json` + `PALAVRAS_VAZIAS` + alinhamento de `examples.json` e auditoria de contradições, sem alterar a ordem do grafo nem adicionar chamada de LLM).  
> - **Vertical Slice 3 (3 pts):** `US-BI-03` (`mapper.json` leve + inversão do grafo Opção B `value_resolver → context_selector [LLM curto] → query_extractor → sql_generator` isolada em commit próprio).  
> - **Vertical Slice 4 (5 pts):** `US-BI-04` (`local_search_columns` → `id_pessoa` unificado + detecção de homônimos).  
> - **Vertical Slice 5 (2 pts):** `US-BI-05` (`eval_dataset.json` atualizado + comparativo contra baseline).  
> - **Vertical Slice 6 (3 pts):** `US-BI-06` (`answer_from_rows`, caveats, diagnóstico determinístico de `0` linhas, erro de API amigável e `PREVIEW_ROWS`).

---

### 🗂️ EPIC-24 — Refinamento Visual da Aba Início e Maturidade dos Provedores de IA (Aprovado em 10/12/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-INICIO-05](stories/US-INICIO-05_refinamento-visao-geral-e-chat-inicio.md) | Refinar aba Início (4 KPIs, gráficos limpos, sem `inicio.lista`, `anos_minimos`), chamada do Chat e tags Beta/Alpha nos provedores de IA | EPIC-24 | 5 | 🔴 Alta (slice único) | EPIC-22 | FR01–FR12, BR01–BR04, NFR01–NFR04, A01–A03 | 🔍 Review |

> Total EPIC-24: 5 pts (Nível ScrumAIDev 1, branch `feat/refinar-aba-inicio`, Discovery: `Adito/docs/discovery/refinar-aba-inicio.md`, Requirements: `Adito/docs/requirements/refinar-aba-inicio.md`).  
> - **Vertical Slice Único (5 pts):** `US-INICIO-05` (cabeçalho enxuto, 4 KPI cards limpos por sub-aba com **Grupos certificados**, remoção dos 2 atalhos grandes e das tabelas `InicioEntityTable` + RPC `inicio.lista` e KPIs não exibidos, gráficos sem mistura de escalas + `publico_atendido` anual + `anos_minimos`/`Sem registro` para anos sem registro temporal, chamada **"Perguntar no Chat"** abrindo nova conversa, tags **`Beta`/`Alpha`** com ordenação e aviso nas Configurações de IA, e testes backend/contrato/frontend/E2E atualizados).

---

### 🗂️ EPIC-25 — Portal Início Estilo Horizon: Busca Global, Catálogos e Perfis Offline (Aprovado em 14/12/2026)

| ID | Título | Epic | Estimativa (pts) | Prioridade | Depende de | Requisitos | Status |
|----|--------|------|------------------|------------|------------|------------|--------|
| [US-INICIO-06](stories/US-INICIO-06_home-portal-busca-global-painel.md) | Home do Portal (`/inicio`), Busca Global Unificada e Painel Analítico em `/inicio/painel` | EPIC-25 | 5 | 🔴 Alta (slice 1) | EPIC-24 | FR01–FR04, BR01–BR04, NFR01–NFR05, A01, A03, A04 | 🔍 Review |
| [US-INICIO-07](stories/US-INICIO-07_catalogos-perfis-pesquisadores-estudantes-grupos.md) | Catálogos e Páginas de Detalhe de Pesquisadores, Estudantes e Grupos de Pesquisa | EPIC-25 | 8 | 🔴 Alta (slice 2) | US-INICIO-06 | FR05–FR07, FR13 (1–3), BR01–BR03, BR06–BR07, NFR01–NFR05, A02 | 🔍 Review |
| [US-INICIO-08](stories/US-INICIO-08_catalogos-detalhes-projetos-bolsas-producao.md) | Catálogos e Páginas de Detalhe de Projetos, Bolsas/Orientações e Produção Científica | EPIC-25 | 8 | 🔴 Alta (slice 3) | US-INICIO-06, US-INICIO-07 | FR08–FR10, FR13 (4–6), BR01–BR07, NFR01–NFR05 | 🔍 Review |
| [US-INICIO-09](stories/US-INICIO-09_areas-extensao-e2e-portal-inicio.md) | Áreas de Conhecimento, Extensão e Comunidade e Suíte E2E Completa do Portal | EPIC-25 | 5 | 🔴 Alta (slice 4) | US-INICIO-06, US-INICIO-07, US-INICIO-08 | FR11–FR12, FR13 (7), BR01–BR03, BR06–BR07, NFR01–NFR05 | 🔍 Review |
| [US-INICIO-10](stories/US-INICIO-10_navegacao-2-niveis-inicio-areas-pesquisa.md) | Navegação em 2 Níveis no Início (`Visão Geral` · `Pesquisa e Produção` · `Extensão e Comunidade`) e `Áreas` exclusivo de Pesquisa | EPIC-25 | 5 | 🔴 Alta (slice 5) | US-INICIO-09 | FR01–FR04, BR04, NFR01–NFR04, A01 | 🔍 Review |
| [US-INICIO-11](stories/US-INICIO-11_portal-extensao-subabas-perfis.md) | Portal de Extensão e Comunidade: `Extensionistas` (+ perfil), `Temas` (+ drill-down), `Comunidade`, `Fomento`, `Pendências` e testes E2E | EPIC-25 | 8 | 🔴 Alta (slice 6) | US-INICIO-10 | FR04–FR09, BR01–BR05, NFR01–NFR04, A02 | 🔍 Review |

> Total EPIC-25: 39 pts (Nível ScrumAIDev 1, branch `feat/melhorias-aba-inicio`, Discovery/Requirements: `portal-inicio-horizon.md` e `portal-inicio-extensao-2niveis.md`).  
> - **Vertical Slice 1 (5 pts):** `US-INICIO-06` (base de rotas `/inicio/*`, composable `useInicioPortal.ts` e estado ativo em `SidebarNav.vue`; UX inicial de Home/Busca Global evoluída no slice 5 para abertura direta em `Visão Geral` com navegação em 2 níveis e remoção de `inicio.portal_resumo`/`inicio.buscar`).  
> - **Vertical Slice 2 (8 pts):** `US-INICIO-07` (Catálogos + páginas de detalhe de Pesquisadores, Estudantes e Grupos de Pesquisa com ranking de coautores e links Lattes/CNPq validados).  
> - **Vertical Slice 3 (8 pts):** `US-INICIO-08` (Catálogos + páginas de detalhe de Projetos de Pesquisa, Bolsas/Orientações e Produção Científica com proteção anti-sigilo, deduplicação por `id_producao` e transparência de estimativa).  
> - **Vertical Slice 4 (5 pts):** `US-INICIO-09` (Áreas de Conhecimento + drill-down, Ações de Extensão com filtro multivalor e suíte E2E mock + live).  
> - **Vertical Slice 5 (5 pts):** `US-INICIO-10` (Navegação em 2 níveis `Visão Geral` · `Pesquisa e Produção` · `Extensão e Comunidade`, `Áreas` exclusivo de Pesquisa, sub-abas underline e filtros minimalistas).  
> - **Vertical Slice 6 (8 pts):** `US-INICIO-11` (Portal de Extensão com `Extensionistas` + perfil, `Temas` + drill-down, `Comunidade` com funil da Jornada, `Fomento` sem inventar R$, `Pendências` e testes E2E).
