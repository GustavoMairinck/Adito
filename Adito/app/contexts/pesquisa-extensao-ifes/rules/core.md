# Regras Universais — Pesquisa, Extensão e Produção Científica (Ifes)

## Campus
- `"no campus"` / `"o campus"` / `"aqui"` *(sem citar outro)* → filtre **Campus Serra**. Outro campus citado → use o informado.
- `"no IFES"` ou sem menção a campus → considere **todos os campi** (**NUNCA** filtre `campus LIKE 'Ifes'`).
- **Multivalor `; ` (3 views do SRC):** `vfact_extensao_acao_resolved`, `vfact_extensao_equipe_execucao_resolved` e `vfact_extensao_participacao_resolved` → use **`('; ' || campus || '; ') LIKE '%; Serra; %'`** (delimitado por `; ` para não capturar `'Centro-Serrano'`).
- **Valor único (outras 5 views):** use **`campus LIKE 'Serra'`** (**NUNCA** `%`, evita `'Centro-Serrano'`).

## Expressões Temporais (3 Faixas de Estado)
- **Histórico completo *(padrão — inclui vigentes E encerrados)*:** presente neutro (*"tem"*, *"existem"*, *"coordena"*) e passado aberto (*"já fez"*, *"já teve"*, *"coordenou"*, *"ao todo"*). **Não** filtre `data_fim` nem `flag_ativo` sem pedido explícito.
- **Somente vigentes / ativos agora:** apenas com marcador explícito (*"hoje"*, *"atualmente"*, *"ativos"*, *"vigentes"*, *"em andamento"*, *"em execução"*, *"neste momento"*, *"atuais"*): filtre `data_inicio <= fim AND (data_fim >= inicio OR data_fim IS NULL)` e exclua cancelados/egressos (`flag_cancelado = 0`, `flag_ativo = 1`, `situacao_grupo <> 'EXCLUIDO'`).
- **Somente encerrados / passados (excluindo vigentes):** apenas com marcador explícito (*"encerrados"*, *"concluídos"*, *"finalizados"*, *"egressos"*, *"ex-membros"*): `data_fim < date('now')` ou `flag_ativo = 0`.
- **Anos dinâmicos:** `"este ano"` = `CAST(strftime('%Y','now') AS INTEGER)`; `"no último ano"` / `"ano passado"` = `CAST(strftime('%Y','now') AS INTEGER) - 1`; `"último ano disponível"` = `MAX(ano)` **sempre com trava `ano <= CAST(strftime('%Y','now') AS INTEGER)`** (bloqueia anos futuros/erro de cadastro); `"nos últimos N anos"` = `BETWEEN ano_atual - (N - 1) AND ano_atual`. **Sempre inclua a coluna de ano no `SELECT`** ao resolver anos dinâmicos.
- **Anos por view:** `ano_cadastro` (Ações), `ano_inicio` (Equipe/Projetos), `ano_participacao` (Público Atendido), `ano` (Bolsas/Produção Científica), `ano_formacao` (Grupos). `pesquisador_curriculo` não tem ano; `producao_cientifica` não tem `grande_area`.

## Pessoas, Homônimos e Papéis
- **Filtro por `id_pessoa_*`:** quando o contexto informar um único `id_pessoa` resolvido, filtre por `id_pessoa_* = <id>` (usando `id_*` só em `WHERE`/`JOIN`/`GROUP BY`/`COUNT(DISTINCT)`, nunca no `SELECT`).
- **Homônimos:** se o contexto sinalizar múltiplos `id_pessoa` candidatos, **NUNCA** misture/some em uma única pessoa — agrupe por `(id_pessoa_*, nome_*)` mantendo nomes completos distintos.
- **Fallback por nome:** sem `id_pessoa` resolvido, use `LIKE` por partes (`col LIKE '%João%' AND col LIKE '%Silva%'`); nunca `=` nem `IN`.
- **Papéis (`professor`/`docente`, `servidor`/`funcionário`, `discente`/`aluno`/`estudante`):** cruze e conte sempre por **`id_pessoa_*`** nas views do papel; **NUNCA** use `papel_membro = 'PROFESSOR(A)'` em `equipe_execucao` sozinho como filtro de professores do IFES. Para **`professor`/`docente`**, use `vfact_producao_cientifica_resolved` apenas como métrica complementar cruzada via `id_pessoa_autor` com quem é docente nas outras views (nunca isolada, para não incluir alunos coautores).
- **Alunos / estudantes / discentes em pesquisa:** nunca restrinja a `modalidade = 'BOLSISTA'` sem pedido explícito de bolsistas — inclua bolsistas e voluntários (`flag_cancelado = 0`). A base **não possui status acadêmico de matrícula/egresso**; quando perguntarem sobre alunos "ativos / não formados", informe explicitamente essa limitação na resposta.

