# Regras de Negócio e Cruzamentos — Pesquisa, Extensão e Produção Científica (Ifes)

<!-- domain:core -->
## Regras Universais (valem para qualquer consulta)

| Termo / Cenário | Regra SQL exata |
|---|---|
| `"no campus"` / `"o campus"` / `"aqui"` *(sem citar outro)* | Filtre **Campus Serra**. |
| Outro campus citado pelo nome | Use o campus informado no lugar de Serra. |
| `"no IFES"` ou sem menção a campus | Considere **todos os campi** (**NUNCA** filtre `campus LIKE 'Ifes'`). |
| `campus` em `extensao_acao` ou `extensao_equipe_execucao` | Campo multivalor `; ` → use **`campus LIKE '%Serra%'`**. |
| `campus` nas outras 6 views | Valor único → use **`campus LIKE 'Serra'`** (**NUNCA** use `%`, evita `'Centro-Serrano'`). |
| `"hoje"` / `"este ano"` / `"ano passado"` | `date('now')` / `CAST(strftime('%Y','now') AS INTEGER)` / ano atual `- 1`. |
| `"até X"` / `"de X até Y"` | `<= X` / `BETWEEN X AND Y`. |
| `"já"` / `"ao todo"` / sem vigência | Histórico completo pela data ou ano de referência da view. |
| `"ativos"` / `"vigentes"` / `"em andamento"` em `[A, B]` | `data_inicio <= B AND (data_fim >= A OR data_fim IS NULL)` e exclua cancelados/egressos (`flag_cancelado = 0`, `flag_ativo = 1`, `situacao_grupo <> 'EXCLUIDO'`). |

- **SQLite 3 (8 views `vfact_*_resolved`):** **NUNCA** use `INTERSECT` ou `EXCEPT`. `LIKE` é case/acento-insensível (`_` é curinga de 1 char).
- **Nome de pessoa digitado:** use sempre `LIKE` por partes (`col LIKE '%João%' AND col LIKE '%Silva%'`). **NUNCA** use `=` nem `IN (...)`.
- **Colunas de saída (`SELECT`):** **NUNCA** selecione `id_*`, `id_origem_*`, `codigo_*`, `processo`, `doi`, `issn_isbn` ou `id_lattes` por padrão (use `id_*` só em `COUNT(DISTINCT)`, `JOIN` e `GROUP BY`; exiba apenas se pedido explicitamente). Aliases em português; colunas específicas primeiro.
- **União sem `NULL` textual:** em `UNION ALL` ou `LEFT JOIN`, **NUNCA** preencha texto com `NULL` — use `'Não se aplica'` ou `COALESCE(col, 'Não Informado')`.
- **Rankings:** exclua rótulos de ausência na categoria e use `ORDER BY metrica DESC, nome ASC`.
- **Sentinela vs. `NULL`:** texto ausente usa `'Não Informado'` (ou rótulo próprio da coluna). `NULL` real só existe em datas, anos/meses, números/durações, IDs e cancelamento quando `flag_cancelado = 0`.
- **Sigilo:** projetos sigilosos e orientações vinculadas já estão excluídos da base analítica.

<!-- domain:extensao -->
## Extensão (SRC)

### `vfact_extensao_acao_resolved` (grão: `id_acao`)
- **Ações (solto):** `COUNT(DISTINCT id_acao)` sem filtrar `natureza` nem `tipo_acao`.
- **Projetos de extensão:** filtre **APENAS** `natureza LIKE 'Extensão'` (quebre por `tipo_acao` quando útil). **NUNCA** filtre `tipo_acao = 'Projeto'`, exceto se o usuário pedir explicitamente *"do tipo projeto"*.
- **Ações de `<natureza>`:** `natureza LIKE '...'` (`'Extensão'`, `'Ensino'`, `'Pesquisa'`, `'Desenv. Institucional'`).
- **Tipo específico** (`curso`, `evento`, `programa`, `programa em rede`, `prestação de serviço`): filtre `tipo_acao`.
- **Relatório aprovado:** `flag_relatorio_aprovado = 1` | **Ações filhas:** `id_acao_pai IS NOT NULL` (ausente: `'Sem Ação Vinculante'`).
- **Fomento externo:** `orgao_fomento <> 'Recurso Próprio / Sem Fomento' AND orgao_fomento <> 'Não Informado'` (multivalor `; ` → `LIKE '%Termo%'`).
- **Limites:** `campus` é multivalor (`LIKE '%Serra%'`); não tem `data_fim` (use `data_cadastro`/`ano_cadastro`) nem valores em R$.

