# Regras de Negócio e Modelagem Dimensional — Pesquisa, Extensão e Produção Científica (Ifes)

O banco **SQLite 3 (`dados.db`)** expõe exclusivamente **8 views analíticas (`vfact_*_resolved`)**. Nunca faça `JOIN` com tabelas fora dessa lista, nunca use prefixo de schema (`unificado.`), nunca use `SELECT *`, `INTERSECT` ou `EXCEPT`, e nunca selecione CPF ou e-mail.

> **REGRA CRÍTICA — `"projetos"` solto (sem dizer "de pesquisa" nem "de extensão"):**
> Quando a pergunta falar apenas **"projetos"**, **"total de projetos"** ou **"projetos no Ifes"** (sem especificar pesquisa ou extensão), **NUNCA** consulte só `vfact_projeto_pesquisa_resolved`. Retorne **SEMPRE** via `UNION ALL` as duas frentes: **Projetos de Pesquisa** (`vfact_projeto_pesquisa_resolved`) + **Projetos de Extensão** (`vfact_extensao_acao_resolved WHERE tipo_acao LIKE 'Projeto'`). Se a pergunta pedir **quantos projetos uma pessoa específica participou**, em Extensão faça `UNION` entre `vfact_extensao_acao_resolved` (`coordenador_nome`), `vfact_extensao_equipe_execucao_resolved` (`nome_membro`) e `vfact_extensao_participacao_resolved` (`nome_participante`) filtrando `tipo_acao LIKE 'Projeto'` para deduplicar por `id_acao`.

---

## 1. As 8 Views Fato (Grão e Regras de Roteamento)

1. **`vfact_extensao_acao_resolved` (1 Ação de Extensão/SRC por linha — `id_acao`)**
   - **Domínio fechado de Extensão:** `"ação"`, `"ações"`, `"ações de extensão"`, `"cursos/eventos/programas de extensão"` consultam **sempre** esta view.
   - **Contagem padrão:** `COUNT(DISTINCT id_acao)` sem filtrar `natureza` nem `tipo_acao`, salvo quando pedido explicitamente (`'Projeto'`, `'Curso'`, `'Evento'`, `'Programa'`, `'Prestação de Serviço'`).
   - **Relatório aprovado:** `flag_relatorio_aprovado = 1`.
   - **Ação vinculante e equipe:** `id_acao_pai` / `titulo_acao_pai` (quando vinculada a um programa/ação mãe; `'Sem Ação Vinculante'` quando não há vínculo) e `qtd_equipe_execucao` (pessoas distintas na equipe de execução).
   - **`campus` e `orgao_fomento`:** pré-agregados com `; ` — nesta view use **`LIKE '%Termo%'`** (ex.: `campus LIKE '%Serra%'`, `orgao_fomento LIKE '%FAPES%'`).
   - **Sem valores R$:** Extensão não possui coluna monetária.

2. **`vfact_extensao_participacao_resolved` (1 Participação em Atividade de Extensão por linha — `id_participacao`)**
   - Use para **público atendido, pessoas impactadas, participantes, inscritos, certificados (`flag_certificado = 1`), aprovação (`flag_aprovado = 1`) e carga horária (`carga_horaria`)**.
   - **Grão N:N:** total de participações/inscrições/certificados = `COUNT(*)`; **pessoas distintas** = `COUNT(DISTINCT id_pessoa_participante)`.
   - **Separação de equipe de execução:** esta view representa o **público atendido/inscrito**; para membros que **executam** atividades (bolsistas, voluntários, monitores, instrutores, organizadores, servidores, convidados), use **`vfact_extensao_equipe_execucao_resolved`**.

