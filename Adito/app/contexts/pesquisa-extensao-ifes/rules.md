# Regras de Negócio e Cruzamentos — Pesquisa, Extensão e Produção Científica (Ifes)

Banco **SQLite 3 (`dados.db`)** com 8 views analíticas (`vfact_*_resolved`). Nunca use `INTERSECT` ou `EXCEPT`.

---

## 1. Regras Gerais e Limites da Base

- **Campus & `LIKE`:** `"no campus"`/`"o campus"`/`"aqui"` (sem citar outro) → **Campus Serra**. Outro campus citado pelo nome → use o campus informado. `"no IFES"` ou sem mencionar campus → todos os campi (nunca `campus LIKE 'Ifes'`; no Lattes exclua externos com `campus NOT LIKE 'Externo%'` ou `instituicao_vinculo LIKE '%Instituto Federal%Esp%rito Santo%'`). Multivalor `; ` (`LIKE '%Serra%'`) em `extensao_acao` e `extensao_equipe_execucao`; valor único (`LIKE 'Serra'`, sem `%`, evita confundir com `'Centro-Serrano'`) nas outras 6 views. `LIKE` é case/acento-insensível (`_` é curinga de 1 char).
- **Datas & vigência:** `"hoje"` = `date('now')`; `"este ano"` = `CAST(strftime('%Y','now') AS INTEGER)`; `"ano passado"` = ano atual `- 1`; `"até X"` = `<= X`; `"de X até Y"` = `BETWEEN X AND Y`. `"já"`/`"ao todo"`/sem vigência → histórico completo pela data/ano da view. `"ativos/vigentes/em andamento"` em `[A,B]`: views com início/fim → `data_inicio <= B AND (data_fim >= A OR data_fim IS NULL)` + excluir cancelados/egressos (`flag_cancelado = 0`, `flag_ativo = 1`, `situacao_grupo <> 'EXCLUIDO'`; em `projeto_pesquisa`, inferidos têm datas `NULL` e ficam fora — avise). Em `extensao_acao` (sem data de término): use `data_cadastro`/`ano_cadastro` e avise.
- **Saída (`SELECT`):** nunca selecione `id_*`, `id_origem_*`, `processo`, `codigo_*`, `doi`, `id_lattes` por padrão (use `id_*` só em `COUNT(DISTINCT)`, `JOIN`, `GROUP BY`); se pedirem link Lattes, `'http://lattes.cnpq.br/' || id_lattes`. Colunas mais específicas primeiro, com aliases em português. Em `UNION ALL`/`LEFT JOIN`, nunca preencha coluna de texto com `NULL`: use `'Não se aplica'` quando o atributo não existe na view (ex.: `grande_area` em `producao_cientifica`) e `COALESCE(col, 'Não Informado')` para ausentes. Em rankings, exclua rótulos de ausência e use `ORDER BY metrica DESC, nome ASC`.
- **Sentinela vs. `NULL`:** texto categórico ausente = `'Não Informado'`. Rótulos próprios: `orgao_fomento` (`'Recurso Próprio / Sem Fomento'`), `agencia_financiadora` (`'Recurso Institucional Ifes'`), `parceiros_demandantes` (`'Sem Parceiro Demandante'`), `titulo_edital` (`'Sem Edital Vinculado'`), `campus` externo Lattes (`'Externo / Não Vinculado'`), `bolsa_produtividade` (`'Sem Bolsa de Produtividade'`), `titulo_acao_pai` (`'Sem Ação Vinculante'`), `grupos_pesquisa` (`'Sem Grupo de Pesquisa Vinculado'`), `grupos_externos` (`'Sem Grupo Externo Vinculado'`), `linhas_pesquisa` (`'Sem Linha de Pesquisa Informada'`), `instituicoes_parceiras` (`'Sem Instituição Parceira'`). `NULL` real: apenas datas, anos/meses, números, IDs e campos de cancelamento quando `flag_cancelado = 0`. Em `producao_cientifica`, existe `ano IS NULL` (`COALESCE(CAST(ano AS TEXT), 'Sem Ano')`).
- **Limites da base (sempre avisar na explicação):**
  - Projetos sigilosos (e orientações vinculadas) não constam na base analítica por restrição de sigilo; se perguntarem por eles, informe que são restritos.
  - Sem cadastro de RH/cargo (`vinculo = 'Servidor'` só existe em `extensao_equipe_execucao`; para *"professores/docentes/servidores"* nas demais views use o papel equivalente — orientador, coordenador, pesquisador ou autor — + aviso).
  - Sem coorientadores em `orientacao_bolsa`.
  - Sem valores R$ em Extensão (só existe estimativa de bolsas de pesquisa).
  - Público atendido (`extensao_participacao`) não tem função/cargo; `extensao_acao` não tem data de término.

