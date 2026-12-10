# Requirements — Refinamento Visual e de Conteúdo da Aba Início

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/refinar-aba-inicio.md`
**Classificacao de Processo:** NORMAL PROCESS

## Intent Summary
Simplificar e dar foco imediato à abertura do Adito (**Início → Visão Geral**), concentrando a leitura executiva nos **4 indicadores principais** do IFES Campus Serra (*Projetos de pesquisa*, *Ações de extensão e ensino*, *Orientações e bolsas* e *Público atendido*), em **2 gráficos coerentes** com esses temas e em uma **ponte clara e direta para o Chat com IA** nas 3 sub-abas.

## Functional Requirements
- **FR01 (Cabeçalho enxuto):** Reduzir o parágrafo introdutório abaixo do título **Início** (`InicioView.vue`) para **1 frase curta e direta** (ex.: *"Indicadores de Pesquisa e Extensão do IFES Campus Serra."*), mantendo o botão `Atualizar`, a navegação das 3 sub-abas e a barra de filtros inalterados.
- **FR02 (4 KPI cards na Visão Geral):** Exibir na sub-aba **Visão Geral** (`InicioVisaoGeralTab.vue`) exatamente **4 KPI cards** em 1 linha (`lg:grid-cols-4`):
  1. **Projetos de pesquisa** (`projetos_pesquisa`)
  2. **Ações de extensão e ensino** (`acoes_extensao`)
  3. **Orientações e bolsas** (`orientacoes_bolsas`)
  4. **Público atendido** (`publico_atendido`)
  Removendo os 4 cards secundários (*Obras científicas únicas*, *Pesquisadores (Lattes)*, *Grupos certificados* e *Fomento estimado em bolsas*); *Produção científica* e *Grupos certificados* permanecem detalhados na sub-aba *Pesquisa e Produção* (e *Fomento estimado* segue no subtítulo do card *Orientações e bolsas* da Visão Geral).
- **FR03 (Subtítulos limpos nos cards da Visão Geral):** Remover textos técnicos/burocráticos e badges redundantes dos 4 cards da Visão Geral (como *"SigPesq (sigilosos excluídos)"*, *"Registros consolidados de extensão"* e o badge repetitivo *"Estimativa"*), usando subtítulos curtos e legíveis para o usuário final (ex.: *"No Campus Serra"*, *"Ações registradas no campus"*, *"Fomento estimado: R$ ..."*, *"Pessoas distintas atendidas"*).
- **FR04 (Remoção dos 2 botões grandes de atalho):** Remover da `InicioVisaoGeralTab.vue` os dois botões/cards grandes de navegação (*"Explorar projetos, bolsas, grupos CNPq e currículos Lattes"* e *"Explorar ações, público atendido, fomento e pendências"*), deixando a troca de seção exclusivamente pelas sub-abas do topo.
- **FR05 (Gráfico 1 — Evolução anual de Projetos, Ações e Orientações):** Atualizar o primeiro gráfico da Visão Geral (`InicioVisaoGeralTab.vue`) para exibir apenas as **3 séries** de escala compatível — *Projetos de pesquisa*, *Ações de extensão e ensino* e *Orientações e bolsas* — em formato `line` por padrão (com seletor de formato do `InicioChartCard`), removendo *Obras científicas*.
- **FR06 (Gráfico 2 — Público atendido por ano):** Substituir o segundo gráfico da Visão Geral (*Principais grandes áreas*) pelo gráfico **Público atendido por ano**, exibindo **1 série limpa** com o total de pessoas distintas atendidas por ano (`publico_atendido`) em formato `bar` vertical por padrão (com seletor de formato do `InicioChartCard`), reagindo ao filtro de `Ano`.
- **FR07 (Backend `inicio.visao_geral` enxuto com série de público anual):** Atualizar o RPC `inicio.visao_geral` (`Adito/app/backend/nucleo/rpc/inicio.py`) para:
  - incluir `publico_atendido` na `evolucao_anual` (via `COUNT(DISTINCT id_pessoa_participante)` agrupado por `ano_participacao` em `vfact_extensao_participacao_resolved`);
  - remover da `inicio.visao_geral` as queries exclusivas de elementos retirados da Visão Geral (`obras_unicas`, `pesquisadores_lattes`, `grupos_certificados`, `grandes_areas`), reduzindo trabalho SQL na abertura do app;
  - atualizar `avisos` da Visão Geral para mencionar apenas os recortes realmente exibidos na aba (sem citar Currículos Lattes ou Grupos CNPq).
- **FR08 (Chamada mais clara e direta para o Chat nas 3 sub-abas):** Atualizar `InicioChatBridge.vue` e suas props nas 3 sub-abas (`InicioVisaoGeralTab.vue`, `InicioPesquisaTab.vue`, `InicioExtensaoTab.vue`), mantendo o **mesmo card discreto**, trocando o rótulo do botão de *"Aprofundar no Chat"* para **"Perguntar no Chat"** e adotando títulos/descrições diretos e claros sobre o objetivo (ex.: *"Quer saber algo mais específico? Pergunte ao Chat do Adito"* / *"Faça perguntas abertas em linguagem natural sobre pessoas, projetos, bolsas e ações da base."*), preservando os chips de perguntas clicáveis com auto-envio e o fluxo de aviso quando `llmConfigured` for `false`.

- **FR09 (4 KPIs, gráficos limpos e remoção de tabela em Pesquisa e Produção):** Reduzir `InicioPesquisaTab.vue` para **4 KPI cards** em 1 linha (*Projetos de pesquisa*, *Orientações e bolsas*, *Produção científica* e *Grupos certificados*), separar escalas nos gráficos (*Projetos e orientações por ano* + *Produção científica por ano*, mantendo *Orientações por programa* e *Produção por tipo*) e remover `InicioEntityTable` (substituindo por link discreto para `Explorar dados`), além de remover o RPC obsoleto `inicio.lista` e consultas/KPIs não exibidos em `inicio.pesquisa`.
- **FR10 (4 KPIs, gráficos limpos e remoção de tabela em Extensão e Comunidade):** Reduzir `InicioExtensaoTab.vue` para **4 KPI cards** em 1 linha (*Ações cadastradas*, *Público atendido*, *Certificados emitidos* e *Extensionistas distintos*), limpar escalas nos gráficos (*Ações cadastradas por ano* em barras verticais e *Equipe por vínculo* apenas com pessoas distintas, mantendo *Ações por tipo* e *Temas e grandes áreas*), remover `InicioEntityTable` (substituindo por link discreto para `Explorar dados`) e remover KPIs/consultas não exibidos em `inicio.extensao`.
- **FR11 (Anos sem registro temporal por base):** Retornar `anos_minimos` consolidado em 1 query SQL em `inicio.visao_geral`, `inicio.pesquisa` e `inicio.extensao`; exibir **`—`** com subtítulo **`Sem registro por ano antes de <ano>`** nos KPIs quando o ano filtrado for anterior ao início da base e emitir `null` (**`Sem registro`** no tooltip, sem linha/barra zerada falsa) nas séries correspondentes dos gráficos multi-série, além de proteger `canUsePie` contra `null`.
- **FR12 (Indicadores de maturidade Beta/Alpha nos provedores de IA):** Expor o campo `maturity` (`"beta"` para `gemini` e `mistral`; `"alpha"` para os demais provedores) de forma consistente no núcleo Python (`agents/providers.py`), na casca Rust (`src-tauri/src/lib.rs`) e no frontend (`llmKey.ts`, `ProviderSelect.vue`, `ConfiguracoesView.vue`), ordenando provedores `Beta` no topo do seletor, exibindo badges `Beta`/`Alpha` e apresentando aviso informativo dinâmico quando um provedor `Alpha` estiver selecionado.

## Business / Domain Rules
- **BR01 (Campus Serra e filtro multivalor):** Todas as métricas e séries da Visão Geral continuam restritas ao **Campus Serra**, usando `campus LIKE 'Serra'` nas views de campus único (`vfact_projeto_pesquisa_resolved`, `vfact_orientacao_bolsa_resolved`) e `('; ' || campus || '; ') LIKE '%; Serra; %'` nas views multivalor do SRC (`vfact_extensao_acao_resolved`, `vfact_extensao_participacao_resolved`).
- **BR02 (Exclusão de sigilo e contagem de pessoas distintas):** Projetos sigilosos permanecem excluídos (`_nao_sigiloso_clause()`). *Público atendido* (tanto no KPI quanto no Gráfico 2) conta **pessoas distintas** (`COUNT(DISTINCT id_pessoa_participante)` com `id_pessoa_participante IS NOT NULL`).
- **BR03 (Recorte temporal e teto anual):** Mantém-se o teto `<= 2026` (`MAX_ANO_INICIO`). Nos dois gráficos anuais da Visão Geral, o corte `>= 2015` aplica-se apenas quando `ano is None` (*"Todos os anos"*), exibindo o ano exato sem zerar quando o usuário filtrar explicitamente um ano `< 2015`.
- **BR04 (Transparência de estimativa financeira):** Caso o valor monetário estimado de bolsas (`investimento_estimado`) seja exibido no subtítulo do card *Orientações e bolsas*, o texto deve deixar explícito que se trata de **estimativa** (ex.: *"Fomento estimado: R$ ..."*), sem exibir o badge duplicado *"Estimativa"*.

## Non-Functional Requirements
- **NFR01 (Desempenho na abertura):** Ao remover as queries de `obras_unicas`, `pesquisadores_lattes`, `grupos_certificados` e `grandes_areas` de `inicio.visao_geral`, adicionar a agregação anual de `publico_atendido` e consolidar `anos_minimos` em 1 única query SQL, o total de queries na abertura da tela inicial diminui de 12 para 9, mantendo resposta imediata sobre o SQLite local.
- **NFR02 (Consistência visual e acessibilidade):** Manter paleta neutra/institucional do Adito (claro e escuro), `data-testid` estáveis nos elementos preservados/novos, e acessibilidade (`aria-label`, botões com `type="button"`, seletor de tipo de gráfico do `InicioChartCard`).
- **NFR03 (Zero novas dependências):** Não adicionar pacotes npm ou Python.
- **NFR04 (Cobertura de testes):** Manter 100% dos testes passando após a mudança: `core.test_inicio_rpc`, `npm run build`, `npm run test:unit` (`InicioView.spec.ts`) e `npm run test:e2e` (`inicio.spec.ts` + `tauriMock.ts`).

## User Scenarios
### Main flow
1. Usuário abre o Adito (com ou sem chave de API configurada) e cai em `/inicio` (`Visão Geral`).
2. Vê cabeçalho enxuto em 1 frase, 1 linha limpa com os 4 KPI cards principais, os 2 gráficos lado a lado (*Evolução anual comparada* em linha + *Público atendido por ano* em barras verticais) e o bloco discreto do Chat com chamada clara (*"Quer saber algo mais específico? Pergunte ao Chat do Adito"* + botão *"Perguntar no Chat"* + sugestões clicáveis).
3. O usuário pode trocar o filtro de `Ano`, alternar o tipo de qualquer gráfico, clicar numa sugestão para enviar direto ao Chat ou mudar para as abas *Pesquisa e Produção* / *Extensão e Comunidade*.

### Alternative / Error / Edge cases
- **Ano `< 2015` selecionado:** Ambos os gráficos exibem o ponto/barra do ano selecionado (ex.: `2014`) sem ficarem vazios.
- **Ano sem registros de público atendido (ou base vazia):** Gráfico 2 exibe estado vazio amigável (*"Sem dados de público atendido para o recorte selecionado."*) sem quebrar a página.
- **Sem provedor de IA configurado (`llmConfigured = false`):** Toda a aba `Início` funciona normalmente; ao clicar em *"Perguntar no Chat"* ou em uma sugestão, exibe o aviso discreto com atalho para `Configurações → Provedor de IA`.

## Business / Domain Context
- O refinamento dá continuidade à **EPIC-22** (aba `Início`, PR #159), agora ajustando a hierarquia visual da **Visão Geral** após validação prática de uso, preservando todo o detalhamento avançado nas abas *Pesquisa e Produção* e *Extensão e Comunidade*.

## Technical Context & Constraints
- **Backend:** `Adito/app/backend/nucleo/rpc/inicio.py` (`visao_geral`) e `Adito/app/backend/nucleo/core/test_inicio_rpc.py`.
- **Frontend:** `Adito/app/frontend-vue/src/modules/inicio/` (`types.ts`, `views/InicioView.vue`, `components/InicioVisaoGeralTab.vue`, `components/InicioChatBridge.vue`, `components/InicioPesquisaTab.vue`, `components/InicioExtensaoTab.vue`) e testes (`tests/unit/InicioView.spec.ts`, `tests/e2e/inicio.spec.ts`, `tests/e2e/helpers/tauriMock.ts`).
- **Contrato interno:** `inicio.visao_geral` é consumido exclusivamente por `useInicioData.ts` / `InicioVisaoGeralTab.vue` (nenhum outro módulo chama esse RPC).

## Quality Attributes
- **Clareza e escaneabilidade:** 1 linha de 4 KPIs + 2 gráficos focados + CTA inequívoco do Chat, eliminando elementos redundantes.
- **Testabilidade:** payload, KPIs, gráficos e CTA do Chat verificáveis por testes unitários (Python/Vitest) e E2E (Playwright mock).

## Assumptions
- **A01** — O subtítulo do card *Orientações e bolsas* na Visão Geral exibirá `Fomento estimado: R$ ...` (sem badge duplicado *"Estimativa"*), mantendo transparência financeira de forma limpa.
- **A02** — Os dois gráficos da Visão Geral compartilham `evolucao_anual` com os campos `{ ano, projetos_pesquisa, acoes_extensao, orientacoes_bolsas, publico_atendido }` (evitando dois arrays paralelos no payload), filtrando anos com valor apenas quando aplicável.
- **A03** — Nas abas *Pesquisa e Produção* e *Extensão e Comunidade*, cada sub-aba mantém um título contextualizado no bloco do Chat seguindo o mesmo padrão direto (ex.: *"Quer saber algo mais específico sobre Pesquisa? Pergunte ao Chat do Adito"* / *"Quer saber algo mais específico sobre Extensão? Pergunte ao Chat do Adito"*), sempre com o botão **"Perguntar no Chat"**.

## Out of Scope
- Alteração do estilo discreto do bloco do Chat para banner colorido.
- Inclusão de outros campi ou expansão do teto anual além de `2026`.

## Open Questions
- Nenhuma pergunta bloqueante aberta.

## Key Decisions Proposed
1. **Payload enxuto em `inicio.visao_geral`:** substituir `obras_unicas`/`grandes_areas` por `publico_atendido` dentro de `evolucao_anual`, consolidar `anos_minimos` em 1 query SQL e manter em `kpis` apenas os 4 indicadores exibidos + `investimento_estimado` (reduzindo de 12 para 9 queries na abertura da Visão Geral).
2. **Gráfico 2 em barras verticais (`bar`) com 1 série limpa:** *Público atendido por ano* (`COUNT(DISTINCT id_pessoa_participante)`), mantendo o seletor de tipo do `InicioChartCard` para o usuário alternar para linha/área/horizontal/pizza quando quiser.
3. **CTA unificado no Chat (`InicioChatBridge.vue`):** botão **"Perguntar no Chat"** nas 3 sub-abas, com título direto *"Quer saber algo mais específico...? Pergunte ao Chat do Adito"* no mesmo card discreto.

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado e expandido com `FR09` e `FR10` (4 KPIs, gráficos com escalas limpas, remoção de `InicioEntityTable`, `inicio.lista` e KPIs/consultas ociosos), `FR11` (`anos_minimos` + `Sem registro` em KPIs e gráficos) e `FR12` (tags `Beta`/`Alpha` com `maturity` nos provedores de IA).

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
