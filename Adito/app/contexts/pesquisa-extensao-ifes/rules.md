# Regras de Negócio e Cruzamentos — Pesquisa, Extensão e Produção Científica (Ifes)

<!-- domain:core -->
## Regras Gerais e Limites da Base

- **Banco e views:** SQLite 3 (`dados.db`) com 8 views analíticas (`vfact_*_resolved`). Nunca use `INTERSECT` ou `EXCEPT`.
- **Campus padrão:** `"no campus"`, `"o campus"` ou `"aqui"` (sem citar outro campus) refere-se ao **Campus Serra**. Se outro campus for citado pelo nome, use o campus informado. `"no IFES"` ou sem menção a campus significa todos os campi (nunca filtre `campus LIKE 'Ifes'`).
- **`LIKE` em `campus`:** `LIKE` é case-insensitive e acento-insensível (`_` é curinga de 1 caractere). Em `vfact_extensao_acao_resolved` e `vfact_extensao_equipe_execucao_resolved`, `campus` é multivalor separado por `; ` — use `campus LIKE '%Serra%'`. Nas outras 6 views, `campus` é valor único — use `campus LIKE 'Serra'` (sem `%`, para não capturar `'Centro-Serrano'`).
- **Datas e período:** `"hoje"` = `date('now')`; `"este ano"` = `CAST(strftime('%Y','now') AS INTEGER)`; `"ano passado"` = ano atual `- 1`; `"até X"` = `<= X`; `"de X até Y"` = `BETWEEN X AND Y`. `"já"`, `"ao todo"` e perguntas sem pedido de vigência retornam o histórico completo pela data ou ano de referência da view.
- **Vigência e ativos (`"ativos"`, `"vigentes"`, `"em andamento"` em `[A, B]`):** nas views com início e fim, use `data_inicio <= B AND (data_fim >= A OR data_fim IS NULL)` e exclua cancelados/egressos (`flag_cancelado = 0`, `flag_ativo = 1`, `situacao_grupo <> 'EXCLUIDO'`).
- **Busca por nome de pessoa:** nunca use `=` nem `IN (...)` para nomes digitados na pergunta; use sempre `LIKE` por partes do nome (ex.: `col LIKE '%João%' AND col LIKE '%Silva%'`).
- **Colunas de saída (`SELECT`) e higiene:** não selecione `id_*`, `id_origem_*`, `codigo_*`, `processo`, `doi`, `issn_isbn` ou `id_lattes` por padrão (use `id_*` apenas em `COUNT(DISTINCT ...)`, `JOIN` e `GROUP BY`; exiba somente quando pedido explicitamente). Traga colunas mais específicas primeiro, com aliases claros em português.
- **União sem `NULL` textual e rankings:** em `UNION ALL` ou `LEFT JOIN`, nunca preencha coluna textual com `NULL`; use `'Não se aplica'` quando o atributo não existir na view e `COALESCE(col, 'Não Informado')` para ausentes. Em rankings por categoria, exclua rótulos de ausência e use `ORDER BY metrica DESC, nome ASC`.
- **Sentinela vs. `NULL`:** texto categórico ausente usa `'Não Informado'` (ou o rótulo semântico próprio da coluna). `NULL` real existe apenas em datas (`data_*`), anos/meses (`ano*`, `mes_*`), números/durações, IDs (`id_*`) e campos de cancelamento quando `flag_cancelado = 0`.
- **Sigilo e restrições:** projetos sigilosos e orientações vinculadas não constam na base analítica por restrição de sigilo.

<!-- domain:extensao -->
## Regras de Extensão (SRC)

