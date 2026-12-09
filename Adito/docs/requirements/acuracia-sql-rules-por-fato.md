# Requirements — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito

**Status:** REQUIREMENTS_READY  
**Discovery de origem:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` (`PROBLEM_READY`)  
**Classificacao de Processo:** NORMAL PROCESS  
**Branch:** `feat/acuracia-sql-rules-por-fato`

---

## Intent Summary

Garantir que o Adito gere SQL exato, consistente e auditável sobre as 8 views analíticas do IFES — e comunique respostas claras e transparentes ao usuário — através de 6 etapas incrementais (`1`, `2A`, `2B`, `3`, `4` e `5`) + Etapa 0 de baseline, com 1 commit por etapa e parada obrigatória para teste manual entre etapas.

---

## Functional Requirements

### Etapa 0 — Baseline Real *(sem commit)*
- **FR01** — Executar rodada de baseline sobre `development` (antes das alterações de código/DDL) com a bateria de **13 perguntas reais** definidas pela usuária, preservando o relatório em `Adito/app/data/reports/` para comparação posterior.

### Etapa 1 — Fundação de Dados: Views, `FORMATO = 3` e `make db` *(Commit 1)*
- **FR02** — Atualizar `Adito/scripts/sql/04_fatos_views.sql` para:
  - renomear o fallback de `agencia_financiadora` em `vfact_orientacao_bolsa_resolved` de `'Recurso Institucional Ifes'` para `'Sem Agência Financiadora'`;
  - adicionar a coluna `natureza` (`COALESCE(nat.nome, 'Não Informado')` via `LEFT JOIN natureza nat ON a.id_natureza = nat.id`) em `vfact_extensao_equipe_execucao_resolved` e `vfact_extensao_participacao_resolved`;
  - adicionar a coluna derivada `categoria_bolsa_produtividade` (`'PQ'`, `'DT'`, `'Apoio Técnico'`, `'Sem Bolsa'`) em `vfact_pesquisador_curriculo_resolved`, mantendo `bolsa_produtividade` com o texto detalhado original.
- **FR03** — Atualizar `Adito/app/contexts/pesquisa-extensao-ifes/views.json` (`grupos_pesquisa` e `grupos_externos` em `multi_valor_columns` de `vfact_projeto_pesquisa_resolved`; `campus` em `multi_valor_columns` de `vfact_extensao_participacao_resolved`; descrições refletindo `natureza`, `categoria_bolsa_produtividade`, `"Ações"` e `"Equipe de Execução"`), atualizar `FORMATO = 3` em `Adito/app/src-tauri/src/dados.rs` e incluir geração de embeddings locais (`gerar_embeddings_dados.py`) no alvo `make db` do `Makefile` (com flag `SEM_EMBEDDINGS=1` opcional e alvo dedicado `make db-embeddings`), mantendo testes ETL/core/Tauri verdes.

### Etapa 2A — Rules por Fato, Dicionário Semântico & Auditoria de Contradições *(Commit 2 · sem alterar a ordem do grafo nem adicionar chamada de LLM)*
- **FR04** — Substituir `rules.md` único (por `domains`) no contexto `pesquisa-extensao-ifes` por `rules/core.md` + 8 arquivos `rules/<view>.md` e `semantic_dictionary.json`, mantendo retrocompatibilidade em `core/contexts.py` para contextos que utilizem `rules.md` único ou `sinonimos.json`.
- **FR06** — Remover cargos/papéis genéricos (`professor`, `professora`, `professores`, `docente`, `docentes`, `servidor`, `servidores`, `funcionario`, `funcionarios`, `discente`, `discentes`, `aluno`, `alunos`, `estudante`, `estudantes`, `coordenador`, `orientador`, `membro`, `participante`) da busca semântica cega do `value_resolver.py` (`PALAVRAS_VAZIAS`), resolvendo papéis exclusivamente via `semantic_dictionary.json` e `rules/`.
- **FR07** — Corrigir integralmente `examples.json` para refletir 100% das novas rules e auditar/corrigir contradições em todos os arquivos utilizados no fluxo de resposta (`sql_validator.py`, `value_resolver.py`, `tool.py`, `core/contexts.py`, `agents/config.py`, `ExplorarDadosView.vue`).

### Etapa 2B — `mapper.json` Leve, Inversão do Grafo & LLM Curto no `context_selector` *(Commit 3 · Opção B isolada)*
- **FR05** — Criar `mapper.json` leve (aprovado previamente pela usuária), desacoplar o Orquestrador dos `dominios` legados e reordenar o grafo do `bi_agent` para **`value_resolver` → `context_selector` → `query_extractor` → `sql_generator`**:
  - `value_resolver` roda primeiro (local, sem LLM) e fornece evidências reais do banco (valores e `id_pessoa` + views onde existem);
  - `context_selector` executa uma chamada curta de LLM recebendo `mapper.json` leve + evidências do `value_resolver` + `sql_anterior`, combinada por união conservadora com os `padroes_multiview` de `semantic_dictionary.json`, preservando fallback para todas as 8 views no `sql_corrector`;
  - `query_extractor` roda depois e prioriza os exemplos de `examples.json` aderentes às views selecionadas.

### Etapa 3 — Busca Local de Pessoas (`local_search_columns` → `id_pessoa`) *(Commit 4)*
- **FR08** — Ativar busca local em SQLite sobre `local_search_columns` dentro do `value_resolver.py` (normalização sem acento + tolerância a erro de grafia/tokens) para:
  - quando houver **1 `id_pessoa` único** com alta confiança: injetar no prompt o `id_pessoa`, o nome canônico e as views exatas onde essa pessoa possui registros (alimentando `context_selector` e permitindo filtro `id_pessoa_* = <id>` sem expor `id_*` no `SELECT`);
  - quando houver **múltiplos `id_pessoa` (homônimos / ambiguidade)**: sinalizar explicitamente os candidatos encontrados (nomes completos + views) para evitar mistura silenciosa de pessoas distintas.

### Etapa 4 — Eval Atualizado & Prova de Ganho *(Commit 5)*
- **FR09** — Alinhar os 4 gabaritos desalinhados (`EVAL-01`, `EVAL-16`, `EVAL-19`, `EVAL-26`) e incorporar as 13 perguntas da Etapa 0 em `Adito/app/scripts/eval_dataset.json`, executando avaliação comparativa contra o baseline da Etapa 0.

### Etapa 5 — Qualidade da Resposta Final *(Commit 6 — última etapa)*
- **FR10** — Enviar ao `answer_from_rows` (`tool.py`) o resumo dos filtros aplicados (`explanation` do `sql_generator`) + novos `detect_caveats` (31% sem `campus` no Lattes; recorte de 93 currículos Lattes; `pesquisadores ativos` apenas no CNPq) e corrigir o caveat falso positivo de `ano` no Lattes (só disparar quando houver filtro ou agrupamento real por `ano`, não mera projeção no `SELECT`).
- **FR11** — Substituir a resposta seca de `0` linhas em `tool.py` por mensagem diagnóstica determinística em Python (incluindo `detect_caveats` aplicáveis e possíveis valores/nomes próximos, sem chamada extra de LLM) e propagar erros de API/provedor (ex.: `503`) no `mcp_tool_node` para `llm_error_message` em vez de engoli-los como *"Não consegui formular uma resposta."*.
- **FR12** — Ampliar `PREVIEW_ROWS` (ex.: de `5` para `15` linhas compactas dentro do teto `MAX_MESSAGE_CHARS = 1500`) para dar suporte a follow-ups sobre itens além da 5ª linha.

---

## Business / Domain Rules

- **BR01 (Escada Ação × Projeto):**
  - `"ação"` / `"ação do SRC"` → toda `vfact_extensao_acao_resolved` (`COUNT(DISTINCT id_acao)`, sem filtrar `natureza`);
  - `"ação de extensão"` → `natureza LIKE 'Extensão'`;
  - `"ação de <natureza>"` → `natureza LIKE '<natureza>'`;
  - `"projeto"` *(sem especificar "de pesquisa" nem "de extensão")* → `UNION ALL` entre `vfact_projeto_pesquisa_resolved` e `vfact_extensao_acao_resolved WHERE tipo_acao LIKE 'Projeto' GROUP BY natureza` (separando Pesquisa, Extensão, Ensino, Desenv. Institucional; sem soma automática em `_resumo_somas_numericas`);
  - `"projeto de pesquisa"` → apenas `vfact_projeto_pesquisa_resolved` (sem ramo morto no SRC);
  - `"projeto de extensão"` → `natureza LIKE 'Extensão' AND tipo_acao LIKE 'Projeto'`.
- **BR02 (Financiamento e Agências):**
  - Pesquisa (`vfact_orientacao_bolsa_resolved`): `"financiado/pago pelo IFES"` / `"agência IFES"` → `agencia_financiadora = 'Instituto Federal do Espírito Santo'` (+ `modalidade = 'BOLSISTA'` para bolsas/valores); orientações sem financiador usam `'Sem Agência Financiadora'`.
  - Extensão (`vfact_extensao_acao_resolved`): `"recurso próprio"` / `"sem fomento"` → `orgao_fomento LIKE '%Recurso Próprio / Sem Fomento%'` (sem valores em R\$).
- **BR03 (Tríade Bolsistas × Bolsas × Orientações):**
  - `"bolsistas"` → pessoas distintas (`COUNT(DISTINCT id_pessoa_*)`: Pesquisa `modalidade = 'BOLSISTA'` + Equipe de Execução `papel_membro LIKE '%BOLSISTA%'`; PQ/DT só quando pedido);
  - `"bolsas"` / `"concessões de bolsa"` → `COUNT(DISTINCT id_orientacao)` com `modalidade = 'BOLSISTA'`;
  - `"orientações"` → `BOLSISTA + VOLUNTARIO`.
- **BR04 (Pesquisadores, Titulação, `PQ`/`DT` e Armadilha dos 93 Currículos):**
  - `"pesquisadores"` *(contagem geral, sem filtro de "ativos")* → padrão em 3 linhas (`Total Único CNPq + Lattes`, `Pesquisadores em Grupos (CNPq)`, `Pesquisadores com Currículo (Lattes)`); `"pesquisadores ativos"` → apenas CNPq (`papel_membro LIKE 'Pesquisador' AND flag_ativo = 1`) + caveat sobre Lattes;
  - `"Doutorado"` → `IN ('Doutorado', 'Pós-Doutorado')`; `"Mestrado"` → `IN ('Mestrado', 'Mestrado profissional')`;
  - `"bolsa DT"` / `"bolsa PQ"` → filtrar pela nova coluna `categoria_bolsa_produtividade = 'DT'` / `'PQ'`;
  - **Proibição estrutural:** nunca usar `vfact_pesquisador_curriculo_resolved` (93 pessoas) como tabela-base em `INNER JOIN` para contar/listar pessoas de outras bases (usar `LEFT JOIN` a partir da base principal).
- **BR05 (Matriz de Papéis por `id_pessoa_*`):**
  - Sempre usar **`id_pessoa_*`** em `WHERE` (quando resolvido), `JOIN`, `GROUP BY` e `COUNT(DISTINCT ...)`, e colunas de `nome` apenas para exibição no `SELECT` (ou fallback `LIKE`):
    - **`professor` / `docente`:** `projeto_pesquisa.id_pessoa_coordenador`, `orientacao_bolsa.id_pessoa_orientador`, `extensao_acao.id_pessoa_coordenador`, `grupo_pesquisa_membro.id_pessoa_membro` (`papel_membro LIKE 'Pesquisador'`), `producao_cientifica.id_pessoa_autor`, `equipe_execucao.id_pessoa_membro` (`papel_membro LIKE 'PROFESSOR%'` ou `vinculo = 'Servidor'`).
    - **`servidor` / `funcionário`:** `equipe_execucao.id_pessoa_membro` (`vinculo = 'Servidor'`); nas demais views, papéis institucionais correspondentes (`coordenador`, `orientador`, `Pesquisador`/`Técnico`) + caveat de ausência de cadastro de RH.
    - **`discente` / `aluno` / `estudante`:** `orientacao_bolsa.id_pessoa_orientado`, `equipe_execucao.id_pessoa_membro` (`vinculo = 'Aluno'`), `grupo_pesquisa_membro.id_pessoa_membro` (`papel_membro LIKE 'Estudante'`), `participacao.id_pessoa_participante` (em atividades/cursos).
- **BR06 (Participação em Projetos/Ações de Extensão):** perguntas como *"Quantas pessoas participaram de projetos de extensão?"* não devem se restringir a `vfact_extensao_participacao_resolved` — devem apresentar **separado** deixando claro **Público Atendido** (`participacao`) e **Equipe de Execução** (`equipe_execucao`), aplicando o filtro de `natureza` e `tipo_acao` direto em cada view.
- **BR07 (Grão da Equipe de Execução):** em `vfact_extensao_equipe_execucao_resolved`, 1 ação possui múltiplas sub-atividades (`id_atividade`) — contar projetos/ações distintos via **`COUNT(DISTINCT id_acao)`**, reservando `COUNT(*)`/`COUNT(DISTINCT id_membro_equipe)` apenas para contagem de atividades/vínculos.
- **BR08 (Termos Genéricos e Rankings — Caminho 1):** perguntas com `"maior relevância"`, `"maior impacto"`, `"mais se destacam"` ou `"top N"` exigem sempre `GROUP BY id_pessoa_*` + colunas objetivas lado a lado + `ORDER BY metrica DESC` (proibido `ORDER BY nome ASC LIMIT N` ou criação de pontuação/score artificial), explicando o critério na resposta.
- **BR09 (Expressões Temporais e 3 Faixas de Estado — em `rules/core.md`):**
  - **Histórico completo *(padrão — inclui vigentes E encerrados)*:** presente neutro (*"tem"*, *"existem"*, *"coordena"*) e passado aberto (*"já fez"*, *"já teve"*, *"coordenou"*, *"ao todo"*).
  - **Somente vigentes / ativos agora:** apenas com marcador explícito (*"hoje"*, *"atualmente"*, *"ativos"*, *"vigentes"*, *"em andamento"*, *"em execução"*, *"neste momento"*, *"atuais"*), testando início **e** fim (`data_inicio <= fim AND (data_fim >= inicio OR data_fim IS NULL)`) e excluindo cancelados/egressos.
  - **Somente encerrados / passados (excluindo vigentes):** apenas com marcador explícito (*"já encerrados"*, *"concluídos"*, *"finalizados"*, *"egressos"*, *"ex-membros"* → `data_fim < date('now')` ou `flag_ativo = 0` no CNPq).
  - **Anos dinâmicos:** `"no último ano"` = `ano_atual - 1`; `"último ano disponível"` = `MAX(ano)` com trava `ano <= ano_atual`; `"nos últimos N anos"` inclui o ano corrente; sempre incluir a coluna `ano` no `SELECT` quando resolver anos dinâmicos.
- **BR10 (Nomenclatura Amigável nas Respostas):**
  - `vfact_extensao_acao_resolved` (sem filtro de `natureza`) → **"Ações"** (nunca *"Ações de Extensão"* nem *"Ações de Extensão/Ensino"*);
  - `vfact_extensao_equipe_execucao_resolved` → **"Equipe de Execução"** (nunca *"Equipe de Extensão"*);
  - Substituir o jargão fixo `"frente"` por aliases dinâmicos naturais conforme a pergunta (`tipo_atuacao` em histórico de pessoa, `categoria` em projetos/bolsistas/panorama, `origem` quando compara bases), garantindo inclusão desses aliases em `_HETEROGENEOUS_GROUP_COLS` no `tool.py`.

---

## Blueprint dos Arquivos Semânticos *(para revisão e aprovação da usuária)*

### A. `Adito/app/contexts/pesquisa-extensao-ifes/mapper.json` *(índice leve lido pelo `context_selector` dentro do `bi_agent`)*
Cada uma das 8 entradas conterá: `view`, `nome_amigavel`, `grao`, `descricao_curta`, `termos_usuario`, `rule_file`, `joins_permitidos`:

| View | Nome amigável | Grão (`1 linha =`) | Joins permitidos |
|---|---|---|---|
| `vfact_extensao_acao_resolved` | Ações | 1 ação cadastrada no SRC (`id_acao`) | `id_acao` (equipe/participação); `id_pessoa_coordenador` via CTE (outras bases) |
| `vfact_extensao_equipe_execucao_resolved` | Equipe de Execução | 1 vínculo em atividade de ação do SRC (`id_membro_equipe`) | `id_acao`/`id_atividade` (SRC); `id_pessoa_membro` via CTE (outras bases) |
| `vfact_extensao_participacao_resolved` | Público Atendido | 1 inscrição/participação em atividade do SRC (`id_participacao`) | `id_acao`/`id_atividade` (SRC); `id_pessoa_participante` via CTE (outras bases) |
| `vfact_projeto_pesquisa_resolved` | Projetos de Pesquisa | 1 projeto de pesquisa não sigiloso (`id_projeto`) | `id_projeto` (bolsas/orientações); `id_pessoa_coordenador` via CTE (outras bases) |
| `vfact_orientacao_bolsa_resolved` | Bolsas e Orientações | 1 concessão de orientação ou bolsa (`id_orientacao`) | `id_projeto` (projetos de pesquisa); `id_pessoa_orientador`/`id_pessoa_orientado` via CTE |
| `vfact_producao_cientifica_resolved` | Produção Científica | 1 autoria de obra no Lattes (`id_producao` + `id_pessoa_autor`) | `id_pessoa_autor` via CTE (demais bases) |
| `vfact_pesquisador_curriculo_resolved` | Currículos de Pesquisadores | 1 pesquisador com Lattes baixado (`id_pessoa_pesquisador`, 93 pessoas) | Apenas `LEFT JOIN` por `id_pessoa_pesquisador` a partir de outra base (nunca `INNER JOIN` base) |
| `vfact_grupo_pesquisa_membro_resolved` | Grupos de Pesquisa | 1 vínculo de membro em grupo CNPq (`id_membro_grupo`) | `id_pessoa_membro` via CTE (demais bases) |

### B. `Adito/app/contexts/pesquisa-extensao-ifes/semantic_dictionary.json`
Estruturado em **3 seções enxutas** *(regras temporais ficam exclusivamente em `rules/core.md`)*:
1. **`padroes_multiview`**: padrões que exigem múltiplas views (`projetos_geral` → `projeto_pesquisa` + `extensao_acao`; `bolsistas_geral` → `orientacao_bolsa` + `equipe_execucao`; `pesquisadores_geral` → `grupo_pesquisa_membro` + `pesquisador_curriculo`; `participacao_extensao` → `participacao` + `equipe_execucao`; `coordenadores_geral`; `voluntarios_geral`; `parcerias`; `panorama`; `historico_pessoa`; `quem_trabalha_tema`).
2. **`sinonimos_valores`** *(escopados por view/coluna, com masculino/feminino e singular/plural)*:
   - Evolução do `sinonimos.json` atual + **IC/IT** (`iniciação científica`/`IC` → `pibic`, `pibic_em`, `pibic_jr`, `pibic_af`, `pivic`; `iniciação tecnológica`/`IT` → `pibiti`, `piviti`; `ações afirmativas` → `pibic_af` escopado em `vfact_orientacao_bolsa_resolved.programa_fomento`; `iniciação voluntária` → `pivic`, `piviti`);
   - **Financiamento/Fomento:** `financiado/pago pelo IFES` → `'Instituto Federal do Espírito Santo'`; `PAEX` → `'PAEX-IFES'`; `fundação de amparo` → `'FAPES'`; `recurso próprio`/`sem fomento` → `'Recurso Próprio / Sem Fomento'`; `fomento externo`;
   - **Titulação e Produtividade:** `Doutorado`/`doutor(es)/doutora(s)` → `['Doutorado', 'Pós-Doutorado']`; `Mestrado`/`mestre(s)` → `['Mestrado', 'Mestrado profissional']`; `bolsa DT` → `categoria_bolsa_produtividade = 'DT'`; `bolsa PQ` → `'PQ'`;
   - **Produção Científica:** `software(s)`/`programa(s) de computador` → `['PROGRAMA_COMPUTADOR', 'SOFTWARE_SEM_PATENTE']`; `software registrado` → `'PROGRAMA_COMPUTADOR'`; `patente(s)` → `'PATENTE'`; `livro(s) publicado(s)` → `'LIVRO_PUBLICADO'`; `capítulo(s) de livro` → `'CAPITULO_LIVRO'`;
   - **Equipe de Execução (`papel_membro`, com feminino e plurais):** `curricularização`/`atividade curricular` → `'ALUNO(A) EM ATIVIDADE CURRICULAR'`; `monitor/monitora/monitores/monitoras` → `'MONITOR(A)'`; `palestrante/palestrantes` → `'PALESTRANTE'`; `instrutor/instrutora/instrutores/instrutoras` → `'INSTRUTOR(A)'`; `organizador/organizadora/organizadores/organizadoras` → `'ORGANIZADOR(A)'`; `colaborador/colaboradora/colaboradores/colaboradoras` → `'COLABORADOR(A)'`; `tutor/tutora/tutores/tutoras` → `'TUTOR(A)'`;
   - **Situações, Gerenciamento e Nível:** `parecer_diretoria` (`recusados`/`indeferidos` → `'RECUSADO'`, `rascunho`/`salvos` → `'SALVO'`); `gerenciamento` (`reitoria` → `'REITORIA'`, `independente`/`fluxo contínuo` → `'INDEPENDENTE'`); `situacao_participante` (`cursando`/`reprovado(s)`/`aprovado(s)`); `nivel_treinamento_aluno` (`ensino técnico`/`nível médio` → `'ENSINO_MEDIO_2O_GRAU'`, `superior`/`graduando(s)` → `'GRADUACAO'`, `pós-graduação` → `['ESPECIALIZACAO', 'MESTRADO']`).
3. **`papeis_pessoa`**: a Matriz de Papéis por **`id_pessoa_*`** definida em `BR05` (`professor/docente`, `servidor/funcionário`, `discente/aluno/estudante`, `extensionistas`).

### C. `Adito/app/contexts/pesquisa-extensao-ifes/rules/core.md` *(~30–35 linhas fixas no topo do prompt)*
- Regra de campus (`"no campus"`/`"aqui"` → Serra; `"no IFES"` → todos; campus único `LIKE 'Serra'` vs multivalor `LIKE '%Serra%'` nas 3 views do SRC).
- Expressões temporais (`BR09`, incluindo trava `ano <= ano_atual` e projeção da coluna `ano` em anos dinâmicos).
- Filtro de pessoas (`id_pessoa_* = <id>` quando resolvido pelo `value_resolver`, `LIKE` por partes como fallback; nunca misturar homônimos).
- Regras de saída: nunca expor `id_*`/`codigo_*`/`processo`/`doi`/`issn_isbn`/`id_lattes` sem pedido; sem `NULL` textual em `UNION ALL`; `'Não Informado'` vs `NULL` real; aliases naturais dinâmicos (`categoria`/`tipo_atuacao`/`origem`) em vez de `"frente"`; nomenclatura **"Ações"** e **"Equipe de Execução"**.
- Rankings e termos subjetivos (`BR08`: `GROUP BY` + métricas objetivas lado a lado + `ORDER BY metrica DESC`, nunca ordem alfabética nem score inventado).
- Cruzamentos universais: proibido `INTERSECT`/`EXCEPT`; sempre agregar cada lado em CTE por `id_pessoa_*` antes de `JOIN` entre bases; **armadilha dos 93 currículos** (`BR04`); projetos sigilosos já excluídos.

### D. Os 8 arquivos `Adito/app/contexts/pesquisa-extensao-ifes/rules/<view>.md` *(~25–35 linhas cada; estrutura fixa: O que representa/Grão → Colunas críticas → Regras inquebráveis → Joins)*
1. **`vfact_extensao_acao_resolved.md`**: alerta explícito que contém 4 naturezas (`Extensão`, `Ensino`, `Pesquisa`, `Desenv. Institucional`) e nome amigável **"Ações"**; escada `"ação"` vs `"ação de extensão"` vs `"projeto"` (`tipo_acao LIKE 'Projeto'`) vs `"projeto de extensão"`; `campus` e `orgao_fomento` multivalor (`LIKE '%...%'`); sem `data_fim` nem R\$.
2. **`vfact_extensao_equipe_execucao_resolved.md`**: nome amigável **"Equipe de Execução"**; alerta das 4 naturezas (agora com coluna `natureza` direta); **grão `id_atividade`** (`COUNT(DISTINCT id_acao)` para projetos/ações vs `COUNT(*)` para atividades/vínculos; exibir `nome_atividade` ao listar atividades); `campus` multivalor; `vinculo` (`Aluno`/`Servidor`/`Convidado`) e `papel_membro` em caixa alta.
3. **`vfact_extensao_participacao_resolved.md`**: público atendido/inscritos; alerta das 4 naturezas (com coluna `natureza` direta); `campus` multivalor; `flag_certificado`, `flag_aprovado`, `situacao_participante`, `carga_horaria`, `ano_participacao`; diferença explícita para `equipe_execucao` (`BR06`).
4. **`vfact_projeto_pesquisa_resolved.md`**: apenas SigPesq (`"projeto de pesquisa"`, sem ramo no SRC); `origem_registro` (`CADASTRO_COMPLETO_SIGPESQ` vs `INFERIDO_DE_ORIENTACAO` com datas `NULL`); `natureza_projeto`, `parecer_diretoria`/`flag_aprovado`; multivalor `; ` em `grupos_pesquisa`, `grupos_externos`, `parceiros_demandantes`; `campus` único (`LIKE 'Serra'`).
5. **`vfact_orientacao_bolsa_resolved.md`**: tríade `"bolsistas"` (`COUNT(DISTINCT id_pessoa_orientado)`), `"bolsas"` (`modalidade = 'BOLSISTA'`) e `"orientações"` (`BOLSISTA + VOLUNTARIO`); `agencia_financiadora` (`'Instituto Federal do Espírito Santo'` vs `'Sem Agência Financiadora'`); `programa_fomento` minúsculas com `_`; `duracao_meses` vs `duracao_meses_efetiva`; `investimento_total_estimado` (desconta cancelamentos) vs `investimento_previsto_original` (sempre usar alias com `"estimado"`); cancelamentos antecipados; sem coorientadores.
6. **`vfact_producao_cientifica_resolved.md`**: grão autoria → **obras únicas sempre `COUNT(DISTINCT id_producao)`** (nunca `SUM(flag_obra_unica)` com filtros); tipos (`tipo_macro_producao`, `subtipo_producao`, flags); autoria única vs coautoria; `ano IS NULL` e trava `ano <= ano_atual`; sem `grande_area`; vínculo Ifes vs externos; `campus` único.
7. **`vfact_pesquisador_curriculo_resolved.md`**: **alerta de cobertura (93 currículos)** e proibição de ser base de `INNER JOIN`; `titulacao` (`Doutorado`+`Pós-Doutorado`, `Mestrado`+`Mestrado profissional`); `categoria_bolsa_produtividade` (`PQ`/`DT`/`Apoio Técnico`/`Sem Bolsa`) + `bolsa_produtividade` detalhada; multivalor `; ` em `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas`; link Lattes só quando pedido; sem coluna de ano; `campus` único.
8. **`vfact_grupo_pesquisa_membro_resolved.md`**: **grupos distintos `COUNT(DISTINCT id_grupo_pesquisa)`** e **pessoas distintas `COUNT(DISTINCT id_pessoa_membro)`**; `situacao_grupo LIKE 'CERTIFICADO%'`; `papel_membro` só tem `'Pesquisador'`, `'Estudante'`, `'Técnico'` (nunca `'Professor'`); `flag_ativo = 1` / `flag_lider = 1`; padrão `"pesquisadores"` solto em 3 linhas (`BR04`); `campus` único.

### E. Arquivos Auditados Contra Contradições na Etapa 2 (`FR07`)
- `Adito/app/contexts/pesquisa-extensao-ifes/examples.json` (corrigir todos os exemplos que violam `BR01`–`BR10` e adicionar exemplos de cruzamento multi-fato, `GROUP BY natureza`, `categoria_bolsa_produtividade`, papéis de pessoa e `LEFT JOIN` com `pesquisador_curriculo`).
- `Adito/app/backend/nucleo/agents/bi_agent/nodes/sql_validator.py` (atualizar/remover `check_tipo_acao_projeto_guard`, mover `vfact_extensao_participacao_resolved` para fora de `_SINGLE_CAMPUS_VIEWS`, revisar referências legadas).
- `Adito/app/backend/nucleo/agents/bi_agent/nodes/value_resolver.py` (incluir `vfact_extensao_participacao_resolved` em `_MULTI_CAMPUS_VIEWS`, adicionar cargos genéricos em `PALAVRAS_VAZIAS`, ler `semantic_dictionary.json`).
- `Adito/app/backend/nucleo/agents/bi_agent/graph.py` e `nodes/query_extractor.py` (nova ordem `value_resolver → context_selector → query_extractor → sql_generator` e priorização de exemplos pelas views selecionadas).
- `Adito/app/backend/nucleo/agents/bi_agent/nodes/context_selector.py` (migrar de `domains` para seleção de `views` via LLM curto com `mapper.json` + evidências do `value_resolver` + `semantic_dictionary.json` + `sql_anterior`).
- `Adito/app/backend/nucleo/agents/bi_agent/tool.py` (alinhar rótulos `"Ações"`/`"Equipe de Execução"`, atualizar `_HETEROGENEOUS_GROUP_COLS` com `categoria`/`tipo_atuacao`/`origem`, revisar `detect_caveats` e `ANSWER_SYSTEM_PROMPT`).
- `Adito/app/backend/nucleo/core/contexts.py`, `agents/config.py`, `orchestrator/models.py`, `orchestrator/graph.py` (suporte a `rules/` por fato + remoção de `dominios` legados onde não forem mais usados + consistência com `BASE_SQL_RULES`).
- `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue` (alinhar nomes amigáveis das views `"Ações"` e `"Equipe de Execução"`).

---

## Non-Functional Requirements

- **NFR01 (Eficiência de Tokens):** `fastembed`, `value_resolver`, `local_search_columns`, `query_extractor`, `sql_validator` e diagnóstico de `0` linhas rodam 100% localmente (0 tokens de API); o `context_selector` realiza 1 chamada curta e padronizada de LLM com o `mapper.json` leve (`temperature=0.0`), compensada pela redução de views no `sql_generator` e queda de retries no `sql_corrector`; `[BASE_SQL_RULES + rules/core.md]` abrem o prompt do `sql_generator` de forma fixa (*prefix caching*).
- **NFR02 (Compatibilidade de Distribuição):** bump `FORMATO = 3` em `dados.rs` garantindo que versões antigas (`v0.2.0`, `FORMATO = 2`) recusem pacotes incompatíveis.
- **NFR03 (Segurança & LGPD):** preservar integralmente `mode=ro`, `PRAGMA query_only=ON`, `set_authorizer`, `ReadPolicy`, bloqueio de `SELECT *`, `cpf`/`email`, `flag_sigilo` e ocultação de `id_*` no `SELECT` final.
- **NFR04 (Confiabilidade & Testabilidade):** 100% de recall na seleção de views sobre `examples.json` e `eval_dataset.json`, suíte automática de integridade semântica contra `dados.db`, e todas as suítes (`make test-etl`, `make test-core`, `make test-mcp`, `make test-tauri`) verdes.
- **NFR05 (Governança Incremental):** 1 commit limpo por etapa (Etapas 1, 2A, 2B, 3, 4 e 5 = 6 commits), com parada obrigatória para validação manual pela usuária no `make desktop` antes de iniciar a etapa seguinte.

---

## User Scenarios

### Main flow
1. Usuária pergunta em linguagem natural no chat (ex.: *"Quantos projetos e orientações o professor Paulo Sérgio Junior já teve no IFES?"*).
2. Orquestrador roteia para `bi_agent` (sem ler `mapper.json`); `value_resolver` + `local_search_columns` rodam primeiro localmente, resolvem `"Paulo Sérgio Junior"` para `id_pessoa = 7672` (`Paulo Sergio dos Santos Junior`) e informam em quais views ele existe.
3. `context_selector` faz chamada curta de LLM lendo `mapper.json` leve + evidências do `value_resolver` + `padroes_multiview` + `sql_anterior`, monta `core.md` + `rules/<view>.md` pertinentes, e `query_extractor` seleciona 2–4 exemplos priorizando essas views.
4. `sql_generator` gera SQL exato usando `id_pessoa_* = 7672`, `tipo_acao LIKE 'Projeto'` no SRC e `id_projeto` via orientações; `sql_validator` valida segurança, `EXPLAIN`, guards e valores; `execute_query` retorna os dados reais; `answer_from_rows` apresenta a resposta com nomenclatura amigável e recorte claro.

### Alternative / Error / Edge cases
- **Homônimos (`"Paulo Sérgio"` sem sobrenome):** `local_search_columns` detecta `id_pessoa = 7672` e `id_pessoa = 7673` e informa ambos os candidatos no prompt, impedindo soma silenciosa das duas pessoas.
- **Erro de grafia em nome (`"Tozato"` → `"Tozatto"`):** `local_search_columns` resolve com tolerância a typo para `id_pessoa` único de `Gabriel Tozatto Zago`.
- **View esquecida na Etapa 1 de seleção:** se o SQL falhar na validação, `sql_corrector` expande automaticamente para todas as 8 views e rules.
- **Consulta retorna `0` linhas (Etapa 5):** diagnóstico determinístico em Python apresenta `detect_caveats` e possíveis motivos/termos próximos sem chamada extra de LLM.
- **Erro `503` / indisponibilidade do provedor (Etapa 5):** `mcp_tool_node` traduz via `llm_error_message` e informa claramente instabilidade do provedor.

---

## Assumptions

- **A01** — A base local `Adito/app/data/dados.db` (e sua cópia em `~/.local/share/br.edu.ifes.leds.adito/dados.db`) contém a carga completa com Lattes para validação de cada etapa.
- **A02** — Os arquivos `rules/<view>.md` e `mapper.json` permanecem compactos (~25–35 linhas por fato; 1–2 linhas por fato no mapper) para manter o consumo de tokens abaixo ou igual ao atual.

## Out of Scope

- Renomear `vfact_extensao_*` no DDL.
- *Semantic Router* por embedding (`domain_map.json`) e Glossário Dinâmico.
- Alterar `_resumo_somas_numericas` para somar `UNION ALL` de projetos.
- Alterações nos extratores/cruzamento do ETL (campus ausente no Lattes, datas de projetos inferidos, XML `ano = 2027`).

## Open Questions

Nenhuma pergunta bloqueante em aberto — aguardando apenas revisão e aprovação do blueprint dos arquivos e requisitos abaixo.

## Key Decisions Proposed

- **KD01:** Adotar **1 arquivo de rule por fato (`rules/core.md` + 8 `rules/<view>.md`) + `mapper.json` leve + `semantic_dictionary.json`** com seleção de views dentro do `bi_agent` na ordem **`value_resolver → context_selector (LLM curto com mapper.json) → query_extractor (priorizado pelas views) → sql_generator`**, sem `domains`, sem *Semantic Router* e sem atalhos condicionais no `context_selector`.
- **KD02:** Elevar `FORMATO = 2` → `3` em `dados.rs` na Etapa 1 para proteger usuários da `v0.2.0`.
- **KD03:** Manter diagnóstico de `0` linhas 100% determinístico em Python na Etapa 5 (custo zero de API).

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra ou ajustar o blueprint de qualquer arquivo (`mapper.json`, `semantic_dictionary.json`, `rules/core.md`, `rules/<view>.md`) antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Adotada **Opção B pura** no `FR05`/`NFR01`/`KD01` (sem atalhos condicionais no `context_selector`): Orquestrador não lê `mapper.json`; ordem no `bi_agent` passa a ser `value_resolver → context_selector (LLM curto com mapper.json) → query_extractor (priorizado pelas views) → sql_generator`.
- Regras das **3 faixas temporais** (*histórico padrão / vigentes explícito / encerrados explícito*) consolidadas em `BR09` e `rules/core.md` (removida seção `expressoes_temporais` do `semantic_dictionary.json`).
- Incorporados os 6 novos grupos de sinônimos reais do `dados.db` em `semantic_dictionary.json`, incluindo versões femininas e plurais dos papéis de `equipe_execucao` e `"ações afirmativas"` escopado em `vfact_orientacao_bolsa_resolved.programa_fomento` (confirmado 0 conflitos no SRC).
- Etapa 2 dividida em **Etapa 2A** (`FR04`/`FR06`/`FR07`) e **Etapa 2B** (`FR05`: `mapper.json` + inversão do grafo + chamada curta de LLM no `context_selector`) em commits separados para isolar risco e facilitar rollback pontual.

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