3. **`vfact_extensao_equipe_execucao_resolved` (1 Vínculo na Equipe de Execução de Atividade de Extensão por linha — `id_membro_equipe`)**
   - Use para quem **executa/organiza** atividades de extensão: `vinculo` (`'Aluno'`, `'Servidor'`, `'Convidado'`), `papel_membro` (`'ALUNO(A) BOLSISTA'`, `'ALUNO(A) VOLUNTARIO'`, `'ALUNO(A) EM ATIVIDADE CURRICULAR'`, `'COORDENADOR(A)'`, `'COLABORADOR(A)'`, `'MONITOR(A)'`, `'INSTRUTOR(A)'`, etc.), `id_atividade`/`nome_atividade`, `id_acao`/`titulo_acao`, `data_inicio`, `data_fim` e `ano_inicio`.
   - **Grão por atividade:** a mesma pessoa pode atuar em várias atividades da mesma ação — use `COUNT(DISTINCT id_pessoa_membro)` para pessoas distintas e `COUNT(*)` para vínculos. `campus` é pré-agregado com `; ` (`LIKE '%Serra%'`).

4. **`vfact_projeto_pesquisa_resolved` (1 Projeto de Pesquisa SigPesq por linha — `id_projeto`)**
   - Use para **projetos de pesquisa institucional**, parecer da diretoria (`flag_aprovado = 1` ou `parecer_diretoria = 'APROVADO'`), sigilo (`flag_sigilo = 1`), natureza (`'PESQUISA_APLICADA'` vs `'PESQUISA_BASICA'`), origem (`origem_registro`: `'CADASTRO_COMPLETO_SIGPESQ'` vs `'INFERIDO_DE_ORIENTACAO'`; `flag_projeto_completo`: `1` vs `0`), parceiros (`parceiros_demandantes`), grupos vinculados (`grupos_pesquisa` concatenados com `; `, `grupos_externos`), tamanho de equipe (`qtd_pesquisadores_equipe`, `qtd_estudantes_equipe`) e coordenadores (`id_pessoa_coordenador`, `coordenador_nome`).
   - **Projetos de pesquisa vs. projetos no geral:**
     - Se pedir **"projetos de pesquisa"**: conte todos os registros (`COUNT(DISTINCT id_projeto)`) sem filtrar `flag_projeto_completo = 1` nem `natureza_projeto <> 'Não Informado'` (salvo se pedido explicitamente).
     - Se pedir apenas **"projetos"** ou **"projetos no Ifes"** (sem dizer pesquisa nem extensão): **NUNCA** consulte só esta view — consolide via `UNION ALL` com **Projetos de Extensão** (`vfact_extensao_acao_resolved WHERE tipo_acao LIKE 'Projeto'`).
   - **Registros inferidos (`flag_projeto_completo = 0`):** têm `coordenador_nome`, `natureza_projeto` e `parecer_diretoria` como `'Não Informado'`, e `id_pessoa_coordenador`, `data_inicio`, `data_fim`, `ano_inicio` e `ano_fim` como `NULL`.

5. **`vfact_orientacao_bolsa_resolved` (1 Concessão de Orientação/Bolsa por linha — `id_orientacao`)**
   - Use para **bolsas, orientações, planos de trabalho (`id_plano_trabalho`, `codigo_plano_trabalho`, `titulo_plano_trabalho`), vínculo com projeto (`id_projeto`, `titulo_projeto`), orientadores (`id_pessoa_orientador`, `nome_orientador`), orientandos/alunos (`id_pessoa_orientado`, `nome_orientado`), programas (`programa_fomento`), modalidade (`'BOLSISTA'` vs `'VOLUNTARIO'`), agências (`agencia_financiadora`), relatório enviado (`flag_relatorio_enviado = 1`) e estimativas financeiras**.
   - **Não existe coluna de coorientador** nesta view; se perguntarem por coorientadores, informe esse limite.
   - **Valores reais:** `programa_fomento` é minúsculo com underscore (`'pibic'`, `'pibic_jr'`, `'pibiti'`, `'pivic'`, `'pibic_em'`, `'pibic_af'`, `'propos'`, etc.) — filtre com `LOWER(programa_fomento) = 'pibic'` (ou `'pibic_em'`, nunca `'PIBIC-EM'`). `nivel_treinamento_aluno` é maiúsculo com underscore (`'GRADUACAO'`, `'ENSINO_MEDIO_2O_GRAU'`, `'MESTRADO'`, `'ESPECIALIZACAO'`).
   - **Cancelamentos e vigência:**
     - **Pessoas** (*"quantos alunos/bolsistas cancelados"*): `COUNT(DISTINCT id_pessoa_orientado)`.
     - **Registros** (*"quantas bolsas/orientações canceladas"*): `COUNT(DISTINCT id_orientacao)`.
     - Canceladas no geral: `flag_cancelado = 1`.
     - Canceladas **antecipadamente / precocemente / antes do fim / antes do prazo**: **sempre** exija `flag_cancelado = 1 AND data_cancelado IS NOT NULL AND data_fim IS NOT NULL AND julianday(data_cancelado) < julianday(data_fim)`.
     - Orientações **vigentes / ativas**: exija **sempre** `flag_cancelado = 0` (e `data_fim >= date('now')` quando o foco for vigência atual).
   - **Financeiro e duração efetiva:** use `SUM(investimento_total_estimado)` (já desconta cancelamentos; `investimento_previsto_original` é o previsto integral; `valor_bolsa_mensal` é a cota mensal) e `AVG(duracao_meses_efetiva)` para duração média efetiva em meses. Trate valores R$ sempre como **estimativa calculada**, pois a base não tem folha de pagamento; só recuse se o usuário explicitamente proibir estimativas.