- **`vfact_extensao_acao_resolved` (grão `id_acao`):** ações cadastradas no SRC.
  - `"ações"` (solto): `COUNT(DISTINCT id_acao)` sem filtrar `natureza` nem `tipo_acao`.
  - `"ações de <natureza>"`: filtre `natureza LIKE '...'` (`'Extensão'`, `'Ensino'`, `'Pesquisa'`, `'Desenv. Institucional'`).
  - `"projetos de extensão"`: filtre `natureza LIKE 'Extensão'` (mostre/quebre por `tipo_acao` quando útil; só filtre `tipo_acao LIKE 'Projeto'` se o usuário pedir explicitamente *"do tipo projeto"*).
  - `"curso"`, `"evento"`, `"programa"`, `"programa em rede"` ou `"prestação de serviço"`: filtre `tipo_acao`.
  - Relatório aprovado: `flag_relatorio_aprovado = 1`.
  - Ações filhas vinculadas a uma ação mãe/programa: `id_acao_pai IS NOT NULL` (quando ausente, `titulo_acao_pai = 'Sem Ação Vinculante'`).
  - Fomento externo: `orgao_fomento <> 'Recurso Próprio / Sem Fomento'` e `<> 'Não Informado'`. `orgao_fomento` e `campus` são multivalor `; ` → filtre com `LIKE '%Termo%'`.
  - Esta view não possui `data_fim` (use `data_cadastro`/`ano_cadastro` para recortes temporais) e Extensão não possui valores em R$.
- **`vfact_extensao_equipe_execucao_resolved` (grão `id_membro_equipe`):** executores, organizadores, monitores, instrutores, palestrantes, tutores, bolsistas e voluntários de atividades de extensão.
  - Contagem: vínculos = `COUNT(*)`; pessoas distintas = `COUNT(DISTINCT id_pessoa_membro)`.
  - `vinculo` assume `'Aluno'`, `'Servidor'` ou `'Convidado'`. `papel_membro` vem em caixa alta (`'ALUNO(A) BOLSISTA'`, `'ALUNO(A) VOLUNTARIO'`, `'COORDENADOR(A)'`, `'COLABORADOR(A)'`, `'MONITOR(A)'`, `'INSTRUTOR(A)'`, etc.).
  - `campus` é multivalor (`LIKE '%Serra%'`).
  - **Não tem `natureza`:** para filtrar equipe de *"projetos de extensão"*, cruze com `vfact_extensao_acao_resolved` via `id_acao` filtrando `natureza LIKE 'Extensão'`.
- **`vfact_extensao_participacao_resolved` (grão `id_participacao`):** público atendido, pessoas impactadas, inscritos, participantes, certificados (`flag_certificado = 1`), aprovação (`flag_aprovado = 1`), `situacao_participante` (`'Aprovado'`, `'Cursando'`, `'Reprovado'`) e `carga_horaria`.
  - Contagem: participações/inscrições/certificados = `COUNT(*)`; pessoas distintas = `COUNT(DISTINCT id_pessoa_participante)`.
  - **Não tem `natureza`:** cruze com `vfact_extensao_acao_resolved` via `id_acao` sempre que precisar filtrar por `natureza`, `orgao_fomento` ou `flag_relatorio_aprovado`.
- **`extensionistas`:** considere apenas executores — una coordenadores (`vfact_extensao_acao_resolved.id_pessoa_coordenador`) com equipe de execução (`vfact_extensao_equipe_execucao_resolved.id_pessoa_membro`), usando `UNION` para total único e `UNION ALL` rotulado para detalhar (não inclua público atendido).
- **Cruzamento interno de Extensão:** sempre agregue/deduplique por `id_acao` (ou `id_atividade` entre equipe e participação) em uma CTE antes do `JOIN`.

<!-- domain:pesquisa -->
## Regras de Pesquisa Institucional e Bolsas (SigPesq)

- **`vfact_projeto_pesquisa_resolved` (grão `id_projeto`):** projetos de pesquisa do SigPesq (projetos sigilosos já estão excluídos).
  - `natureza_projeto`: `'PESQUISA_APLICADA'` ou `'PESQUISA_BASICA'` (ao filtrar/comparar naturezas, exclua `'Não Informado'`).
  - `parecer_diretoria`: `'APROVADO'` (`flag_aprovado = 1`), `'RECUSADO'`, `'SALVO'`, `'APROVACAO_SOLICITADA'`.
  - `origem_registro`: `'CADASTRO_COMPLETO_SIGPESQ'` (`flag_projeto_completo = 1`) vs. `'INFERIDO_DE_ORIENTACAO'` (`0`). Conte ambos por padrão; projetos inferidos têm `data_inicio` e `data_fim` como `NULL`.
  - `grupos_pesquisa`, `grupos_externos` e `parceiros_demandantes` são multivalor `; ` (ausentes: `'Sem Grupo de Pesquisa Vinculado'`, `'Sem Grupo Externo Vinculado'`, `'Sem Parceiro Demandante'`).