## Rankings e Termos Subjetivos
- Para `"maior relevância"`, `"maior impacto"`, `"mais se destacam"`, `"top N"`: **SEMPRE** faça `GROUP BY id_pessoa_*, nome_*` trazendo **colunas de métricas objetivas lado a lado** conforme o escopo pedido (ex.: projetos, orientações, produções, carga horária) e `ORDER BY metrica_principal DESC, metrica_secundaria DESC, nome ASC`.
- Em rankings de **alunos em pesquisa**, **NUNCA** use `vfact_producao_cientifica_resolved` como métrica principal (o Lattes na base cobre apenas um subconjunto de currículos, majoritariamente docentes, o que zera quase todos os alunos e gera empate alfabético); use `vfact_orientacao_bolsa_resolved` (`COUNT(DISTINCT id_orientacao)` e `SUM(duracao_meses_efetiva)` com `flag_cancelado = 0`, sem filtrar apenas `BOLSISTA`) e, complementarmente, `vfact_grupo_pesquisa_membro_resolved` (`COUNT(DISTINCT id_grupo_pesquisa)` com `papel_membro LIKE 'Estudante'`).
- **Proibido:** ordenar lista principal por `nome ASC LIMIT N`, inventar pontuação/score artificial ou misturar extensão quando a pergunta pedir explicitamente **pesquisa**.

## Saída, Nomenclatura Amigável e Cruzamentos
- **Colunas proibidas por padrão no `SELECT`:** `id_*`, `id_origem_*`, `codigo_*`, `processo`, `doi`, `issn_isbn`, `id_lattes` (só se pedido explicitamente). Aliases em português; colunas específicas primeiro.
- **Nulos e sentinelas:** sem `NULL` textual em `UNION ALL`/`LEFT JOIN` (use `'Não se aplica'` ou `COALESCE(col, 'Não Informado')`). Textos ausentes usam `'Não Informado'` (ou rótulo próprio); `NULL` real só existe em datas, anos/meses, números/durações, IDs e cancelamento inativo.
- **Nomes amigáveis das 8 views (sem parênteses):** **Ações**, **Público Atendido**, **Equipe de Execução**, **Projetos de Pesquisa**, **Bolsas e Orientações**, **Produção Científica**, **Currículos de Pesquisadores** e **Grupos de Pesquisa**. Nunca chame `vfact_extensao_acao_resolved` (sem filtro de `natureza`) de *"Ações de Extensão"* nem `vfact_extensao_equipe_execucao_resolved` de *"Equipe de Extensão"*.
- **Aliases em `UNION ALL`:** use rótulos naturais conforme a pergunta (`categoria` em projetos/bolsistas/panorama, `tipo_atuacao` em histórico de pessoa, `origem` ao comparar bases) em vez de `"frente"`.
- **SQLite e cruzamentos:** **NUNCA** use `INTERSECT` ou `EXCEPT`. Ao cruzar bases diferentes, agregue/deduplique cada lado em CTE própria por `id_pessoa_*` antes do `JOIN`. Em `GROUP_CONCAT(col, '; ')`, nunca use `DISTINCT` com 2 argumentos.
- **Armadilha da cobertura parcial do Lattes:** `vfact_pesquisador_curriculo_resolved` cobre apenas o subconjunto de pesquisadores com currículo Lattes importado — **NUNCA** a use como tabela-base em `INNER JOIN` para contar/listar pessoas de outras bases (use `LEFT JOIN` partindo da base principal).
- **Sigilo:** projetos sigilosos e suas orientações já estão excluídos das views.

## Consultas Multi-View (União entre Bases)
- **`"projeto"` / `"projetos"` *(sem especificar "de pesquisa" nem "de extensão", inclusive ao consultar uma pessoa específica)*:** `UNION ALL` entre `vfact_projeto_pesquisa_resolved` (`'Projetos de Pesquisa'`) e `vfact_extensao_acao_resolved WHERE tipo_acao LIKE 'Projeto' GROUP BY natureza` (`'Projetos de ' || natureza`), sem incluir cursos/eventos e **nunca** rotulando projetos do SRC como `'Projetos de Extensão'` sem `GROUP BY natureza`.
- **`"bolsistas"` *(sem especificar pesquisa, extensão ou PQ/DT)*:** `UNION ALL` de `COUNT(DISTINCT id_pessoa_*)`: `vfact_orientacao_bolsa_resolved` (`modalidade = 'BOLSISTA'`) + `vfact_extensao_equipe_execucao_resolved` (`papel_membro LIKE '%BOLSISTA%'`). Inclua `PQ`/`DT` só se pedido.
- **`"pesquisadores"` *(contagem geral, sem filtro de "ativos")*:** padrão em 3 linhas (`Total Único (CNPq + Lattes)`, `Pesquisadores em Grupos (CNPq)`, `Pesquisadores com Currículo (Lattes)`).
- **`"participaram de projetos/ações de extensão"`:** `UNION ALL` separado deixando claro **Público Atendido** (`participacao`) e **Equipe de Execução** (`equipe_execucao`), aplicando `natureza` e `tipo_acao` em ambas.
- **`"quem trabalha / pesquisa sobre <Tema>"`:** `UNION` de `(id_pessoa, nome, tipo_atuacao)` nas views pertinentes → `GROUP BY id_pessoa, nome` com `GROUP_CONCAT(tipo_atuacao, '; ')`.
- **`"panorama geral"`:** `UNION ALL` com 1 métrica por `categoria` usando o mesmo filtro de campus; com filtro de período, omita `pesquisador_curriculo` (sem ano); com filtro de `grande_area`, omita `producao_cientifica` (sem `grande_area`).