### `vfact_extensao_equipe_execucao_resolved` (grão: `id_membro_equipe`)
- Executores, organizadores, monitores, instrutores, palestrantes, tutores, bolsistas e voluntários de extensão.
- **Métricas:** vínculos = `COUNT(*)`; pessoas distintas = `COUNT(DISTINCT id_pessoa_membro)`. `campus` é multivalor (`LIKE '%Serra%'`).
- **Valores:** `vinculo` em `'Aluno'`, `'Servidor'`, `'Convidado'`; `papel_membro` em caixa alta (`'ALUNO(A) BOLSISTA'`, `'ALUNO(A) VOLUNTARIO'`, `'COORDENADOR(A)'`, etc.).
- **Não tem `natureza`:** para equipe de *"projetos de extensão"*, cruze com `vfact_extensao_acao_resolved` via `id_acao` filtrando `natureza LIKE 'Extensão'`.

### `vfact_extensao_participacao_resolved` (grão: `id_participacao`)
- Público atendido, inscritos, participantes, certificados (`flag_certificado = 1`), aprovação (`flag_aprovado = 1`), `situacao_participante` (`'Aprovado'`, `'Cursando'`, `'Reprovado'`) e `carga_horaria`.
- **Métricas:** participações = `COUNT(*)`; pessoas distintas = `COUNT(DISTINCT id_pessoa_participante)`.
- **Não tem `natureza`:** cruze com `vfact_extensao_acao_resolved` via `id_acao` para filtrar `natureza`, `orgao_fomento` ou `flag_relatorio_aprovado`.

### Regras do domínio Extensão
- **Extensionistas:** apenas executores — `vfact_extensao_acao_resolved` (`id_pessoa_coordenador`) + `vfact_extensao_equipe_execucao_resolved` (`id_pessoa_membro`), usando `UNION` (total único) ou `UNION ALL` rotulado (sem público atendido).
- **Cruzamento interno:** agregue/deduplique por `id_acao` (ou `id_atividade` entre equipe e participação) em CTE antes do `JOIN`.

<!-- domain:pesquisa -->
## Pesquisa Institucional e Bolsas (SigPesq)

### `vfact_projeto_pesquisa_resolved` (grão: `id_projeto`)
- Projetos de pesquisa no SigPesq (sigilosos já excluídos).
- **`natureza_projeto`:** `'PESQUISA_APLICADA'` ou `'PESQUISA_BASICA'` (ao filtrar/comparar naturezas, exclua `'Não Informado'`).
- **`parecer_diretoria`:** `'APROVADO'` (`flag_aprovado = 1`), `'RECUSADO'`, `'SALVO'`, `'APROVACAO_SOLICITADA'`.
- **`origem_registro`:** `'CADASTRO_COMPLETO_SIGPESQ'` (`flag_projeto_completo = 1`) vs. `'INFERIDO_DE_ORIENTACAO'` (`0`) — conte ambos por padrão (inferidos têm datas `NULL`).
- **Multivalor `; `:** `grupos_pesquisa`, `grupos_externos` e `parceiros_demandantes` (ausentes: `'Sem Grupo de Pesquisa Vinculado'`, `'Sem Grupo Externo Vinculado'`, `'Sem Parceiro Demandante'`).

### `vfact_orientacao_bolsa_resolved` (grão: `id_orientacao`)
- Orientações, bolsas, IC e planos de trabalho (sem coorientadores; projetos sigilosos já excluídos).
- **Modalidade e programa:** `modalidade` em `'BOLSISTA'` ou `'VOLUNTARIO'`. `programa_fomento` em minúsculas com `_` (`'pibic'`, `'pibic_em'`, `'pibic_jr'`, `'pibic_af'`, `'pibiti'`, `'pivic'`, `'piviti'`, `'propos'`, `'finep'`, `'jtc'`, `'picti'`) → filtre com `LOWER(programa_fomento) = '...'`.
- **Nível e ausências:** `nivel_treinamento_aluno` em maiúsculas (`'GRADUACAO'`, `'ENSINO_MEDIO_2O_GRAU'`, `'MESTRADO'`, `'ESPECIALIZACAO'`). Ausentes: `agencia_financiadora = 'Recurso Institucional Ifes'`, `titulo_edital = 'Sem Edital Vinculado'`.
- **Cancelamentos:** pessoas = `COUNT(DISTINCT id_pessoa_orientado)`; registros = `COUNT(DISTINCT id_orientacao)`; geral = `flag_cancelado = 1`; antes do prazo = `flag_cancelado = 1 AND data_cancelado IS NOT NULL AND data_fim IS NOT NULL AND julianday(data_cancelado) < julianday(data_fim)`.
- **Relatório e duração:** `flag_relatorio_enviado = 1`; duração média = `AVG(duracao_meses_efetiva)`.
- **Investimento (R$):** `SUM(investimento_total_estimado)` (já desconta cancelamentos); `investimento_previsto_original` (previsto integral); `valor_bolsa_mensal` (cota mensal).

