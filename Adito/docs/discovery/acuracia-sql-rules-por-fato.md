# Discovery — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito

**Status:** PROBLEM_READY  
**Classificacao de Processo:** NORMAL PROCESS  
**Origem:** hibrido (usuário + código + auditoria real em `dados.db` e `app.db`)  
**Branch:** `feat/acuracia-sql-rules-por-fato` *(base `development` `ca2d5e8`)*

---

## Intent

Elevar de forma mensurável a acurácia das consultas SQL e a qualidade das respostas do Adito no contexto acadêmico do IFES (`pesquisa-extensao-ifes`), eliminando armadilhas nas views analíticas, contradições entre regras/exemplos/validadores, mistura de fatos no prompt e falhas de busca de nomes próprios — em **6 etapas incrementais (`1`, `2A`, `2B`, `3`, `4` e `5`) + Etapa 0 de baseline**, com **1 commit por etapa** e **validação manual obrigatória entre etapas**.

## Problem

Auditorias sobre conversas reais no chat (`app.db`) e nos dados atuais (`dados.db`) expuseram seis causas estruturais de SQLs e respostas incorretas:

1. **Armadilhas nas views analíticas (`04_fatos_views.sql`):**
   - `vfact_orientacao_bolsa_resolved` rotula `261` orientações `VOLUNTARIO` (`R$ 0,00`) como `'Recurso Institucional Ifes'`, enquanto os `174` bolsistas realmente financiados pelo IFES (`R$ 751.068,00`) estão sob `'Instituto Federal do Espírito Santo'`.
   - `vfact_extensao_equipe_execucao_resolved` e `vfact_extensao_participacao_resolved` não expõem a coluna `natureza` (apesar de já fazerem `INNER JOIN acao a` e exporem `tipo_acao`), misturando ações de Ensino (`373` vínculos em equipe; `2.373` participações = ~25% da view), Pesquisa e Desenv. Institucional.
   - `vfact_pesquisador_curriculo_resolved.bolsa_produtividade` guarda 3 dos 4 bolsistas `DT` sob texto extenso sem a sigla (`'Produtividade Desen. Tec. e Extensão Inovadora - Nível ...'`), causando erro de 75% em consultas por bolsa `DT`.
   - `vfact_extensao_participacao_resolved.campus` usa `GROUP_CONCAT(nome_campus, '; ')` no DDL, mas é tratada como coluna de campus único em `views.json`, `rules.md`, `value_resolver.py` e `sql_validator.py`.
2. **Embeddings desligados no fluxo local (`make db`):**
   - `make db` reconstrói `dados.db` sem as tabelas `adito_embedding_meta` e `adito_valor_embedding` e copia por cima de `~/.local/share/br.edu.ifes.leds.adito/dados.db`, desligando silenciosamente a busca de catálogo/semântica do `value_resolver` e o `check_valores_inexistentes` do `sql_validator`.