- **`vfact_orientacao_bolsa_resolved` (grão `id_orientacao`):** orientações, bolsas, iniciação científica (IC) e planos de trabalho (não há coorientadores e orientações de projetos sigilosos já estão excluídas).
  - `modalidade`: `'BOLSISTA'` ou `'VOLUNTARIO'`.
  - `programa_fomento` é armazenado em minúsculas com underscore (`'pibic'`, `'pibic_em'`, `'pibic_jr'`, `'pibic_af'`, `'pibiti'`, `'pivic'`, `'piviti'`, `'propos'`, `'finep'`, `'jtc'`, `'picti'`) — filtre com `LOWER(programa_fomento) = '...'`.
  - `nivel_treinamento_aluno` é armazenado em maiúsculas (`'GRADUACAO'`, `'ENSINO_MEDIO_2O_GRAU'`, `'MESTRADO'`, `'ESPECIALIZACAO'`).
  - Rótulos de ausência: `agencia_financiadora = 'Recurso Institucional Ifes'`, `titulo_edital = 'Sem Edital Vinculado'`.
- **Cancelamentos, relatórios e duração em `orientacao_bolsa`:**
  - Pessoas canceladas: `COUNT(DISTINCT id_pessoa_orientado)`. Registros cancelados: `COUNT(DISTINCT id_orientacao)`.
  - Canceladas no geral: `flag_cancelado = 1`.
  - Canceladas antes do prazo / antecipadamente: `flag_cancelado = 1 AND data_cancelado IS NOT NULL AND data_fim IS NOT NULL AND julianday(data_cancelado) < julianday(data_fim)`.
  - Relatório enviado: `flag_relatorio_enviado = 1`. Duração média efetiva em meses: `AVG(duracao_meses_efetiva)`.
- **Investimento / gasto / orçamento (R$):**
  - Use `SUM(investimento_total_estimado)` (estimativa calculada já descontando cancelamentos); `investimento_previsto_original` é o valor previsto integral; `valor_bolsa_mensal` é a cota mensal.
  - Se perguntarem investimento/orçamento de projetos ou do campus sem citar bolsas, entregue a estimativa calculada de bolsas.
- **Cruzamento interno de Pesquisa:** `vfact_projeto_pesquisa_resolved` ⟷ `vfact_orientacao_bolsa_resolved` via `id_projeto`. Sempre agregue as bolsas por `id_projeto` em uma CTE antes do `JOIN`; nunca some orientações como se fossem projetos.

<!-- domain:lattes -->
## Regras de Produção Científica e Currículo (Lattes)

- **`vfact_producao_cientifica_resolved` (grão `id_producao` + `id_pessoa_autor`):** uma linha por autoria.
  - Obras únicas: `COUNT(DISTINCT id_producao)` (nunca use `SUM(flag_obra_unica)` com filtros).
  - Autorias: `COUNT(*)`. Autores distintos: `COUNT(DISTINCT id_pessoa_autor)`.
  - Produções bibliográficas: `tipo_macro_producao IN ('ARTIGO_OU_EVENTO', 'LIVRO_OU_CAPITULO')`.
  - Artigos em periódicos: `flag_artigo_periodico = 1`.
  - Trabalhos em congressos/eventos: `subtipo_producao IN ('TRABALHO_COMPLETO_CONGRESSO', 'RESUMO_CONGRESSO', 'RESUMO_EXPANDIDO_CONGRESSO')`.
  - Livros ou capítulos: `tipo_macro_producao = 'LIVRO_OU_CAPITULO'`.
  - Softwares/patentes: `flag_patente_software = 1` (registrados) e `flag_software_sem_patente = 1` (sem patente).
  - Autoria única vs. coautoria: agrupe por `id_producao` usando `HAVING COUNT(DISTINCT id_pessoa_autor) = 1` vs. `> 1`.
  - Ano ausente (`ano IS NULL`): ao agrupar por ano incluindo registros sem ano, use `COALESCE(CAST(ano AS TEXT), 'Sem Ano')`.
