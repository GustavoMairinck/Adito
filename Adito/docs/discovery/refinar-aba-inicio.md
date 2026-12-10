# Discovery — Refinamento Visual e de Conteúdo da Aba Início

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (usuário + código atual da aba Início)

## Intent
Tornar a tela inicial padrão do Adito (**Início → Visão Geral**) mais limpa, escaneável e focada nos 4 indicadores centrais do IFES Campus Serra (*Projetos de pesquisa*, *Ações de extensão e ensino*, *Orientações e bolsas* e *Público atendido*), além de deixar o papel do **Chat com IA** imediatamente claro para quem deseja fazer perguntas específicas.

## Problem
- A sub-aba **Visão Geral** apresenta hoje excesso de informação e redundância visual na primeira dobra: **8 KPI cards**, **2 botões grandes de atalho** que duplicam as sub-abas do topo, subtítulos técnicos/burocráticos nos cards e um cabeçalho introdutório longo.
- Os 2 gráficos atuais da Visão Geral não acompanham de forma coerente os 4 temas prioritários: o gráfico de evolução anual mistura *Obras científicas* (em outra ordem de grandeza) com *Projetos*, *Ações* e *Orientações/bolsas*, enquanto o segundo gráfico exibe *Principais grandes áreas* em vez de mostrar a evolução do *Público atendido*.
- O bloco de ponte para o Chat (*"Aprofundar no Chat"*) nas 3 sub-abas usa linguagem genérica, não comunicando de forma clara e convidativa que o usuário pode fazer perguntas abertas em linguagem natural sobre qualquer dado da base.

## Users / Stakeholders relevantes
- **Gestores, docentes, discentes e comunidade externa do IFES Campus Serra:** primeiro contato ao abrir o Adito (sem necessidade de chave de API); precisam entender rapidamente os números essenciais e saber quando/como recorrer ao Chat.
- **Equipe de desenvolvimento/produto do Adito:** busca consistência visual, menor carga cognitiva na tela inicial e consultas SQL enxutas na abertura do app.

## Current Situation
- `InicioView.vue` exibe um parágrafo descritivo de 2 linhas no cabeçalho, 3 sub-abas (`Visão Geral`, `Pesquisa e Produção`, `Extensão e Comunidade`) e a barra de filtros (`Ano`).
- `InicioVisaoGeralTab.vue` renderiza:
  - 8 KPI cards (`Projetos de pesquisa`, `Ações de extensão e ensino`, `Orientações e bolsas`, `Obras científicas únicas`, `Pesquisadores (Lattes)`, `Grupos certificados`, `Público atendido`, `Fomento estimado em bolsas`), com textos técnicos como *"SigPesq (sigilosos excluídos)"* e badge repetido *"Estimativa"*;
  - 2 cards-botão grandes de atalho para *Pesquisa e Produção* e *Extensão e Comunidade*;
  - 2 gráficos (`Evolução anual comparada` com 4 séries incluindo *Obras científicas*; `Principais grandes áreas` com *Projetos* × *Ações*);
  - `InicioChatBridge` com título *"Quer cruzar bases ou fazer uma pergunta específica?"* e botão *"Aprofundar no Chat"*.
- `rpc/inicio.py` (`inicio.visao_geral`) executa queries para as 8 métricas e para `grandes_areas`, mas ainda não retorna a série anual de `publico_atendido` (`ano_participacao`).

## Desired Outcome
- Ao abrir o Adito, o usuário vê imediatamente uma **Visão Geral** limpa composta por: cabeçalho em 1 frase curta, 1 linha com **4 KPI cards** de leitura direta, **2 gráficos** coerentes com esses 4 indicadores (em escalas compatíveis) e o bloco do Chat com objetivo claro e convidativo.
- As sub-abas **Pesquisa e Produção** e **Extensão e Comunidade** continuam oferecendo o detalhamento completo (Lattes, CNPq, tabelas pesquisáveis e exportação), agora compartilhando o mesmo padrão de chamada clara para o Chat.

## Success Criteria
- A sub-aba **Visão Geral** exibe exatamente **4 KPI cards** em 1 linha (`Projetos de pesquisa`, `Ações de extensão e ensino`, `Orientações e bolsas`, `Público atendido`), sem subtítulos técnicos excessivos nem badge redundante.
- Os 2 botões grandes de atalho (*Explorar projetos...* e *Explorar ações...*) foram removidos da Visão Geral.
- Os 2 gráficos da Visão Geral representam os 4 indicadores principais:
  1. **Evolução anual comparada** (`line` por padrão, formato trocável): *Projetos de pesquisa*, *Ações de extensão e ensino* e *Orientações e bolsas*;
  2. **Público atendido por ano** (`bar` vertical por padrão, formato trocável): 1 série limpa de pessoas distintas por ano (`ano_participacao`).
- O cabeçalho da aba `Início` está reduzido a **1 frase curta e direta**.
- O bloco do Chat nas 3 sub-abas mantém estilo discreto/clean, mas apresenta título, descrição e botão mais diretos (ex.: *"Quer saber algo mais específico? Pergunte ao Chat do Adito"* + botão *"Perguntar no Chat"*), preservando os chips clicáveis e o aviso para quem está sem IA configurada.
- `inicio.visao_geral` entrega a série anual de `publico_atendido`, remove queries/avisos desnecessários da Visão Geral e mantém todos os testes backend e frontend (`core.test_inicio_rpc`, `npm run build`, `npm run test:unit`, `npm run test:e2e`) passando.

## Scope