---

## 2. Roteamento Semântico (`termo → view | filtro | métrica`)

| Termo | Regra |
|---|---|
| `projetos` / `iniciativas` *(solto)* | `UNION ALL` rotulado de `'Projetos de Pesquisa'` (`vfact_projeto_pesquisa_resolved`) + `'Ações de Extensão/Ensino'` (todas as linhas de `vfact_extensao_acao_resolved`, sem filtrar `tipo_acao` nem `natureza`). |
| `projetos de pesquisa` | Contagem/listagem geral: `UNION ALL` por origem (`vfact_projeto_pesquisa_resolved` + `vfact_extensao_acao_resolved WHERE natureza LIKE 'Pesquisa' AND tipo_acao LIKE 'Projeto'`). Com filtro exclusivo SigPesq (parecer, aplicada/básica, parceiros, grupos, bolsas `id_projeto`): só `vfact_projeto_pesquisa_resolved`. |
| `projetos de extensão` | `vfact_extensao_acao_resolved WHERE natureza LIKE 'Extensão'` (mostre/quebre por `tipo_acao` quando útil; filtre `tipo_acao LIKE 'Projeto'` apenas se pedir explicitamente *"do tipo projeto"*). |
| `ações` / `ações de <natureza>` | `extensao_acao` (solto sem filtro; qualificado: `natureza LIKE '...'`). `curso`/`evento`/`programa`/`programa em rede`/`prestação de serviço` → `tipo_acao`. |
| `público atendido` / `participantes` / `inscritos` / `certificados` | `extensao_participacao` \| participações: `COUNT(*)` \| pessoas: `COUNT(DISTINCT id_pessoa_participante)`. |
| `equipe de execução` / `organizadores` / `monitores` / `instrutores` / `palestrantes` / `tutores` | `extensao_equipe_execucao` (`vinculo` / `papel_membro`). |
| `extensionistas` | Só executores: `extensao_acao (id_pessoa_coordenador)` + `extensao_equipe_execucao (id_pessoa_membro)` (`UNION` total único; `UNION ALL` detalhado). Sem público atendido. |
| `coordenadores` | Pesquisa → `projeto_pesquisa`; Extensão → `extensao_acao`; solto → `UNION ALL` rotulado. |
| `bolsistas` | Pesquisa/IC → `orientacao_bolsa WHERE modalidade = 'BOLSISTA'`; Extensão → `extensao_equipe_execucao WHERE papel_membro LIKE '%BOLSISTA%'`; **solto** → `UNION ALL` só desses 2 (alunos). **Produtividade/PQ** → `pesquisador_curriculo WHERE flag_bolsista_produtividade = 1` (só se citar *"produtividade"* ou *"PQ"*). |
| `voluntários` | Pesquisa (`modalidade = 'VOLUNTARIO'`) + Extensão (`papel_membro LIKE '%VOLUNTARIO%'`); solto → `UNION ALL` dos 2. |
| `pesquisadores` | Lista/total → `grupo_pesquisa_membro WHERE papel_membro LIKE 'Pesquisador'` (`COUNT(DISTINCT id_pessoa_membro)`). Perfil/titulação/formação/idiomas/PQ → `pesquisador_curriculo`. Nunca usar `coordenador_nome`/`nome_orientador` sozinho; 2 papéis juntos → `UNION ALL` rotulado. |
| `orientadores` / `orientandos` / `IC` / `planos de trabalho` | `orientacao_bolsa`. |
| `líderes de grupo` | `grupo_pesquisa_membro WHERE flag_lider = 1` (`COUNT(DISTINCT id_pessoa_membro)`). |
| `empresas parceiras` / `parcerias` | Solto → `UNION ALL` rotulado: `parceiros_demandantes` (`projeto_pesquisa`) + `instituicoes_parceiras` (`grupo_pesquisa_membro`), sem rótulos de ausência. |
| `investimento` / `gasto` / `orçamento` (R$) | `orientacao_bolsa`: `SUM(investimento_total_estimado)` (já desconta cancelamentos; `investimento_previsto_original` = integral; `valor_bolsa_mensal` = cota). Para Extensão: avise que não há R$. Para projetos/campus sem citar bolsas: entregue estimativa de bolsas + aviso de que não há orçamento geral de projetos nem R$ em Extensão. |
| `quem trabalha / pesquisa sobre <Tema>` | `UNION` de `(id_pessoa, nome, frente)` em `pesquisador_curriculo`, `projeto_pesquisa`, `grupo_pesquisa_membro` e `extensao_acao` → `GROUP BY id_pessoa, nome` com `GROUP_CONCAT(frente, '; ')` (nunca `DISTINCT` com 2 args). |
| `panorama geral` | `UNION ALL` (1 métrica/frente, mesmo filtro de campus). Sem filtro de período/área: 8 frentes. Com filtro de período ou grande área: omita `pesquisador_curriculo` e `producao_cientifica` e avise na explicação. |