- **`vfact_pesquisador_curriculo_resolved` (grão `id_pessoa_pesquisador`):** perfil curricular do pesquisador (`titulacao`, `flag_bolsista_produtividade = 1`, `bolsa_produtividade`, `data_atualizacao_cv`).
  - Rótulo de ausência: `bolsa_produtividade = 'Sem Bolsa de Produtividade'`.
  - Campos multivalor `; ` (`grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas`): filtre sempre com `LIKE '%Termo%'`.
  - Link do currículo Lattes (apenas quando pedido): `'http://lattes.cnpq.br/' || id_lattes`.
- **Vínculo Ifes vs. externos (em ambas as views do Lattes):** quando a pergunta focar o Ifes sem citar um campus específico, exclua externos com `campus NOT LIKE 'Externo%'` ou filtre `instituicao_vinculo LIKE '%Instituto Federal%Esp%rito Santo%'`. Vínculos externos usam `campus = 'Externo / Não Vinculado'`.

<!-- domain:cnpq -->
## Regras de Grupos de Pesquisa (CNPq DGP)

- **`vfact_grupo_pesquisa_membro_resolved` (grão `id_membro_grupo`):** um vínculo de membro por linha.
  - Grupos distintos: `COUNT(DISTINCT id_grupo_pesquisa)` (use `GROUP BY id_grupo_pesquisa, nome_grupo`).
  - Pessoas distintas: `COUNT(DISTINCT id_pessoa_membro)` (use `GROUP BY id_pessoa_membro, nome_membro`).
  - Vínculos ativos: `COUNT(*)` com `WHERE flag_ativo = 1` (ou `SUM(flag_ativo)`).
  - Situação do grupo: grupos certificados usam `situacao_grupo LIKE 'CERTIFICADO%'` (inclui `'CERTIFICADO_NAO_ATUALIZADO'`); outros valores são `'EM_PREENCHIMENTO'` e `'EXCLUIDO'`.
  - `papel_membro` deve sempre usar `LIKE`: `'Pesquisador'`, `'Estudante'`, `'Técnico%'`.
  - Status e liderança: `status_participacao` (`'ATIVO'` ou `'EGRESSO'`), `flag_lider = 1`.
- **Pesquisadores (lista ou total institucional):** use `vfact_grupo_pesquisa_membro_resolved WHERE papel_membro LIKE 'Pesquisador'` contando `COUNT(DISTINCT id_pessoa_membro)`. Nunca use `coordenador_nome` ou `nome_orientador` isoladamente como "pesquisadores".
- **Rótulos de ausência:** `linhas_pesquisa = 'Sem Linha de Pesquisa Informada'`, `instituicoes_parceiras = 'Sem Instituição Parceira'`.

<!-- domain:transversal -->
## Roteamento Guarda-Chuva e Cruzamentos entre Domínios

