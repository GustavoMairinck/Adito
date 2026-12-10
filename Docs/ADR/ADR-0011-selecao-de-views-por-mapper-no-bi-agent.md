# ADR 0011: Seleção de Views por `mapper.json` dentro do `bi_agent` (Opção B)

**Status:** Proposto (em revisão no PR #161 — EPIC-23)  
**Data:** 09/12/2026

## Contexto/Problema
O [ADR 0009](./ADR-0009-embeddings-locais-no-dados-db.md) removeu as chamadas de LLM do resolvedor de valores (ReAct) e do rewriter para reduzir custo e instabilidade. Naquela arquitetura, o corte de regras era feito pelo campo `dominios` retornado pelo **Orquestrador** (`extensao`, `pesquisa`, `lattes`, `cnpq`), que fatiava um único `rules.md` monolítico por blocos `<!-- domain:... -->`.

Com a expansão da base para 8 views analíticas (EPIC-21) e o crescimento das regras de negócio, a avaliação de baseline sobre 13 perguntas reais (Etapa 0, commit `59a491f`, `gemini-3.5-flash-lite`) mostrou que o recorte por `dominios` no Orquestrador apresentava quatro limitações estruturais:

1. **Orquestrador cego ao banco e às pessoas:** o Orquestrador decidia os domínios antes do `value_resolver`, sem conhecer os valores reais encontrados no `dados.db` nem em quais views uma pessoa citada possui registros (`id_pessoa`). Em consultas por nome (ex.: `"giraldeli"`, `"Paulo Sérgio Junior"`), errava o recorte ou abria todas as bases.
2. **Granularidade grossa:** 4 domínios fixos puxavam views e regras desnecessárias dentro do mesmo domínio (por exemplo, puxar `equipe_execucao` e `participacao` ao contar apenas `acoes`, ou puxar `producao_cientifica` ao consultar apenas `pesquisador_curriculo`), aumentando ruído no prompt do `sql_generator`.
3. **Exemplos buscados antes da escolha de views:** o `query_extractor` buscava exemplos por similaridade sem saber quais views responderiam à pergunta, injetando SQLs de views irrelevantes ou de domínio errado como referência para o gerador.
4. **Acoplamento do Orquestrador ao domínio IFES:** o schema `AgentCall.dominios` embutia a taxonomia de 4 domínios do IFES diretamente no roteador multi-agente, e apenas **2/12 (16,7%)** das perguntas reais idênticas do baseline fechavam corretamente.

## Decisão Tomada
1. **Desacoplar o Orquestrador:** remover `dominios` de `orchestrator/models.py`, `orchestrator/graph.py` e `orchestrator/state.py`. O Orquestrador passa a rotear apenas a intenção (`bi_agent`) e a continuação conversacional (`continua_anterior`).
2. **Inverter a ordem do grafo do `bi_agent` (Opção B pura):**
   ```text
   value_resolver (local, 0 LLM)
     → context_selector (1 chamada curta estruturada de LLM sobre mapper.json)
     → query_extractor (local, filtrado/priorizado pelas selected_views)
     → sql_generator (prompt modular: core.md + apenas views/rules selecionadas)
     → sql_validator → [sql_corrector com expansão para todas as views] → execute_query
   ```
3. **Catálogo leve por contexto (`mapper.json`):** cada contexto fornece um `mapper.json` compacto (nome amigável, grão, descrição curta, termos, joins e campo opcional `selector_rules`), mantendo `context_selector.py` 100% agnóstico de domínio.
4. **União conservadora determinística + fallback seguro:**
   - As views escolhidas pela chamada estruturada (`ViewSelection`) são unidas deterministicamente aos `padroes_multiview` do `semantic_dictionary.json` e às views de `sql_anterior` (em follow-ups).
   - Em falha de API, resposta vazia ou erro de validação/execução no `sql_corrector`, o grafo expande automaticamente para todas as views disponíveis (`context_expanded=True`).
   - Contextos com menos de 2 views ou sem `mapper.json` operam em `passthrough` (0 chamadas extras de LLM).

## Justificativa
1. **Informação certa na hora certa:** rodando após o `value_resolver`, o `context_selector` já vê os valores reais resolvidos no banco, os papéis detectados e exatamente em quais views a pessoa resolvida (`id_pessoa` único ou homônimos) possui registros.
2. **Redução de ruído no `sql_generator` e no `query_extractor`:** em consultas mono-view ou bi-view, o `sql_generator` recebe apenas `rules/core.md` + 1 ou 2 arquivos `rules/<view>.md` (em vez das 8 views), e o `query_extractor` prioriza exemplos aderentes às `selected_views`.
3. **Ganho real de acurácia:** nos 12 casos reais idênticos ao baseline da Etapa 0, a taxa de acerto subiu de **2/12 (16,7%)** para **12/12 (100%, todos 5/5 no LLM Judge)**; na suíte completa de 41 casos, a taxa geral fechou em **92,7%** na rodada cheia (**38/41**) e **3/3 (5/5)** após os ajustes pontuais de `EVAL-07`, `EVAL-10` e `REAL-04`.
4. **Trade-off explícito frente ao ADR 0009:** diferentemente do agente ReAct e do rewriter removidos no ADR 0009 (que faziam loops abertos e reescreviam a pergunta livremente), o `context_selector` faz **exatamente 1 chamada curta com saída estruturada restrita a uma lista fechada de views**, protegida pela união determinística com `padroes_multiview` e `sql_anterior`.

## Alternativas Consideradas
* **Manter `dominios` no Orquestrador (sem chamada extra):** descartada. Não enxerga o `value_resolver` (nem valores reais nem `id_pessoa`/views onde a pessoa existe), mantém acoplamento do Orquestrador ao domínio IFES e não resolveu a seleção em perguntas multi-view ou por pessoa.
* **Seleção 100% por heurística/embedding local sobre `mapper.json` (0 LLM):** descartada por ora. Regras puramente lexicais/vetoriais têm dificuldade com combinações composicionais (ex.: *"projetos de pesquisa aprovados pela diretoria"* vs *"projetos no campus"* vs *"tudo que o Paulo Sérgio já fez"*), onde o custo de omitir uma view relevante é muito maior que o de incluí-la.
* **Atalhos condicionais no `context_selector` (pular LLM em alguns casos):** descartada explicitamente pela usuária para manter um fluxo único, previsível e fácil de depurar, sem ramificações difíceis de rastrear.

## Consequências
* **Positivas:** salto de acurácia (`2/12` → `12/12` nos casos reais idênticos ao baseline); Orquestrador desacoplado do catálogo de views; `context_selector` agnóstico de contexto via `mapper.json` + `selector_rules`; prompts menores e mais focados no `sql_generator`; 100% de recall de views nas 27 execuções de estabilidade.
* **Negativas:** adiciona **1 chamada curta de LLM** em toda pergunta analítica (quando o contexto possui `mapper.json` e `>= 2` views), aumentando o consumo de cota diária BYOK e adicionando latência (~3,0 s de mediana no `gemini-3.5-flash-lite` free tier).
* **Riscos:**
  - *Variação entre rodadas por sampling do modelo:* o `gemini-3.5-flash-lite` ignora `temperature=0.0` (aviso da SDK: *"uses fixed sampling defaults"*), podendo oscilar em views extras ou formato do SQL. **Mitigação:** união determinística com `padroes_multiview` + `sql_anterior`, prompt conservador (prefere incluir uma view na dúvida) e expansão completa no `sql_corrector`.
  - *Aumento de latência sob jitter do provedor:* picos de API no provedor gratuito ampliam a cauda (`p95`). **Mitigação:** `mapper.json` enxuto (~1–2 linhas por view) e prefix caching estável em `[BASE_SQL_RULES + rules/core.md]`.

## Evidências Medidas (Latência e Estabilidade 3x)

Medições sobre o `dados.db` real (`FORMATO = 3`) usando `gemini-3.5-flash-lite`:

### Latência (antes vs. depois)

| Cenário | Execuções | Média E2E | Mediana (p50) | Acurácia |
|---|---:|---:|---:|---|
| Baseline Etapa 0 (`59a491f`, `dominios` no orquestrador, 13 reais) | 13 | `12,9 s` | `10,7 s` | 2/12 reais idênticos (16,7%) |
| Atual (`eval_acuracia.py`, 13 reais com `context_selector`) | 13 | `17,1 s` | `17,4 s` | 12/12 reais idênticos (100%, 5/5) |
| Atual (`eval_acuracia.py`, suíte completa 41 casos) | 41 | `12,5 s` | `11,3 s` | 38/41 cheia + 3/3 revalidados (5/5) |
| Custo isolado do nó `context_selector` (rodada 3x) | 27 | `5,4 s` | `3,0 s` | mín `0,86 s` · máx `24,6 s` (jitter free tier) |

### Estabilidade 3x (9 perguntas reais × 3 rodadas = 27 execuções no `BIAgent`)

Perguntas testadas: `REAL-01`, `REAL-02`, `REAL-05`, `REAL-07`, `REAL-08`, `REAL-09`, `REAL-11`, `REAL-12`, `REAL-13`.

- **Recall de views selecionadas:** **27/27 (100%)** — nenhuma execução omitiu uma view necessária.
- **Conjunto de views idêntico nas 3 rodadas:** **7/9 (77,8%)** (`REAL-01`, `REAL-02`, `REAL-05`, `REAL-09`, `REAL-11`, `REAL-12`, `REAL-13`). Nas 2 variações (`REAL-07` e `REAL-08`), o seletor apenas incluiu views extras de forma conservadora (0 omissões), e todas as 3 rodadas passaram na validação de dados.
- **Acurácia Layer 1 consistente (3/3 corretas):** **8/9 perguntas (24/27 execuções)**. Em `REAL-13` (no `BIAgent` isolado, sem a reescrita do Orquestrador), as 3 rodadas selecionaram as mesmas 3 views e devolveram de forma estável `0` pesquisa + `3` projetos do SRC + `3` orientações, mas omitiram `GROUP BY natureza` (agrupando Ensino e Extensão do SRC em uma linha única) — comportamento já ausente no fluxo E2E com Orquestrador (`5/5` no `eval_acuracia.py`).
- **Dados idênticos (mesmas linhas e colunas) nas 3 rodadas:** **6/9** (`REAL-01`, `REAL-02`, `REAL-05`, `REAL-08`, `REAL-11`, `REAL-12`); em `REAL-07` e `REAL-09` os valores-chave foram idênticos e corretos 3/3, variando apenas em colunas adicionais ou nível de detalhamento (ex.: 4 linhas vs 2 linhas mantendo `188` e `4`).

## Referências
* [ADR 0009: Embeddings Locais Gerados na Publicação do `dados.db`](./ADR-0009-embeddings-locais-no-dados-db.md)
* [ADR 0010: Contexto da Conversa até o Gerador de SQL](./ADR-0010-contexto-da-conversa-no-gerador-de-sql.md)
* `Adito/app/backend/nucleo/agents/bi_agent/nodes/context_selector.py` (`select_views_with_mapper`, `format_mapper_selector_rules`)
* `Adito/app/contexts/pesquisa-extensao-ifes/mapper.json`
* `Adito/docs/stories/US-BI-03_mapper-inversao-grafo-context-selector-llm.md` (EPIC-23)