3. **Mistura de fatos e contradições no contexto:**
   - O `context_selector.py` baseado em `domains` frequentemente envia todos os domínios/views juntos (ex.: puxando Extensão de 2021 em pergunta de Pesquisa de 2026; ou pulando de `participacao` para `equipe_execucao` ao adicionar a palavra *"distintas"*), e descarta `dominios_sugeridos` do Orquestrador na linha 257 quando os regexes locais não disparam.
   - Existem contradições diretas entre `rules.md`, `examples.json`, `sql_validator.py`, `eval_dataset.json` e `views.json` (ex.: ramo morto no SRC para `"projeto de pesquisa"`, `check_tipo_acao_projeto_guard` bloqueando `tipo_acao = 'Projeto'`, Ex. #18 contando voluntários como bolsas, `ano = 2027` no Lattes quebrando `"último ano disponível"`, ausência da regra de não iniciar `INNER JOIN` por `vfact_pesquisador_curriculo_resolved`, que cobre apenas 93 pessoas).
4. **Envenenamento semântico de papéis no `value_resolver`:**
   - Termos genéricos como `"professor"` batem em busca semântica (`0.905`) com `papel_membro = 'PROFESSOR(A)'` (existente apenas em `vfact_extensao_equipe_execucao_resolved`), fazendo o modelo ignorar Pesquisa, Orientações, Lattes e CNPq e retornar `0` linhas.
5. **Nomes próprios sem resolução local (`local_search_columns` inativo):**
   - `local_search_columns` em `views.json` é apenas validado em `core/contexts.py` e nunca utilizado no pipeline. Sem ponte para o `id_pessoa` unificado do ETL, ocorrem misturas silenciosas de homônimos (ex.: `Paulo Sergio dos Santos Junior` + `Paulo Sergio Pereira` somados como 1 pessoa) e `0` linhas em erros de grafia.
6. **Fragilidades na síntese final e tratamento de erros:**
   - Consultas com `0` linhas devolvem resposta fixa robótica sem caveats nem diagnóstico; `answer_from_rows` não recebe o recorte/filtros aplicados pelo SQL; `detect_caveats` dispara falso positivo sobre `ano` mesmo sem filtro temporal; erros `503` do provedor de IA são engolidos em `mcp_tool_node` como *"Não consegui formular uma resposta."*; `PREVIEW_ROWS = 5` limita follow-ups em listas maiores.

## Users / Stakeholders relevantes

- **Gestores, docentes e estudantes do IFES:** usuários do chat que dependem de números exatos, rótulos claros (ex.: *"Equipe de Execução"*) e transparência sobre recortes e limites da base.
- **Equipe técnica do Adito:** mantém `04_fatos_views.sql`, contexto semântico, `bi_agent`, `eval_acuracia.py` e o ciclo de empacotamento/versionamento de `dados.db` (`FORMATO`).

## Current Situation

- O `dados.db` expõe 8 views dinâmicas (`FORMATO = 2` em `Adito/app/src-tauri/src/dados.rs`).
- O contexto `pesquisa-extensao-ifes` usa `rules.md` único dividido por `<!-- domain:* -->`, `sinonimos.json` (27 entradas simples), `examples.json` (35 exemplos) e `views.json`.
- O `bi_agent` opera em 7 nós (`extractor` → `value_resolver` → `context_selector` → `generator` → `validator` ↔ `corrector` → `formatter`), com síntese final em `tool.py` (`answer_from_rows`).
- A suíte `eval_dataset.json` possui 26 casos (4 com gabarito desalinhado) e não cobre diversas perguntas reais que hoje falham.

## Desired Outcome

- **Camada de dados limpa e consistente:** views sem rótulos enganosos (`'Sem Agência Financiadora'`), com `natureza` direta em `equipe_execucao` e `participacao`, categoria limpa `PQ`/`DT` em `pesquisador_curriculo`, `campus` alinhado como multivalor nas 3 views do SRC, `FORMATO = 3` e embeddings locais integrados ao `make db`.
- **Arquitetura semântica por fato, leve e sem contradições:** `rules/core.md` + 8 arquivos `rules/<view>.md` + `mapper.json` leve + `semantic_dictionary.json` (conceitos + matriz de papéis de pessoa + datas), com o Orquestrador + evidências do banco selecionando diretamente as **views** (sem `domains` e sem *Semantic Router*), e `examples.json` + todos os arquivos do fluxo de resposta 100% alinhados às regras.
- **Resolução local de pessoas (`local_search_columns` → `id_pessoa`):** busca aproximada de nomes resolvendo para `id_pessoa` unificado, lista de views onde a pessoa existe e detecção de homônimos.
- **Evolução auditada por etapa:** baseline real com 13 perguntas na Etapa 0, 1 commit por etapa, validação manual obrigatória após cada etapa e comprovação final via `eval_acuracia.py`.
- **Resposta final transparente (Etapa 5):** resumo dos filtros no `answer_from_rows`, caveats corrigidos/ampliados, diagnóstico determinístico em `0` linhas, erro de API exposto de forma amigável e `PREVIEW_ROWS` ampliado.

## Success Criteria

- **Etapa 0 (Baseline):** relatório salvo em `Adito/app/data/reports/` sobre `development` antes de alterações, cobrindo as **13 perguntas reais** definidas pela usuária.
- **Etapa 1:** todas as alterações em `04_fatos_views.sql`, `views.json`, `dados.rs` (`FORMATO = 3`) e `Makefile` validadas com `make test-etl` e `make test-core` 100% verdes, e `indice_valores().disponivel == True` após `make db`.
- **Etapa 2:** conteúdo de `mapper.json`, `semantic_dictionary.json`, `rules/core.md` e cada `rules/<view>.md` previamente aprovado pela usuária; zero contradições entre rules, `examples.json`, `sql_validator.py`, `value_resolver.py`, `context_selector.py`, `tool.py`, `core/contexts.py` e `agents/config.py`; 100% de recall na seleção de views sobre os exemplos e casos de eval.
- **Etapa 3:** `local_search_columns` ativo no `value_resolver`, resolvendo nomes com erro de grafia para `id_pessoa` único e sinalizando homônimos (ex.: `Paulo Sérgio`) sem misturar pessoas.
- **Etapa 4:** `eval_dataset.json` atualizado (4 gabaritos corrigidos + 13 perguntas da Etapa 0) demonstrando ganho mensurável frente ao baseline.
- **Etapa 5:** respostas de `0` linhas com diagnóstico determinístico sem custo extra de LLM, `answer_from_rows` coerente com os filtros aplicados, erro `503`/API reportado claramente e caveats sem falso positivo.

## Scope

### IN

- **Etapa 0 — Baseline real *(sem commit)*:** rodar avaliação inicial sobre `development` com a bateria de 13 perguntas reais:
  1. `quantos projetos tem no campus serra?` *(apenas projetos, inclusive no SRC, agrupado por natureza: pesquisa, extensão, ensino...)*
  2. `quantos reais o ifes investiu em bolsa?` *(agência financiadora `'Instituto Federal do Espírito Santo'` + `modalidade = 'BOLSISTA'`)*
  3. `qual o professor que tem maior relevância na área de inteligencia artificial no campus serra?`
  4. `quais os 10 alunos que mais se destacam hoje, em 2026, em pesquisas na área de computação`
  5. `quantos bolsistas tem no campus?`
  6. `quais os participantes com maior numero de horas participadas?` *(controle/regressão)*
  7. `qual a área de atuação do giraldeli?` *(controle/regressão)*
  8. `Quantas pessoas participaram de projetos de extensão no IFES?`
  9. `Quantos pesquisadores existem no IFES e quantos possuem bolsa DT?`
  10. `Quantas produções científicas foram publicadas no último ano?`
  11. `Quantas produções científicas foram publicadas no último ano disponível?`
  12. `Me mostre tudo que o Paulo Sérgio já fez`
  13. `Quantos projetos e orientações o professor Paulo Sérgio Junior já teve no IFES?`
- **Etapa 1 *(Commit 1)* — Views, Versionamento & `make db`:**
  - `04_fatos_views.sql`: `'Sem Agência Financiadora'` (L246), coluna `natureza` em `vfact_extensao_equipe_execucao_resolved` e `vfact_extensao_participacao_resolved`, coluna limpa `categoria_bolsa_produtividade` (`'PQ'`, `'DT'`, `'Apoio Técnico'`, `'Sem Bolsa'`) em `vfact_pesquisador_curriculo_resolved`.
  - `views.json`: `grupos_pesquisa` e `grupos_externos` em `multi_valor_columns` de `vfact_projeto_pesquisa_resolved`; `campus` em `multi_valor_columns` de `vfact_extensao_participacao_resolved`.
  - `Adito/app/src-tauri/src/dados.rs`: bump `FORMATO = 2` → `3` (+ ajuste de testes correspondentes).
  - `Makefile`: geração de embeddings locais no `make db` por padrão + flag `SEM_EMBEDDINGS=1` + alvo `make db-embeddings`.
- **Etapa 2A *(Commit 2)* — Rules por Fato, Dicionário Semântico & Auditoria de Contradições *(mesmo fluxo / 3 chamadas LLM)*:**
  - Migração de `rules.md` por `domains` para `rules/core.md` + 8 arquivos `rules/<view>.md` (com fallback em `core/contexts.py` para contextos que usem `rules.md` único) e criação de `semantic_dictionary.json` (com aprovação prévia do conteúdo de cada arquivo pela usuária).
  - `value_resolver.py`: incluir cargos/papéis genéricos (`professor`, `docente`, `servidor`, `funcionário`, `discente`, `aluno`, `estudante`, `coordenador`, `orientador`, `membro`, `participante`) em `PALAVRAS_VAZIAS` e alinhar `participacao` como multivalor de `campus`.
  - Correção completa de `examples.json` + auditoria e eliminação de contradições em `sql_validator.py`, `tool.py`, `agents/config.py`, `core/contexts.py` e `ExplorarDadosView.vue` (incluindo nomenclatura `"Ações"` / `"Equipe de Execução"`, aliases dinâmicos naturais, exibição da coluna `ano` em datas dinâmicas, regra `COUNT(DISTINCT id_acao)` em `equipe_execucao`, rankings obrigando `GROUP BY` + `ORDER BY metrica DESC` e armadilha dos 93 currículos Lattes).
- **Etapa 2B *(Commit 3)* — `mapper.json` + Inversão do Grafo + LLM Curto no `context_selector` *(Opção B isolada)*:**
  - Criação de `mapper.json` leve (aprovado pela usuária antes) e inversão do grafo do `bi_agent` para `value_resolver → context_selector (LLM curto com mapper.json) → query_extractor (priorizado pelas views selecionadas) → sql_generator`, com fallback completo no `sql_corrector` e desacoplamento de `dominios` no Orquestrador.
- **Etapa 3 *(Commit 4)* — Busca Local de Pessoas (`local_search_columns` → `id_pessoa`):**
  - Resolução local em SQLite sobre `local_search_columns` no `value_resolver.py` (sem acento + tolerância a erro de grafia), devolvendo `id_pessoa` unificado, nome canônico e views onde a pessoa existe, com detecção explícita de homônimos.
- **Etapa 4 *(Commit 5)* — Eval Atualizado & Comparativo:**
  - Correção dos 4 gabaritos desalinhados (`EVAL-01`, `EVAL-16`, `EVAL-19`, `EVAL-26`) + inclusão das 13 perguntas da Etapa 0 em `eval_dataset.json` + relatório comparativo contra o baseline.
- **Etapa 5 *(Commit 6 — última etapa)* — Qualidade da Resposta Final:**
  - Passar resumo dos filtros aplicados (`explanation` do gerador) + novos caveats (31% sem campus no Lattes; recorte de 93 currículos) para `answer_from_rows`; corrigir caveat falso positivo de `ano`; diagnóstico determinístico em `0` linhas (0 tokens de API); tratamento amigável de erros de provedor (ex.: `503`) no `mcp_tool_node`; ampliação de `PREVIEW_ROWS`.

### OUT

- Renomear as views `vfact_extensao_*` (quebraria históricos de chat, relatórios e widgets salvos no `app.db`).
- Implementar *Semantic Router* por embeddings (`domain_map.json` com frases-âncora) ou Glossário Dinâmico.
- Alterar `_resumo_somas_numericas` para somar automaticamente `UNION ALL` de projetos.
- Alterar o algoritmo do ETL para preencher `campus` ausente no Lattes, datas ausentes nos 133 projetos inferidos ou o registro XML com `ano = 2027`.

### LATER

- Configurar `thinking_budget` / `thinking_level` diferenciado por nó (Orquestrador, `sql_generator`, `answer_from_rows`) caso o time migre o modelo padrão para `gemini-3.8-flash`.

## Constraints / Feasibility

- **Compatibilidade desktop (`FORMATO = 3`):** garante que instalações em `v0.2.0` (`FORMATO = 2`) não baixem um `dados.db` com `'Sem Agência Financiadora'` e novas colunas.
- **Orçamento de tokens da API:** todas as buscas (`fastembed`, `value_resolver`, `local_search_columns`, `context_selector`, `sql_validator`) rodam 100% locais (0 tokens de API); `[BASE_SQL_RULES + rules/core.md]` permanecem fixos no início do prompt para preservar *prefix caching*.
- **Governança de execução:** nenhuma decisão semântica será tomada sem aprovação da usuária; execução travada em 1 etapa por vez com parada obrigatória para teste manual no `make desktop`.

## Assumptions

- `[ASSUMPTION]` A base de testes local (`Adito/app/data/dados.db`) com dados completos do Lattes será mantida sincronizada com `~/.local/share/br.edu.ifes.leds.adito/dados.db` via `make db` ao longo das validações manuais.
- `[ASSUMPTION]` Os testes automatizados existentes (`make test-etl`, `make test-core`, `make test-mcp`) serão atualizados junto de cada etapa correspondente para permanecerem 100% verdes.

## Risks

- **Perda de recall na seleção por fato (Etapa 2):** se uma view necessária ficar fora do prompt, o LLM pode gerar SQL sintaticamente válido porém incompleto. *Mitigação:* união conservadora de 4 sinais (Orquestrador + dicionário/guarda-chuva + evidências do banco + `sql_anterior`), fallback completo no `sql_corrector` e validação no `eval`.
- **Falso positivo na busca aproximada de nomes (Etapa 3):** limiar permissivo demais pode associar nome errado a um `id_pessoa`. *Mitigação:* limiar conservador + só injetar `id_pessoa` único com alta confiança + listar candidatos quando houver homônimos/ambiguidade.
- **Tempo extra do `make db` com embeddings (Etapa 1):** geração em CPU adiciona dezenas de segundos. *Mitigação:* flag `SEM_EMBEDDINGS=1` para iterações rápidas em DDL/ETL.

## Decisões Semânticas Consolidadas (para validação final)

- **Ação × Projeto:** `"ação"` = toda `extensao_acao` (`207`); `"ação de extensão"` = `natureza LIKE 'Extensão'` (`111`); `"projeto"` solto = `projeto_pesquisa` + `extensao_acao WHERE tipo_acao LIKE 'Projeto' GROUP BY natureza`; `"projeto de pesquisa"` = apenas `projeto_pesquisa` (`216`); `"projeto de extensão"` = `natureza LIKE 'Extensão' AND tipo_acao LIKE 'Projeto'` (`56`).
- **Financiamento:** `'Sem Agência Financiadora'` no `COALESCE` de `agencia_financiadora` (`261` voluntários); `"financiado pelo IFES"` = `'Instituto Federal do Espírito Santo'` + `modalidade = 'BOLSISTA'` (`174` bolsas, `R$ 751.068,00`).
- **Tríade Bolsistas × Bolsas × Orientações:** `"bolsistas"` = pessoas distintas (`COUNT(DISTINCT id_pessoa_*)`); `"bolsas"` = concessões `BOLSISTA`; `"orientações"` = `BOLSISTA + VOLUNTARIO`.
- **Pesquisadores, Titulação e `PQ`/`DT`:** `"pesquisadores"` solto em 3 linhas (`188` únicos / `160` CNPq / `93` Lattes); `"Doutorado"` inclui `Pós-Doutorado`; `"Mestrado"` inclui `Mestrado profissional`; categoria limpa `categoria_bolsa_produtividade` (`PQ`, `DT`, `Apoio Técnico`, `Sem Bolsa`); proibição de iniciar `INNER JOIN` por `vfact_pesquisador_curriculo_resolved` (93 pessoas) para outras frentes.
- **Papéis, Rankings e Atividades:** cargos genéricos (`professor`, `docente`, `servidor`, `funcionário`, `discente`, `aluno`, `estudante`) fora da busca semântica do `value_resolver` e mapeados na **Matriz de Papéis por `id_pessoa_*`** (`id_pessoa_*` em `WHERE`/`JOIN`/`GROUP BY`/`COUNT(DISTINCT)`; coluna de `nome` apenas para exibição ou fallback `LIKE`); `"maior relevância/impacto/destaque"` usa **Caminho 1** — painel multi-indicador objetivo lado a lado (`GROUP BY id_pessoa_*`, `ORDER BY metrica DESC`, sem score inventado nem ordem alfabética, explicando o critério na resposta); em `equipe_execucao`, contar projetos/ações por `COUNT(DISTINCT id_acao)` e atividades/vínculos por `COUNT(*)`/`COUNT(DISTINCT id_membro_equipe)`.
- **Datas:** `"no último ano"` = `ano_atual - 1` (`2025`); `"último ano disponível"` = `MAX(ano)` com trava `ano <= ano_atual` (`2026`); `"hoje/vigentes/em YYYY"` testa início e fim; exibir coluna `ano` no `SELECT` para expressões temporais dinâmicas.
- **Nomenclatura nas respostas:** usar **"Ações"** para `vfact_extensao_acao_resolved` (sem filtrar `natureza`), **"Equipe de Execução"** para `vfact_extensao_equipe_execucao_resolved`, e **aliases dinâmicos naturais** no lugar do jargão `"frente"` (`tipo_atuacao` em histórico de pessoa, `categoria` em projetos/bolsistas/panorama, `origem` quando compara bases).
- **Participação em projetos de extensão (Pergunta #8):** não restringir apenas a `vfact_extensao_participacao_resolved` — exibir separado deixando explícito **Público Atendido** (`1.269`) e **Equipe de Execução** (`399`).

## Open Questions

Nenhuma pergunta bloqueante em aberto (todas resolvidas no Review & Adjust).

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Branch escolhida pela usuária: `feat/acuracia-sql-rules-por-fato`.
- Nome amigável de `vfact_extensao_acao_resolved` ajustado para apenas **"Ações"** (e `vfact_extensao_equipe_execucao_resolved` como **"Equipe de Execução"**).
- Substituir `"frente"` por aliases naturais dinâmicos conforme a pergunta (`tipo_atuacao`, `categoria`, `origem`).
- Pergunta #8 (*"participaram de projetos de extensão"*): exibir separado **Público Atendido** e **Equipe de Execução**.
- Matriz de Papéis refinada para priorizar chaves **`id_pessoa_*`** (`WHERE`/`JOIN`/`GROUP BY`/`COUNT(DISTINCT)`), deixando colunas de `nome` para exibição/fallback.
- Aprovado **Caminho 1** (painel multi-indicador objetivo) para termos genéricos (`maior relevância/impacto/destaque`) e `COUNT(DISTINCT id_acao)` para projetos/ações em `equipe_execucao`.
- Etapa 2 desdobrada em **Etapa 2A** (rules por fato + dicionário + auditoria de contradições) e **Etapa 2B** (`mapper.json` + inversão do grafo Opção B + LLM curto no `context_selector`) em commits separados para isolar risco e facilitar diagnóstico/revert.

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