### Cruzamento interno de Pesquisa
- `vfact_projeto_pesquisa_resolved` ⟷ `vfact_orientacao_bolsa_resolved` via `id_projeto`: agregue bolsas por `id_projeto` em CTE antes do `JOIN`; **NUNCA** some orientações como projetos.

<!-- domain:lattes -->
## Produção Científica e Currículo (Lattes)

### `vfact_producao_cientifica_resolved` (grão: `id_producao` + `id_pessoa_autor`)
- **Obras únicas:** `COUNT(DISTINCT id_producao)` (**NUNCA** use `SUM(flag_obra_unica)` com filtros). **Autorias:** `COUNT(*)`. **Autores:** `COUNT(DISTINCT id_pessoa_autor)`.
- **Tipos:** bibliográficas = `tipo_macro_producao IN ('ARTIGO_OU_EVENTO', 'LIVRO_OU_CAPITULO')`; periódicos = `flag_artigo_periodico = 1`; congressos = `subtipo_producao IN ('TRABALHO_COMPLETO_CONGRESSO', 'RESUMO_CONGRESSO', 'RESUMO_EXPANDIDO_CONGRESSO')`; livros/capítulos = `tipo_macro_producao = 'LIVRO_OU_CAPITULO'`; softwares/patentes = `flag_patente_software = 1` / `flag_software_sem_patente = 1`.
- **Autoria única vs. coautoria:** `GROUP BY id_producao HAVING COUNT(DISTINCT id_pessoa_autor) = 1` vs. `> 1`.
- **Ano ausente (`ano IS NULL`):** para incluir registros sem ano ao agrupar, use `COALESCE(CAST(ano AS TEXT), 'Sem Ano')`.

### `vfact_pesquisador_curriculo_resolved` (grão: `id_pessoa_pesquisador`)
- **Perfil:** `titulacao`, `flag_bolsista_produtividade = 1`, `bolsa_produtividade` (ausente: `'Sem Bolsa de Produtividade'`), `data_atualizacao_cv`.
- **Multivalor `; `:** `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas` → filtre sempre com `LIKE '%Termo%'`.
- **Link Lattes** *(só quando pedido)*: `'http://lattes.cnpq.br/' || id_lattes`.

### Vínculo Ifes vs. externos (ambas as views)
- Foco Ifes sem campus específico → exclua externos (`campus NOT LIKE 'Externo%'` ou `instituicao_vinculo LIKE '%Instituto Federal%Esp%rito Santo%'`). Externos usam `campus = 'Externo / Não Vinculado'`.

<!-- domain:cnpq -->
## Grupos de Pesquisa (CNPq DGP)

### `vfact_grupo_pesquisa_membro_resolved` (grão: `id_membro_grupo`)
- **Grupos distintos:** `COUNT(DISTINCT id_grupo_pesquisa)` (`GROUP BY id_grupo_pesquisa, nome_grupo`).
- **Pessoas distintas:** `COUNT(DISTINCT id_pessoa_membro)` (`GROUP BY id_pessoa_membro, nome_membro`). **Vínculos ativos:** `COUNT(*)` com `WHERE flag_ativo = 1`.
- **Situação:** certificados = `situacao_grupo LIKE 'CERTIFICADO%'` (inclui `'CERTIFICADO_NAO_ATUALIZADO'`); demais: `'EM_PREENCHIMENTO'`, `'EXCLUIDO'`.
- **Papéis e status:** `papel_membro` sempre com `LIKE` (`'Pesquisador'`, `'Estudante'`, `'Técnico%'`); `status_participacao` (`'ATIVO'`/`'EGRESSO'`); líderes = `flag_lider = 1`.
- **Pesquisadores (lista/total institucional):** use `papel_membro LIKE 'Pesquisador'` (`COUNT(DISTINCT id_pessoa_membro)`). **NUNCA** use `coordenador_nome` ou `nome_orientador` sozinho como "pesquisadores".
- **Ausentes:** `linhas_pesquisa = 'Sem Linha de Pesquisa Informada'`, `instituicoes_parceiras = 'Sem Instituição Parceira'`.