6. **`vfact_producao_cientifica_resolved` (1 Autoria Lattes por linha — `id_producao` + `id_pessoa_autor`)**
   - Use para **publicações, artigos (`flag_artigo_periodico = 1`), livros/capítulos (`tipo_macro_producao = 'LIVRO_OU_CAPITULO'`), softwares registrados (`flag_patente_software = 1`), softwares sem patente (`flag_software_sem_patente = 1`) e veículos (`veiculo_publicacao`)**.
   - **Obras únicas vs. Autorias vs. Autores:** **obras únicas** = `COUNT(DISTINCT id_producao)` (nunca `SUM(flag_obra_unica)` com filtro de campus/autor); **autorias** = `COUNT(*)` (**nunca** `COUNT(DISTINCT nome_autor)`); **autores distintos** = `COUNT(DISTINCT id_pessoa_autor)`; **autoria exclusiva / autor único** = obras com apenas 1 autor (`id_producao IN (SELECT id_producao FROM vfact_producao_cientifica_resolved GROUP BY id_producao HAVING COUNT(DISTINCT id_pessoa_autor) = 1)`).
   - **Produções bibliográficas vs. técnicas:** `"produções bibliográficas"` = `tipo_macro_producao IN ('ARTIGO_OU_EVENTO', 'LIVRO_OU_CAPITULO')` (exclui `'TECNICA_ARTISTICA'`).
   - **Campus e Instituição:** `instituicao_vinculo` traz a instituição principal (`'Instituto Federal do Espírito Santo'` para pesquisadores do Ifes, inclusive vinculados a campi); `campus` traz o campus do Ifes, `'Não Informado'` quando o vínculo é Ifes sem campus especificado ou ausente, e `'Externo / Não Vinculado'` exclusivamente para instituições externas (incluindo outros IFs do país). Para autores do Ifes, filtre `instituicao_vinculo LIKE '%Instituto Federal%Esp%rito Santo%'` (ou `campus NOT LIKE 'Externo%'` quando quiser apenas excluir externos).

7. **`vfact_pesquisador_curriculo_resolved` (1 Pesquisador com CV Lattes por linha — `id_pessoa_pesquisador`)**
   - Complementar à `vfact_producao_cientifica_resolved`: use para **perfil e currículo** (`titulacao`, `flag_bolsista_produtividade`, `bolsa_produtividade`, `data_atualizacao_cv`, `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas` e `formacoes_academicas`).
   - **Campos multivalor (`; `):** `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas` e `formacoes_academicas` são concatenados com `; ` — filtre com `LIKE '%Termo%'`.
   - **Link dinâmico do Lattes:** o banco armazena apenas `id_lattes` (16 dígitos), sem URL fixa. Sempre que o usuário pedir o link do currículo Lattes, monte dinamicamente `http://lattes.cnpq.br/<id_lattes>` a partir do `id_lattes` retornado.
   - **Campus e Instituição:** segue a mesma regra unificada de `vfact_producao_cientifica_resolved`.