---

## 3. Grão e Armadilhas das 8 Views

1. **`vfact_extensao_acao_resolved`** (`id_acao`): `flag_relatorio_aprovado = 1`; filhas `id_acao_pai IS NOT NULL`; fomento externo `orgao_fomento <> 'Recurso Próprio / Sem Fomento'` (multivalor `; ` → `LIKE '%Termo%'`).
2. **`vfact_extensao_equipe_execucao_resolved`** (`id_membro_equipe`): `COUNT(*)` vínculos; `COUNT(DISTINCT id_pessoa_membro)` pessoas. `vinculo`: `'Aluno'`, `'Servidor'`, `'Convidado'`. `papel_membro` em caixa alta (`'ALUNO(A) BOLSISTA'`, `'ALUNO(A) VOLUNTARIO'`, `'COORDENADOR(A)'`, etc.). **Não tem `natureza`.**
3. **`vfact_extensao_participacao_resolved`** (`id_participacao`): `situacao_participante` (`'Aprovado'`, `'Cursando'`, `'Reprovado'`), `flag_certificado = 1`, `flag_aprovado = 1`, `carga_horaria`. **Não tem `natureza`.**
4. **`vfact_projeto_pesquisa_resolved`** (`id_projeto`): `natureza_projeto` (`'PESQUISA_APLICADA'`/`'PESQUISA_BASICA'`, excluir `'Não Informado'` ao filtrar); `parecer_diretoria` (`'APROVADO'`/`flag_aprovado = 1`, `'RECUSADO'`, `'SALVO'`, `'APROVACAO_SOLICITADA'`); `origem_registro` (`'CADASTRO_COMPLETO_SIGPESQ'`/`flag_projeto_completo = 1` vs `'INFERIDO_DE_ORIENTACAO'`/`0` — contar ambos por padrão); `grupos_pesquisa` multivalor `; `.
5. **`vfact_orientacao_bolsa_resolved`** (`id_orientacao`): `programa_fomento` minúsculo com `_` (`'pibic'`, `'pibic_em'`, `'pibic_jr'`, `'pibic_af'`, `'pibiti'`, `'pivic'`, `'piviti'`, `'propos'`, `'finep'`, `'jtc'`, `'picti'`); `nivel_treinamento_aluno` maiúsculo (`'GRADUACAO'`, `'ENSINO_MEDIO_2O_GRAU'`, `'MESTRADO'`, `'ESPECIALIZACAO'`). Canceladas antes do prazo: `flag_cancelado = 1 AND data_cancelado IS NOT NULL AND data_fim IS NOT NULL AND julianday(data_cancelado) < julianday(data_fim)`. `flag_relatorio_enviado = 1`; `AVG(duracao_meses_efetiva)`.
6. **`vfact_producao_cientifica_resolved`** (`id_producao` + `id_pessoa_autor`): obras únicas = `COUNT(DISTINCT id_producao)` (nunca `SUM(flag_obra_unica)` com filtros); autorias = `COUNT(*)`; autores = `COUNT(DISTINCT id_pessoa_autor)`. Bibliográficas: `tipo_macro_producao IN ('ARTIGO_OU_EVENTO', 'LIVRO_OU_CAPITULO')`; periódicos: `flag_artigo_periodico = 1`; congressos: `subtipo_producao IN ('TRABALHO_COMPLETO_CONGRESSO', 'RESUMO_CONGRESSO', 'RESUMO_EXPANDIDO_CONGRESSO')`; livros/capítulos: `'LIVRO_OU_CAPITULO'`; softwares/patentes: `flag_patente_software = 1` / `flag_software_sem_patente = 1`. Autoria única vs. coautoria: `GROUP BY id_producao HAVING COUNT(DISTINCT id_pessoa_autor) = 1` vs `> 1`.
7. **`vfact_pesquisador_curriculo_resolved`** (`id_pessoa_pesquisador`): `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas` são multivalor `; ` → `LIKE '%Termo%'`.
8. **`vfact_grupo_pesquisa_membro_resolved`** (`id_membro_grupo`): grupos = `COUNT(DISTINCT id_grupo_pesquisa)` (`GROUP BY id_grupo_pesquisa, nome_grupo`); pessoas = `COUNT(DISTINCT id_pessoa_membro)` (`GROUP BY id_pessoa_membro, nome_membro`); vínculos ativos = `COUNT(*)` com `WHERE flag_ativo = 1`. `situacao_grupo LIKE 'CERTIFICADO%'` (inclui não atualizado), `'EM_PREENCHIMENTO'`, `'EXCLUIDO'`. `papel_membro` sempre com `LIKE` (`'Pesquisador'`, `'Estudante'`, `'Técnico%'`). `status_participacao`: `'ATIVO'`/`'EGRESSO'`.