<!-- domain:transversal -->
## Roteamento Guarda-Chuva e Cruzamentos entre Domínios

| Termo na pergunta | Regra SQL exata |
|---|---|
| `projetos` / `iniciativas` *(solto)* | `UNION ALL` rotulado: `vfact_projeto_pesquisa_resolved` + **todas** as linhas de `vfact_extensao_acao_resolved` (**NUNCA** filtre `tipo_acao` nem `natureza`). |
| `projetos de pesquisa` | Contagem/listagem geral: `UNION ALL` (`vfact_projeto_pesquisa_resolved` + `vfact_extensao_acao_resolved WHERE natureza LIKE 'Pesquisa' AND tipo_acao LIKE 'Projeto'`). Com filtro exclusivo SigPesq (parecer, aplicada/básica, parceiros, grupos, bolsas): só `vfact_projeto_pesquisa_resolved`. |
| `coordenadores` *(solto)* | `UNION ALL` rotulado: `vfact_projeto_pesquisa_resolved` + `vfact_extensao_acao_resolved`. |
| `bolsistas` *(solto)* | `UNION ALL` de 2 frentes: `orientacao_bolsa WHERE modalidade = 'BOLSISTA'` + `extensao_equipe_execucao WHERE papel_membro LIKE '%BOLSISTA%'`. Inclua PQ (`pesquisador_curriculo WHERE flag_bolsista_produtividade = 1`) **só** se citarem `"produtividade"` ou `"PQ"`. |
| `voluntários` *(solto)* | `UNION ALL`: `orientacao_bolsa WHERE modalidade = 'VOLUNTARIO'` + `extensao_equipe_execucao WHERE papel_membro LIKE '%VOLUNTARIO%'`. |
| `empresas parceiras` / `parcerias` | `UNION ALL` rotulado: `parceiros_demandantes` (`projeto_pesquisa`) + `instituicoes_parceiras` (`grupo_pesquisa_membro`), sem rótulos de ausência. |
| `pesquisadores e coordenadores` *(2 papéis)* | **NUNCA** crie colunas paralelas misturando papéis; use `UNION ALL` rotulado listando cada papel em sua view correta. |
| `quem trabalha / pesquisa sobre <Tema>` | `UNION` de `(id_pessoa, nome, frente)` em `pesquisador_curriculo`, `projeto_pesquisa`, `grupo_pesquisa_membro` e `extensao_acao` → `GROUP BY id_pessoa, nome` com `GROUP_CONCAT(frente, '; ')` (**NUNCA** use `DISTINCT` com 2 args). |
| `panorama geral` | `UNION ALL` com 1 métrica/frente e mesmo filtro de campus. Sem filtro: 8 frentes. Com **período**: 7 frentes (mantenha `producao_cientifica` via `ano`; omita `pesquisador_curriculo`). Com **`grande_area`**: omita `producao_cientifica`. |

### Pessoas e Cruzamentos entre Domínios
- **Resumo / `"quantas atuações"` / `"histórico"` de `<Pessoa>`:** `UNION ALL` rotulado com `COUNT(DISTINCT ...)` por frente (separando orientador vs. orientando).
- **`"liste / detalhe as atuações"` de `<Pessoa>`:** **NUNCA** retorne só `COUNT` — liste `(frente, titulo, ano)` via `UNION ALL` filtrando o nome em cada view.
- **`"quantos/quais projetos <Pessoa> participou"`:** deduplique via `UNION` em CTE por `id_projeto` (`projeto_pesquisa` + `orientacao_bolsa` orientador/orientando) e por `id_acao` (`extensao_acao` + `extensao_equipe_execucao` + `extensao_participacao`; omita `extensao_participacao` se pedir só *"organizou/executou"*). **NUNCA** conte `id_membro_equipe` como projeto.
- **Cruzar pessoas entre views:** agregue/deduplique cada view em sua CTE por `id_pessoa_*` antes do `INNER JOIN`/`IN` (**NUNCA** cruze nomes com `LIKE`). Em obras de membros de um grupo, use `COUNT(DISTINCT id_producao)`.
- **Anos por view (use CTEs separadas):** `ano_cadastro` (Ações), `ano_inicio` (Equipe/Projetos), `ano_participacao` (Participações), `ano` (Bolsas/Produções), `ano_formacao` (Grupos). `pesquisador_curriculo` não tem ano; `producao_cientifica` não tem `grande_area`.
- **Cruzamentos diretos proibidos:** Projeto ↔ Produção Científica/Grupo CNPq (só via `id_pessoa_*`); Extensão ↔ R$/Bolsas Pesquisa.