8. **`vfact_grupo_pesquisa_membro_resolved` (1 Vínculo de Membro em Grupo CNPq por linha — `id_membro_grupo`)**
   - Use para **Grupos de Pesquisa CNPq**, situação (`'CERTIFICADO'`, `'CERTIFICADO_NAO_ATUALIZADO'`, `'EM_PREENCHIMENTO'`, `'EXCLUIDO'`; para grupos certificados use `situacao_grupo LIKE 'CERTIFICADO%'`, que inclui o não atualizado), datas de atualização (`data_situacao`, `data_ultimo_envio`), linhas de pesquisa (`linhas_pesquisa`), instituições parceiras (`instituicoes_parceiras`), líderes (`flag_lider = 1`), status (`'ATIVO'` vs `'EGRESSO'`, `flag_ativo = 1`), papel (`'Pesquisador'`, `'Estudante'`, `'Técnico'`, `'Membro'`) e tempo de atuação (`tempo_participacao_dias`).
   - **Grupos distintos:** `COUNT(DISTINCT id_grupo_pesquisa)`.
   - **Pessoas distintas vs. Vínculos (membros):**
     - Para **pessoas/integrantes distintos** (*"quantos pesquisadores / líderes / estudantes / técnicos"*, *"integrantes distintos"*): prefira **`COUNT(DISTINCT id_pessoa_membro)`** (ou `COUNT(DISTINCT CASE WHEN ... THEN id_pessoa_membro END)`), e ao agrupar por pessoa use **`GROUP BY id_pessoa_membro, nome_membro`** para evitar colisão de homônimos.
     - Para **vínculos / membros ativos agrupados por papel ou por grupo** (*"quantos membros ativos existem agrupados por papel"*, *"grupos com mais membros ativos"*): use **`COUNT(*)`** (com `WHERE flag_ativo = 1`) ou **`SUM(flag_ativo)`** (podendo incluir `COUNT(DISTINCT id_pessoa_membro) AS integrantes_distintos` em paralelo e `GROUP BY id_grupo_pesquisa, nome_grupo`).
   - **Papéis (`"pesquisadores"` = SEMPRE esta view):** filtre sempre com `LIKE` (`papel_membro LIKE 'Pesquisador'`, `papel_membro LIKE 'Estudante'`, `papel_membro LIKE 'Técnico%'`), nunca com `IN` em caixa alta. **Nunca** use `coordenador_nome` de pesquisa ou `nome_orientador` para contar `"pesquisadores"`.

---

## 2. Mapa de Papéis e Política de Generalização

| Termo na pergunta | Regra exata |
|---|---|
| **`projetos`** (sem qualificar) | **Generalizável:** `UNION ALL` entre `vfact_projeto_pesquisa_resolved` (Pesquisa) e `vfact_extensao_acao_resolved WHERE tipo_acao LIKE 'Projeto'` (Extensão). |
| **`ações`** / **`extensão`** | **Domínio fechado:** exclusivo de `vfact_extensao_acao_resolved` / `vfact_extensao_participacao_resolved` / `vfact_extensao_equipe_execucao_resolved`. |
| **`extensionistas`** | **Domínio fechado (Extensão — executores):** coordenadores (`vfact_extensao_acao_resolved`: `id_pessoa_coordenador`/`coordenador_nome`) + equipe de execução (`vfact_extensao_equipe_execucao_resolved`: `id_pessoa_membro`/`nome_membro`, incluindo bolsistas, voluntários, monitores e servidores). Use `UNION` por `id_pessoa_*` para total único e `UNION ALL` para detalhar; para **público atendido/inscrito**, use `vfact_extensao_participacao_resolved`. |
| **`coordenadores`** | Se qualificado (`"coordenadores de pesquisa"` → **só** `vfact_projeto_pesquisa_resolved` (`id_pessoa_coordenador`/`coordenador_nome`); `"coordenadores de extensão"` → **só** `vfact_extensao_acao_resolved` (`id_pessoa_coordenador`/`coordenador_nome`)). Apenas se **sem qualificar** (`"total de coordenadores"`), consolide ambos via `UNION ALL`. |
| **`pesquisadores`** (sem qualificar) | Papel formal `'Pesquisador'` nos Grupos CNPq (`vfact_grupo_pesquisa_membro_resolved WHERE papel_membro LIKE 'Pesquisador'`, contando `COUNT(DISTINCT id_pessoa_membro)`). **Nunca** use `coordenador_nome` ou `nome_orientador` sozinho como "pesquisadores". |
| **`autores`** (Lattes) | `vfact_producao_cientifica_resolved` (`id_pessoa_autor`/`nome_autor`). |
| **`orientadores`** / **`orientandos`** | `vfact_orientacao_bolsa_resolved` (`id_pessoa_orientador`/`nome_orientador` e `id_pessoa_orientado`/`nome_orientado`). |
| **`líderes de grupo`** | `vfact_grupo_pesquisa_membro_resolved` com `flag_lider = 1` (`id_pessoa_membro`/`nome_membro`). |
| **`pesquisadores e coordenadores`** (ou 2 papéis juntos) | **Proibido** gerar 2 colunas paralelas roubando papéis. Use `UNION ALL` rotulado listando cada papel na sua view correta. |
| **`docentes / professores / servidores`** | Não existe cadastro de RH/cargo; informe esse limite e use o papel acadêmico correspondente ao contexto da pergunta. |