- **Termos guarda-chuva (roteamento multi-domínio):**
  - `"projetos"` / `"iniciativas"` *(solto)*: `UNION ALL` rotulado de `'Projetos de Pesquisa'` (`vfact_projeto_pesquisa_resolved`) + `'Ações de Extensão/Ensino'` (todas as linhas de `vfact_extensao_acao_resolved`, sem filtrar `tipo_acao` nem `natureza`).
  - `"projetos de pesquisa"`: na contagem ou listagem geral, faça `UNION ALL` por origem (`vfact_projeto_pesquisa_resolved` + `vfact_extensao_acao_resolved WHERE natureza LIKE 'Pesquisa' AND tipo_acao LIKE 'Projeto'`). Quando houver filtro exclusivo do SigPesq (`parecer_diretoria`, `natureza_projeto`, `parceiros_demandantes`, `grupos_pesquisa`, bolsas por `id_projeto`), use apenas `vfact_projeto_pesquisa_resolved`.
  - `"coordenadores"` *(solto)*: `UNION ALL` rotulado entre `vfact_projeto_pesquisa_resolved` e `vfact_extensao_acao_resolved`.
  - `"bolsistas"` *(solto)*: `UNION ALL` de 2 frentes de alunos — Pesquisa (`vfact_orientacao_bolsa_resolved WHERE modalidade = 'BOLSISTA'`) + Extensão (`vfact_extensao_equipe_execucao_resolved WHERE papel_membro LIKE '%BOLSISTA%'`). Inclua Produtividade/PQ (`vfact_pesquisador_curriculo_resolved WHERE flag_bolsista_produtividade = 1`) somente se a pergunta citar `"produtividade"` ou `"PQ"`.
  - `"voluntários"` *(solto)*: `UNION ALL` de Pesquisa (`vfact_orientacao_bolsa_resolved WHERE modalidade = 'VOLUNTARIO'`) + Extensão (`vfact_extensao_equipe_execucao_resolved WHERE papel_membro LIKE '%VOLUNTARIO%'`).
  - `"empresas parceiras"` / `"parcerias"` *(solto)*: `UNION ALL` rotulado de `parceiros_demandantes` (`vfact_projeto_pesquisa_resolved`) + `instituicoes_parceiras` (`vfact_grupo_pesquisa_membro_resolved`), excluindo rótulos de ausência.
  - `"pesquisadores e coordenadores"` (ou dois papéis juntos): nunca crie colunas paralelas misturando papéis; use `UNION ALL` rotulado listando cada papel em sua view correta.
  - `"quem trabalha / pesquisa sobre <Tema>"`: `UNION` de `(id_pessoa, nome, frente)` em `vfact_pesquisador_curriculo_resolved`, `vfact_projeto_pesquisa_resolved`, `vfact_grupo_pesquisa_membro_resolved` e `vfact_extensao_acao_resolved`, agrupando por `id_pessoa, nome` com `GROUP_CONCAT(frente, '; ')` (nunca `GROUP_CONCAT(DISTINCT a, b)` com 2 argumentos no SQLite).
  - `"panorama geral"`: `UNION ALL` com 1 métrica por frente aplicando o mesmo filtro de campus. Sem filtro de período ou área: 8 frentes. Com filtro de **período**: 7 frentes (mantenha `vfact_producao_cientifica_resolved` via `ano`; omita apenas `vfact_pesquisador_curriculo_resolved`). Com filtro de **`grande_area`**: omita `vfact_producao_cientifica_resolved` (ela não possui `grande_area`).
- **Cruzamentos via chave universal de pessoa (`id_pessoa_*`):** todas as colunas `id_pessoa_*` compartilham o mesmo identificador de pessoa. Deduplique/agregue cada view em sua própria CTE antes do `INNER JOIN` ou `IN` (evita *fan-out*; nunca cruze nomes com `LIKE`). Em produções científicas dos membros de um grupo ou recorte, conte `COUNT(DISTINCT id_producao)`.
- **Histórico / atuação / projetos de uma pessoa:** para histórico de atuações, consolide as views aplicáveis via `UNION ALL` rotulado (separando orientador vs. orientando). Para projetos participados, una por `id_projeto` (`vfact_projeto_pesquisa_resolved` + `vfact_orientacao_bolsa_resolved`) e por `id_acao` (`vfact_extensao_acao_resolved` + `vfact_extensao_equipe_execucao_resolved` + `vfact_extensao_participacao_resolved`, omitindo `vfact_extensao_participacao_resolved` quando pedir apenas *"organizou/executou"*).
- **Dimensões paralelas de ano e área (use CTEs separadas):** `ano_cadastro` (`extensao_acao`), `ano_inicio` (`extensao_equipe_execucao`, `projeto_pesquisa`), `ano_participacao` (`extensao_participacao`), `ano` (`orientacao_bolsa`, `producao_cientifica`), `ano_formacao` (`grupo_pesquisa_membro`). `pesquisador_curriculo` não tem ano de atuação; `producao_cientifica` não tem `grande_area`.
- **Cruzamentos diretos proibidos:** Projeto ↔ Produção Científica / Grupo CNPq (apenas indireto via `id_pessoa_*`); Extensão ↔ valores R$ / Bolsas de Pesquisa.