---

## 4. Mapa Rígido de Cruzamentos

- **Mesmo domínio (agregar na CTE antes do `JOIN`):**
  - `extensao_acao` ⟷ `extensao_equipe_execucao` ⟷ `extensao_participacao` via **`id_acao`** (`id_atividade` entre equipe e participação). **Obrigatório** cruzar com `extensao_acao` para filtrar equipe/público por `natureza`, `orgao_fomento` ou `flag_relatorio_aprovado`.
  - `projeto_pesquisa` ⟷ `orientacao_bolsa` via **`id_projeto`** (nunca somar orientações como se fossem projetos).
- **Chave universal de pessoa (`id_pessoa_*` — conecta as 8 views):**
  - Nome digitado na pergunta → `LIKE '%Parte1%' AND LIKE '%Parte2%'` (nunca `=`/`IN`).
  - Interseção entre views → CTE deduplicada por `id_pessoa_*` em cada view + `IN`/`INNER JOIN` (nunca `JOIN` direto entre fatos; nunca cruzar nomes por `LIKE`). Em produções de um grupo/recorte, use `COUNT(DISTINCT id_producao)`.
  - Pessoa específica → `UNION ALL` rotulado por frente (atuações/perfil) ou `UNION` por `id_projeto`/`id_acao` (projetos participados; sem `extensao_participacao` quando pedir só *"organizou/executou"*); em orientações, rotule orientador vs. orientando.
- **Dimensões paralelas (CTEs separadas por view):** anos = `ano_cadastro` (Ações), `ano_inicio` (Equipe/Projetos), `ano_participacao` (Participações), `ano` (Bolsas/Produções), `ano_formacao` (Grupos); `pesquisador_curriculo` não tem ano de atuação. `grande_area` não existe em `producao_cientifica` (`grandes_areas` em `pesquisador_curriculo`).
- **Proibidos diretamente:** Projeto ↔ Produção Científica / Grupo CNPq (só indireto via `id_pessoa_*`, avisando que são obras/projetos dos membros); Extensão ↔ R$/Bolsas Pesquisa.