---

## 3. Regras Transversais de SQL e Qualidade

- **Filtro de `campus` e `LIKE`:** fora de Extensão, `campus` tem valor único por linha — use **`campus LIKE 'Serra'`** (sem `%`, nunca confunde `'Serra'` com `'Centro-Serrano'`). O `LIKE` do Adito é **case-insensitive e acento-insensível** (mas `_` atua como curinga de 1 caractere; em `=`, hífen `-` não casa com `_`). **Nunca** filtre `campus LIKE 'Ifes'` quando a pergunta disser *"no IFES"* (a base inteira já é do IFES; no Lattes use `instituicao_vinculo LIKE '%Instituto Federal%Esp%rito Santo%'` para filtrar vínculos do Ifes e `campus NOT LIKE 'Externo%'` para excluir instituições externas).
- **Busca por nome de pessoa:** **nunca** use `=` nem `IN (...)` para nomes próprios; use sempre `LIKE` por partes do nome (ex.: `col LIKE '%João%' AND col LIKE '%Silva%'`). Isso vale para o nome **digitado na pergunta**.
- **Cruzar pessoas entre views** (*"desses pesquisadores, quantos participaram de extensão"*): compare as chaves `id_pessoa_*`, nunca nomes com `LIKE '%' || coluna || '%'` (lento e casa nomes parciais). Ex.: `WITH p AS (SELECT DISTINCT id_pessoa_membro AS id FROM vfact_grupo_pesquisa_membro_resolved WHERE ...), e AS (SELECT DISTINCT id_pessoa_participante AS id FROM vfact_extensao_participacao_resolved) SELECT COUNT(*) FROM p WHERE id IN (SELECT id FROM e)`. Em pergunta aberta sobre uma pessoa (*"histórico / atuação de [Nome]"*), consolide as 8 views via `UNION ALL` usando a coluna de nome de cada view: `vfact_extensao_acao_resolved.coordenador_nome`, `vfact_extensao_participacao_resolved.nome_participante`, `vfact_extensao_equipe_execucao_resolved.nome_membro`, `vfact_projeto_pesquisa_resolved.coordenador_nome`, `vfact_orientacao_bolsa_resolved.nome_orientador` / `nome_orientado`, `vfact_producao_cientifica_resolved.nome_autor`, `vfact_pesquisador_curriculo_resolved.nome_pesquisador` e `vfact_grupo_pesquisa_membro_resolved.nome_membro`.
- **Sinônimos de flags:** *"parecer favorável / aprovado pela diretoria"* → `flag_aprovado = 1`; *"softwares sem patente"* → `flag_software_sem_patente = 1`; *"grupos excluídos"* → `situacao_grupo = 'EXCLUIDO'`; *"bolsista de produtividade / PQ"* → `flag_bolsista_produtividade = 1`.
- **Invariância lexical (`"já"`, tempos verbais):** `"já"`, `"ao todo"` e presente/passado retornam o histórico completo; só filtre ativos (`flag_ativo = 1`, `flag_cancelado = 0`, `situacao_grupo <> 'EXCLUIDO'`) quando pedido explicitamente (*"ativos"*, *"vigentes"*, *"atuais"*).
- **Cruzamentos entre views e chaves `id_pessoa_<papel>`:** todas as colunas `id_pessoa_*` (`id_pessoa_coordenador`, `id_pessoa_participante`, `id_pessoa_orientador`, `id_pessoa_orientado`, `id_pessoa_autor`, `id_pessoa_pesquisador`, `id_pessoa_membro`) compartilham o mesmo identificador universal de pessoa (`pessoa.id`). Agregue/deduplique cada view em sua própria CTE antes de `INNER JOIN` (evita *fan-out*). Colunas de ano/data por view: `ano_cadastro` (SRC Ações), `ano_participacao` (SRC Participações), `ano_inicio` (SRC Equipe de Execução e SigPesq Projetos), `ano` (SigPesq Bolsas e Lattes Produção), `data_atualizacao_cv` (Lattes Currículo) e `ano_formacao` (CNPq Grupos).
- **Rankings e datas:** exclua `'Sem Parceiro Demandante'` / `'Recurso Próprio / Sem Fomento'` / `'Sem Grupo de Pesquisa Vinculado'` / `'Sem Instituição Parceira'` / `'Não Informado'` em rankings dessas categorias; use `ORDER BY metrica DESC, nome ASC` determinístico; use `NULLIF` em divisões; para `"ano passado"`, use `CAST(strftime('%Y','now') AS INTEGER) - 1`.
- **Valores ausentes (texto padronizado vs. `NULL` real):**
  - **Texto padronizado universal (`'Não Informado'`):** todas as colunas de texto categórico sem rótulo específico usam `'Não Informado'` (ex.: `grande_area`, `area_conhecimento` em Pesquisa/Grupos, `natureza_projeto`, `parecer_diretoria`, `coordenador_nome`, `programa_fomento`, `titulacao*`, `curso_orientado`, `nivel_treinamento_aluno`, `veiculo_publicacao`, `sigla_grupo`, `campus` inclusive no Lattes quando Ifes sem campus/sem vínculo, `idiomas`, `formacoes_academicas`).
  - **Rótulos semânticos próprios:** `orgao_fomento` (`'Recurso Próprio / Sem Fomento'`), `agencia_financiadora` (`'Recurso Institucional Ifes'`), `parceiros_demandantes` (`'Sem Parceiro Demandante'`), `titulo_edital` (`'Sem Edital Vinculado'`), `campus` externo no Lattes (`'Externo / Não Vinculado'`), `bolsa_produtividade` (`'Sem Bolsa de Produtividade'`), `titulo_acao_pai` (`'Sem Ação Vinculante'`), `grupos_pesquisa` (`'Sem Grupo de Pesquisa Vinculado'`), `grupos_externos` (`'Sem Grupo Externo Vinculado'`), `linhas_pesquisa` (`'Sem Linha de Pesquisa Informada'`), `instituicoes_parceiras` (`'Sem Instituição Parceira'`).
  - **`NULL` real:** apenas datas (`data_*`), anos/meses (`ano*`, `mes_*`), números/durações (`duracao_*`, `tempo_participacao_dias`), IDs (`id_*`) e campos de cancelamento (`nome_cancelador`, `data_cancelado`) quando `flag_cancelado = 0` (`nome_cancelador` recebe `'Não Informado'` só se `flag_cancelado = 1` sem nome).
  - **Regra para "sem X informado":** para colunas de texto padronizado, filtre `col = 'Não Informado'` (ou o rótulo específico aplicável); para datas/anos/IDs, use `col IS NULL`.
  - **Transparência sobre `ano IS NULL` em Produções:** ao filtrar ou agrupar por ano em `vfact_producao_cientifica_resolved`, considere que existem registros com `ano IS NULL` — informe se foram excluídos ou apresente-os separadamente (`COALESCE(CAST(ano AS TEXT), 'Sem Ano')`) quando solicitado.