### IN
- Cabeçalho enxuto (1 frase curta) em `InicioView.vue`.
- Redução para 4 KPI cards com textos limpos em `InicioVisaoGeralTab.vue`.
- Remoção dos 2 botões grandes de atalho na Visão Geral.
- Atualização dos 2 gráficos da Visão Geral (`Evolução anual comparada` com 3 séries + `Público atendido por ano` com 1 série em barras verticais, ambos com troca de tipo via `InicioChartCard`).
- Atualização de `inicio.visao_geral` em `Adito/app/backend/nucleo/rpc/inicio.py` (incluir série anual de `publico_atendido`, limpar avisos sobre Lattes/CNPq na Visão Geral e enxugar queries não usadas pela Visão Geral).
- Atualização das sub-abas **Pesquisa e Produção** e **Extensão e Comunidade** para manter o mesmo visual clean: **4 KPI cards** em 1 linha cada, remoção completa das tabelas de diretório (`InicioEntityTable`), link discreto para `Explorar dados` e separação de escalas nos gráficos (`Projetos e orientações por ano` + `Produção científica por ano` em Pesquisa; `Ações cadastradas por ano` e `Equipe por vínculo — pessoas distintas` em Extensão).
- Atualização da chamada/CTA do bloco do Chat (`InicioChatBridge.vue` e props nas 3 sub-abas: `InicioVisaoGeralTab.vue`, `InicioPesquisaTab.vue`, `InicioExtensaoTab.vue`).
- Atualização dos testes unitários e E2E (`core/test_inicio_rpc.py`, `InicioView.spec.ts`, `inicio.spec.ts`, `tauriMock.ts`).

### OUT
- Alterar estilo visual do card do Chat para banner colorido/chamativo (permanece card discreto no padrão visual do Adito).
- Alterar o escopo de campus (permanece fixo em **Campus Serra**) ou teto anual (`<= 2026`).
- Adicionar novas dependências externas.
- Remover o método RPC `inicio.lista` no backend (permanece preservado para compatibilidade).

### LATER
- Revisão eventual de microcopy e densidade visual nas sub-abas **Pesquisa e Produção** e **Extensão e Comunidade**.
- Ações interativas nos cards/gráficos (como drill-down direto do card para a tabela correspondente ou fixar no Meu painel).

## Constraints / Feasibility
- **100% local e offline:** todas as métricas seguem consultando exclusivamente o `dados.db` local (sem exigir token de IA).
- **Regras de domínio do Adito:** manter exclusão de projetos sigilosos, contagem de pessoas distintas (`COUNT(DISTINCT id_pessoa_participante)`), recorte `Campus Serra` delimitado por `; ` nas views do SRC (`('; ' || campus || '; ') LIKE '%; Serra; %'`), corte `>= 2015` apenas quando `ano is None` e teto `<= 2026`, e transparência de estimativa quando valores monetários de bolsas forem exibidos.
- **Compatibilidade de testes/tipos:** manter o contrato TypeScript (`InicioVisaoGeralData`) e os mocks E2E (`tauriMock.ts`) sincronizados com o payload de `inicio.visao_geral`.
- **Viabilidade:** alta e de baixo risco; toda a infraestrutura de gráficos (`InicioChartCard` / `ChatResultChart`), ponte com o Chat (`InicioChatBridge`) e consultas SQL já existe e é madura.

## Assumptions
- [ASSUMPTION] O card **Orientações e bolsas** pode manter uma linha curta com o valor estimado (ex.: `Estimativa: R$ ...`) sem badge duplicado *"Estimativa"*, preservando a regra de transparência financeira do Adito sem poluir o card.
- [ASSUMPTION] Em `inicio.visao_geral`, podemos retornar `evolucao_anual` com as 4 chaves (`projetos_pesquisa`, `acoes_extensao`, `orientacoes_bolsas`, `publico_atendido`) ou uma chave dedicada `evolucao_publico_anual`, mantendo `kpis` enxuto com os 4 indicadores principais (+ `investimento_estimado` se exibido no subtítulo do card de Orientações e bolsas) — definiremos o formato exato na fase de Requirements.
- [ASSUMPTION] A transparência sobre o recorte histórico *"a partir de 2015"* continua visível no subtítulo dos gráficos e/ou no rodapé discreto de avisos quando `ano` for `"Todos os anos"`.

## Risks
- Remover campos do payload de `inicio.visao_geral` sem atualizar testes unitários/mocks pode quebrar `test_inicio_rpc.py`, `InicioView.spec.ts` ou `inicio.spec.ts` → **Mitigação:** atualizar todos os testes e rodar a suíte completa (backend + frontend unit + build + E2E) antes de concluir.
- Exibir estimativa financeira no subtítulo de *Orientações e bolsas* sem deixar claro que é estimativa violaria a regra de transparência do domínio → **Mitigação:** manter o termo *"estimativa"* explícito sempre que o valor em R$ aparecer (ou omitir R$ da Visão Geral, deixando o valor monetário apenas em *Pesquisa e Produção*).

## Open Questions
- [BLOCKING? nao] No card **Orientações e bolsas** da Visão Geral, manter o subtítulo enxuto com o valor estimado (ex.: *"Fomento estimado: R$ 751 mil"*) ou deixar apenas o subtítulo descritivo simples (ex.: *"Bolsistas e voluntários"*) sem valor em R$? *(Pode ser ajustado neste Review & Adjust ou consolidado em Requirements.)*

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado na Visão Geral e expandido durante o refinamento para também padronizar **Pesquisa e Produção** e **Extensão e Comunidade** com 4 KPI cards cada, gráficos com escalas separadas e remoção completa das tabelas de diretório (`InicioEntityTable`) em favor do `Explorar dados`.

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
