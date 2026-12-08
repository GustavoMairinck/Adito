-- ============================================================================
-- 04_fatos_views.sql: Definicao das 8 Fatos como Views Dinamicas (SQLite)
-- Single Source of Truth / 100% OLTP / Sem duplicacao em disco
-- Refatoracao Issue #138 (US-SQLITE-05): limpeza de colunas redundantes,
-- padronizacao flag_*, IDs estruturais e id_pessoa_<papel>, novos atributos
-- e politica unica de valores ausentes ('Não Informado' / rotulos / NULL real)
-- Expansao Issue #139 (EPIC-21 / US-SQLITE-06): novas views
-- vfact_extensao_equipe_execucao_resolved e vfact_pesquisador_curriculo_resolved,
-- correcao unificada de campus/instituicao_vinculo no Lattes e remocao de
-- area_conhecimento em SRC
-- Refinamento EPIC-22 (US-BI-01 / FORMATO = 3): agencia_financiadora ausente
-- renomeada para 'Sem Agência Financiadora', coluna natureza em participacao
-- e equipe_execucao, e coluna categoria_bolsa_produtividade em curriculo.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. vfact_extensao_acao_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_extensao_acao_resolved;
CREATE VIEW vfact_extensao_acao_resolved AS
SELECT
    a.id AS id_acao,
    a.id_origem AS id_origem_src,
    a.id_acao_pai,
    COALESCE(NULLIF(TRIM(i_pai.nome), ''), 'Sem Ação Vinculante') AS titulo_acao_pai,
    i.nome AS titulo_acao,
    COALESCE(NULLIF(TRIM(a.processo), ''), 'Não Informado') AS processo,
    a.data_cadastro,
    CAST(strftime('%Y', a.data_cadastro) AS INTEGER) AS ano_cadastro,
    CAST(strftime('%m', a.data_cadastro) AS INTEGER) AS mes_cadastro,
    CASE WHEN a.relatorio_aprovado = 1 THEN 1 ELSE 0 END AS flag_relatorio_aprovado,
    COALESCE(NULLIF(TRIM(a.url_detalhe), ''), 'Não Informado') AS url_detalhe,
    COALESCE(ta.nome, 'Não Informado') AS tipo_acao,
    COALESCE(nat.nome, 'Não Informado') AS natureza,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    a.id_coordenador AS id_pessoa_coordenador,
    COALESCE(p_coord.nome, 'Não Informado') AS coordenador_nome,
    COALESCE(camp_stat.campi, 'Não Informado') AS campus,
    COALESCE(fom_stat.orgaos_fomento, 'Recurso Próprio / Sem Fomento') AS orgao_fomento,
    COALESCE(atv_stat.total_atividades, 0) AS qtd_atividades_vinculadas,
    COALESCE(eq_stat.total_equipe, 0) AS qtd_equipe_execucao
FROM acao a
INNER JOIN iniciativa i ON a.id = i.id
LEFT JOIN iniciativa i_pai ON a.id_acao_pai = i_pai.id
LEFT JOIN tipo_acao ta ON a.id_tipo_acao = ta.id
LEFT JOIN natureza nat ON a.id_natureza = nat.id
LEFT JOIN area_conhecimento ac ON a.id_area_conhecimento = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
LEFT JOIN pessoa p_coord ON a.id_coordenador = p_coord.id
LEFT JOIN (
    SELECT id_acao, GROUP_CONCAT(nome_campus, '; ') AS campi
    FROM (
        SELECT DISTINCT acamp.id_acao, org_c.nome AS nome_campus
        FROM acao_campus acamp
        INNER JOIN organizacao org_c ON acamp.id_organizacao = org_c.id
    ) c_dist
    GROUP BY id_acao
) camp_stat ON a.id = camp_stat.id_acao
LEFT JOIN (
    SELECT id_acao, GROUP_CONCAT(nome_fomento, '; ') AS orgaos_fomento
    FROM (
        SELECT DISTINCT facao.id_acao, org_f.nome AS nome_fomento
        FROM fomento_acao facao
        INNER JOIN organizacao org_f ON facao.id_organizacao = org_f.id
    ) f_dist
    GROUP BY id_acao
) fom_stat ON a.id = fom_stat.id_acao
LEFT JOIN (
    SELECT id_acao, COUNT(id) AS total_atividades
    FROM atividade
    GROUP BY id_acao
) atv_stat ON a.id = atv_stat.id_acao
LEFT JOIN (
    SELECT atv.id_acao, COUNT(DISTINCT me.id_pessoa) AS total_equipe
    FROM membro_equipe_execucao_src me
    INNER JOIN atividade atv ON me.id_atividade = atv.id
    GROUP BY atv.id_acao
) eq_stat ON a.id = eq_stat.id_acao;

-- ----------------------------------------------------------------------------
-- 2. vfact_extensao_participacao_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_extensao_participacao_resolved;
CREATE VIEW vfact_extensao_participacao_resolved AS
SELECT
    rp.id AS id_participacao,
    a.id AS id_acao,
    i.nome AS titulo_acao,
    atv.id AS id_atividade,
    COALESCE(NULLIF(TRIM(atv.nome), ''), 'Não Informado') AS nome_atividade,
    COALESCE(tatv.nome, 'Não Informado') AS tipo_atividade,
    COALESCE(ta.nome, 'Não Informado') AS tipo_acao,
    COALESCE(nat.nome, 'Não Informado') AS natureza,
    COALESCE(camp_stat.campi, 'Não Informado') AS campus,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    rp.id_pessoa AS id_pessoa_participante,
    COALESCE(p.nome, 'Não Informado') AS nome_participante,
    COALESCE(sp.nome, 'Não Informado') AS situacao_participante,
    CASE WHEN rp.certificado = 1 THEN 1 ELSE 0 END AS flag_certificado,
    CASE WHEN LOWER(COALESCE(sp.nome, '')) LIKE 'aprovado%' THEN 1 ELSE 0 END AS flag_aprovado,
    rp.data_inicio,
    rp.data_termino,
    COALESCE(
        CAST(strftime('%Y', rp.data_inicio) AS INTEGER),
        CAST(strftime('%Y', a.data_cadastro) AS INTEGER)
    ) AS ano_participacao,
    COALESCE(rp.carga_horaria, 0.0) AS carga_horaria
FROM registro_participante rp
INNER JOIN atividade atv ON rp.id_atividade = atv.id
INNER JOIN acao a ON atv.id_acao = a.id
INNER JOIN iniciativa i ON a.id = i.id
LEFT JOIN tipo_acao ta ON a.id_tipo_acao = ta.id
LEFT JOIN natureza nat ON a.id_natureza = nat.id
LEFT JOIN tipo_atividade tatv ON atv.id_tipo_atividade = tatv.id
LEFT JOIN situacao_participante sp ON rp.id_situacao = sp.id
LEFT JOIN pessoa p ON rp.id_pessoa = p.id
LEFT JOIN area_conhecimento ac ON a.id_area_conhecimento = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
LEFT JOIN (
    SELECT id_acao, GROUP_CONCAT(nome_campus, '; ') AS campi
    FROM (
        SELECT DISTINCT acamp.id_acao, org_c.nome AS nome_campus
        FROM acao_campus acamp
        INNER JOIN organizacao org_c ON acamp.id_organizacao = org_c.id
    ) c_dist
    GROUP BY id_acao
) camp_stat ON a.id = camp_stat.id_acao;

-- ----------------------------------------------------------------------------
-- 3. vfact_projeto_pesquisa_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_projeto_pesquisa_resolved;
CREATE VIEW vfact_projeto_pesquisa_resolved AS
SELECT
    pp.id AS id_projeto,
    pp.id_origem AS id_origem_sigpesq,
    CASE WHEN pp.id_origem IS NOT NULL THEN 'CADASTRO_COMPLETO_SIGPESQ'
         ELSE 'INFERIDO_DE_ORIENTACAO' END AS origem_registro,
    CASE WHEN pp.id_origem IS NOT NULL THEN 1 ELSE 0 END AS flag_projeto_completo,
    i.nome AS titulo_projeto,
    COALESCE(CAST(pp.id_natureza_projeto AS TEXT), 'Não Informado') AS natureza_projeto,
    COALESCE(CAST(pp.parecer_diretoria AS TEXT), 'Não Informado') AS parecer_diretoria,
    CASE WHEN pp.parecer_diretoria = 'APROVADO' THEN 1 ELSE 0 END AS flag_aprovado,
    0 AS flag_sigilo,
    pp.data_inicio,
    pp.data_fim,
    CAST(strftime('%Y', pp.data_inicio) AS INTEGER) AS ano_inicio,
    CAST(strftime('%Y', pp.data_fim) AS INTEGER) AS ano_fim,
    CASE
        WHEN pp.data_inicio IS NOT NULL AND pp.data_fim IS NOT NULL
             AND julianday(pp.data_fim) >= julianday(pp.data_inicio)
            THEN CAST(ROUND((julianday(pp.data_fim) - julianday(pp.data_inicio)) / 30.4375) AS INTEGER)
        ELSE NULL
    END AS duracao_meses_prevista,
    COALESCE(org_campus.nome, 'Não Informado') AS campus,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    COALESCE(ac.nome, 'Não Informado') AS area_conhecimento,
    pp.id_coordenador AS id_pessoa_coordenador,
    COALESCE(p_coord.nome, 'Não Informado') AS coordenador_nome,
    COALESCE(tit.nome, 'Não Informado') AS titulacao_coordenador,
    COALESCE(NULLIF(TRIM(pp.palavras_chave), ''), 'Não Informado') AS palavras_chave,
    COALESCE(parc_stat.parceiros, 'Sem Parceiro Demandante') AS parceiros_demandantes,
    COALESCE(grp_stat.grupos, 'Sem Grupo de Pesquisa Vinculado') AS grupos_pesquisa,
    COALESCE(grp_ext_stat.grupos_externos, 'Sem Grupo Externo Vinculado') AS grupos_externos,
    COALESCE(plano_stat.total_planos, 0) AS qtd_planos_trabalho,
    COALESCE(pesq_eq_stat.total_pesquisadores, 0) AS qtd_pesquisadores_equipe,
    COALESCE(est_eq_stat.total_estudantes, 0) AS qtd_estudantes_equipe
FROM projeto_pesquisa pp
INNER JOIN iniciativa i ON pp.id = i.id
LEFT JOIN organizacao org_campus ON pp.id_campus = org_campus.id
LEFT JOIN area_conhecimento ac ON pp.id_area_conhecimento = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
LEFT JOIN pesquisador pesq ON pp.id_coordenador = pesq.id
LEFT JOIN pessoa p_coord ON pesq.id = p_coord.id
LEFT JOIN titulacao tit ON pesq.id_titulacao = tit.id
LEFT JOIN (
    SELECT id_projeto_pesquisa, COUNT(id) AS total_planos
    FROM plano_trabalho
    GROUP BY id_projeto_pesquisa
) plano_stat ON pp.id = plano_stat.id_projeto_pesquisa
LEFT JOIN (
    SELECT id_projeto_pesquisa, GROUP_CONCAT(nome_parceiro, '; ') AS parceiros
    FROM (
        SELECT DISTINCT pdp.id_projeto_pesquisa, org_p.nome AS nome_parceiro
        FROM parceiro_demandante_projeto pdp
        INNER JOIN organizacao org_p ON pdp.id_organizacao = org_p.id
    ) p_dist
    GROUP BY id_projeto_pesquisa
) parc_stat ON pp.id = parc_stat.id_projeto_pesquisa
LEFT JOIN (
    SELECT
        id_projeto_pesquisa,
        GROUP_CONCAT(rotulo_grupo, '; ') AS grupos
    FROM (
        SELECT DISTINCT
            gpp.id_projeto_pesquisa,
            CASE
                WHEN g.sigla IS NOT NULL AND TRIM(g.sigla) <> ''
                     AND INSTR(
                         ' ' || LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(g.nome, '(', ' '), ')', ' '), '-', ' '), ',', ' '), '/', ' '), '.', ' ')) || ' ',
                         ' ' || LOWER(TRIM(g.sigla)) || ' '
                     ) = 0
                    THEN g.nome || ' (' || TRIM(g.sigla) || ')'
                ELSE g.nome
            END AS rotulo_grupo
        FROM grupo_pesquisa_projeto gpp
        INNER JOIN grupo_pesquisa g ON gpp.id_grupo_pesquisa = g.id
    ) g_dist
    GROUP BY id_projeto_pesquisa
) grp_stat ON pp.id = grp_stat.id_projeto_pesquisa
LEFT JOIN (
    SELECT id_projeto_pesquisa, GROUP_CONCAT(nome_grupo_externo, '; ') AS grupos_externos
    FROM (
        SELECT DISTINCT cgep.id_projeto_pesquisa, ge.nome AS nome_grupo_externo
        FROM cooperacao_grupo_externo_projeto cgep
        INNER JOIN grupo_pesquisa_externo ge ON cgep.id_grupo_pesquisa_externo = ge.id
    ) ge_dist
    GROUP BY id_projeto_pesquisa
) grp_ext_stat ON pp.id = grp_ext_stat.id_projeto_pesquisa
LEFT JOIN (
    SELECT id_projeto_pesquisa, COUNT(DISTINCT id_pesquisador) AS total_pesquisadores
    FROM participacao_pesquisador_projeto
    GROUP BY id_projeto_pesquisa
) pesq_eq_stat ON pp.id = pesq_eq_stat.id_projeto_pesquisa
LEFT JOIN (
    SELECT id_projeto_pesquisa, COUNT(DISTINCT id_estudante) AS total_estudantes
    FROM participacao_estudante_projeto
    GROUP BY id_projeto_pesquisa
) est_eq_stat ON pp.id = est_eq_stat.id_projeto_pesquisa
WHERE COALESCE(pp.sigilo, 0) = 0;

-- ----------------------------------------------------------------------------
-- 4. vfact_orientacao_bolsa_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_orientacao_bolsa_resolved;
CREATE VIEW vfact_orientacao_bolsa_resolved AS
SELECT
    o.id AS id_orientacao,
    o.id_origem AS id_origem_sigpesq,
    pp.id AS id_projeto,
    pt.id AS id_plano_trabalho,
    o.ano,
    COALESCE(prog.nome, 'Não Informado') AS programa_fomento,
    COALESCE(CAST(o.modalidade AS TEXT), 'Não Informado') AS modalidade,
    COALESCE(CAST(o.gerenciamento AS TEXT), 'Não Informado') AS gerenciamento,
    COALESCE(ed.titulo, 'Sem Edital Vinculado') AS titulo_edital,
    pt.codigo AS codigo_plano_trabalho,
    COALESCE(NULLIF(TRIM(pt.titulo), ''), 'Não Informado') AS titulo_plano_trabalho,
    COALESCE(NULLIF(TRIM(i_proj.nome), ''), 'Não Informado') AS titulo_projeto,
    COALESCE(org_campus.nome, 'Não Informado') AS campus,
    COALESCE(org_fin.nome, 'Sem Agência Financiadora') AS agencia_financiadora,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    COALESCE(ac.nome, 'Não Informado') AS area_conhecimento,
    o.id_orientador AS id_pessoa_orientador,
    COALESCE(p_orientador.nome, 'Não Informado') AS nome_orientador,
    COALESCE(tit_orientador.nome, 'Não Informado') AS titulacao_orientador,
    o.id_orientado AS id_pessoa_orientado,
    COALESCE(p_orientado.nome, 'Não Informado') AS nome_orientado,
    COALESCE(nt.nome, 'Não Informado') AS nivel_treinamento_aluno,
    COALESCE(c_aluno.nome, 'Não Informado') AS curso_orientado,
    o.data_inicio,
    o.data_fim,
    CASE
        WHEN o.data_inicio IS NOT NULL AND o.data_fim IS NOT NULL
             AND julianday(o.data_fim) >= julianday(o.data_inicio)
            THEN CAST(ROUND((julianday(o.data_fim) - julianday(o.data_inicio)) / 30.4375) AS INTEGER)
        ELSE NULL
    END AS duracao_meses,
    CASE
        WHEN o.cancelado = 1 AND o.data_cancelado IS NOT NULL AND o.data_inicio IS NOT NULL
             AND julianday(o.data_cancelado) <= julianday(o.data_inicio)
            THEN 0
        WHEN o.cancelado = 1 AND o.data_cancelado IS NOT NULL AND o.data_inicio IS NOT NULL
            THEN MAX(1, CAST(ROUND((
                CASE
                    WHEN o.data_fim IS NOT NULL AND julianday(o.data_fim) < julianday(o.data_cancelado)
                        THEN julianday(o.data_fim)
                    ELSE julianday(o.data_cancelado)
                END - julianday(o.data_inicio)
            ) / 30.4375) AS INTEGER))
        WHEN o.data_inicio IS NOT NULL AND o.data_fim IS NOT NULL
            THEN MAX(1, CAST(ROUND((julianday(o.data_fim) - julianday(o.data_inicio)) / 30.4375) AS INTEGER))
        ELSE 12
    END AS duracao_meses_efetiva,
    COALESCE(o.valor_bolsa, 0.00) AS valor_bolsa_mensal,
    CASE
        WHEN o.modalidade <> 'BOLSISTA' THEN 0.00
        WHEN o.cancelado = 1 AND o.data_cancelado IS NOT NULL AND o.data_inicio IS NOT NULL
             AND julianday(o.data_cancelado) <= julianday(o.data_inicio)
            THEN 0.00
        WHEN o.cancelado = 1 AND o.data_cancelado IS NOT NULL AND o.data_inicio IS NOT NULL
            THEN COALESCE(o.valor_bolsa, 0.00) * MAX(1, ROUND((
                CASE
                    WHEN o.data_fim IS NOT NULL AND julianday(o.data_fim) < julianday(o.data_cancelado)
                        THEN julianday(o.data_fim)
                    ELSE julianday(o.data_cancelado)
                END - julianday(o.data_inicio)
            ) / 30.4375))
        WHEN o.data_inicio IS NOT NULL AND o.data_fim IS NOT NULL
            THEN COALESCE(o.valor_bolsa, 0.00) * MAX(1, ROUND((julianday(o.data_fim) - julianday(o.data_inicio)) / 30.4375))
        ELSE COALESCE(o.valor_bolsa, 0.00) * 12
    END AS investimento_total_estimado,
    CASE
        WHEN o.modalidade = 'BOLSISTA' AND o.data_inicio IS NOT NULL AND o.data_fim IS NOT NULL
            THEN COALESCE(o.valor_bolsa, 0.00) * MAX(1, ROUND((julianday(o.data_fim) - julianday(o.data_inicio)) / 30.4375))
        WHEN o.modalidade = 'BOLSISTA'
            THEN COALESCE(o.valor_bolsa, 0.00) * 12
        ELSE 0.00
    END AS investimento_previsto_original,
    CASE WHEN o.cancelado = 1 THEN 1 ELSE 0 END AS flag_cancelado,
    CASE
        WHEN o.cancelado = 1 THEN COALESCE(NULLIF(TRIM(o.nome_cancelador), ''), 'Não Informado')
        ELSE NULL
    END AS nome_cancelador,
    CASE
        WHEN o.cancelado = 1 THEN o.data_cancelado
        ELSE NULL
    END AS data_cancelado,
    CASE WHEN o.relatorio_enviado = 1 THEN 1 ELSE 0 END AS flag_relatorio_enviado
FROM orientacao o
INNER JOIN plano_trabalho pt ON o.id_plano_trabalho = pt.id
INNER JOIN projeto_pesquisa pp ON pt.id_projeto_pesquisa = pp.id
INNER JOIN iniciativa i_proj ON pp.id = i_proj.id
LEFT JOIN edital ed ON pt.id_edital = ed.id
LEFT JOIN programa prog ON o.id_programa = prog.id
LEFT JOIN pesquisador pesq ON o.id_orientador = pesq.id
LEFT JOIN pessoa p_orientador ON pesq.id = p_orientador.id
LEFT JOIN titulacao tit_orientador ON pesq.id_titulacao = tit_orientador.id
LEFT JOIN estudante est ON o.id_orientado = est.id
LEFT JOIN pessoa p_orientado ON est.id = p_orientado.id
LEFT JOIN nivel_treinamento nt ON est.id_nivel_treinamento = nt.id
LEFT JOIN curso c_aluno ON est.id_curso = c_aluno.id
LEFT JOIN organizacao org_campus ON o.id_campus = org_campus.id
LEFT JOIN organizacao org_fin ON o.id_financiador = org_fin.id
LEFT JOIN area_conhecimento ac ON COALESCE(pt.id_area_conhecimento, pp.id_area_conhecimento) = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
WHERE COALESCE(pp.sigilo, 0) = 0;

-- ----------------------------------------------------------------------------
-- 5. vfact_producao_cientifica_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_producao_cientifica_resolved;
CREATE VIEW vfact_producao_cientifica_resolved AS
SELECT
    ap.id_producao,
    p.id AS id_pessoa_autor,
    COALESCE(NULLIF(TRIM(prod.titulo), ''), 'Não Informado') AS titulo_producao,
    prod.ano,
    CASE
        WHEN art.id IS NOT NULL THEN 'ARTIGO_OU_EVENTO'
        WHEN liv.id IS NOT NULL THEN 'LIVRO_OU_CAPITULO'
        WHEN pat.id IS NOT NULL THEN 'PATENTE_REGISTRO'
        WHEN tec.id IS NOT NULL THEN 'TECNICA_ARTISTICA'
        ELSE 'OUTRA_PRODUCAO'
    END AS tipo_macro_producao,
    COALESCE(tart.nome, tliv.nome, tpat.nome, ctec.nome, 'Não Informado') AS subtipo_producao,
    COALESCE(
        NULLIF(TRIM(COALESCE(art.veiculo_revista_evento, liv.editora, pat.pais, tec.subtipo)), ''),
        'Não Informado'
    ) AS veiculo_publicacao,
    COALESCE(NULLIF(TRIM(art.doi), ''), 'Não Informado') AS doi,
    COALESCE(NULLIF(TRIM(art.issn_isbn), ''), 'Não Informado') AS issn_isbn,
    COALESCE(NULLIF(TRIM(art.natureza), ''), 'Não Informado') AS natureza_artigo,
    COALESCE(p.nome, 'Não Informado') AS nome_autor,
    COALESCE(NULLIF(TRIM(plat.id_lattes), ''), 'Não Informado') AS id_lattes_autor,
    CASE
        WHEN org_vinc.id IS NOT NULL AND org_vinc.id_organizacao_pai IS NOT NULL
             AND (
                 LOWER(COALESCE(org_pai.nome, '')) LIKE '%instituto federal%esp%rito santo%'
                 OR LOWER(COALESCE(org_pai.nome, '')) LIKE '%instituto federal%do es%'
             )
            THEN org_vinc.nome
        WHEN org_vinc.id IS NULL
             OR LOWER(org_vinc.nome) LIKE '%instituto federal%esp%rito santo%'
             OR LOWER(org_vinc.nome) LIKE '%instituto federal%do es%'
             OR (
                 LOWER(TRIM(org_vinc.nome)) LIKE 'instituto federal de educa%'
                 AND LOWER(TRIM(org_vinc.nome)) LIKE '%tecnologia'
             )
            THEN 'Não Informado'
        ELSE 'Externo / Não Vinculado'
    END AS campus,
    COALESCE(org_pai.nome, org_vinc.nome, 'Não Informado') AS instituicao_vinculo,
    CASE WHEN tart.nome = 'ARTIGO_PERIODICO' THEN 1 ELSE 0 END AS flag_artigo_periodico,
    CASE WHEN pat.id IS NOT NULL THEN 1 ELSE 0 END AS flag_patente_software,
    CASE WHEN ctec.nome = 'SOFTWARE_SEM_PATENTE' THEN 1 ELSE 0 END AS flag_software_sem_patente,
    CASE
        WHEN ROW_NUMBER() OVER (PARTITION BY ap.id_producao ORDER BY ap.id_pessoa_lattes) = 1
            THEN 1
        ELSE 0
    END AS flag_obra_unica
FROM autoria_producao ap
INNER JOIN producao prod ON ap.id_producao = prod.id
LEFT JOIN artigo_trabalho_evento art ON prod.id = art.id
LEFT JOIN tipo_artigo_evento tart ON art.id_tipo_publicacao = tart.id
LEFT JOIN livro_capitulo liv ON prod.id = liv.id
LEFT JOIN tipo_livro_capitulo tliv ON liv.id_tipo_livro_capitulo = tliv.id
LEFT JOIN patente_registro pat ON prod.id = pat.id
LEFT JOIN tipo_patente_registro tpat ON pat.id_tipo_patente_registro = tpat.id
LEFT JOIN producao_tecnica_artistica_bibliografica tec ON prod.id = tec.id
LEFT JOIN categoria_producao_tecnica ctec ON tec.id_categoria = ctec.id
INNER JOIN pessoa_lattes plat ON ap.id_pessoa_lattes = plat.id
INNER JOIN pessoa p ON plat.id = p.id
LEFT JOIN pesquisador pesq ON p.id = pesq.id
LEFT JOIN organizacao org_vinc ON pesq.id_organizacao = org_vinc.id
LEFT JOIN organizacao org_pai ON org_vinc.id_organizacao_pai = org_pai.id;

-- ----------------------------------------------------------------------------
-- 6. vfact_grupo_pesquisa_membro_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_grupo_pesquisa_membro_resolved;
CREATE VIEW vfact_grupo_pesquisa_membro_resolved AS
SELECT
    mgc.id AS id_membro_grupo,
    gp.id AS id_grupo_pesquisa,
    gp.nome AS nome_grupo,
    COALESCE(NULLIF(TRIM(gp.sigla), ''), 'Não Informado') AS sigla_grupo,
    COALESCE(CAST(gpc.situacao_grupo AS TEXT), 'Não Informado') AS situacao_grupo,
    gpc.ano_formacao,
    gpc.data_situacao,
    gpc.data_ultimo_envio,
    COALESCE(NULLIF(TRIM(gp.url_cnpq), ''), 'Não Informado') AS url_cnpq,
    COALESCE(org_campus.nome, 'Não Informado') AS campus,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    COALESCE(ac.nome, 'Não Informado') AS area_conhecimento,
    COALESCE(lin_stat.linhas, 'Sem Linha de Pesquisa Informada') AS linhas_pesquisa,
    COALESCE(parc_grp_stat.parceiras, 'Sem Instituição Parceira') AS instituicoes_parceiras,
    p.id AS id_pessoa_membro,
    COALESCE(p.nome, 'Não Informado') AS nome_membro,
    COALESCE(pap.nome, 'Pesquisador') AS papel_membro,
    COALESCE(CAST(mgc.status_participacao AS TEXT), 'Não Informado') AS status_participacao,
    CASE WHEN mgc.status_participacao = 'ATIVO' THEN 1 ELSE 0 END AS flag_ativo,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM lideranca_grupo_pesquisa lgp
            WHERE lgp.id_grupo_pesquisa = gp.id
              AND lgp.id_pesquisador = p.id
        ) OR LOWER(COALESCE(pap.nome, '')) LIKE '%líder%'
          OR LOWER(COALESCE(pap.nome, '')) LIKE '%lider%' THEN 1
        ELSE 0
    END AS flag_lider,
    COALESCE(tit.nome, 'Não Informado') AS titulacao_membro,
    mg.data_inicio,
    mg.data_fim,
    CASE
        WHEN mg.data_inicio IS NOT NULL
             AND julianday(COALESCE(mg.data_fim, date('now'))) >= julianday(mg.data_inicio)
            THEN CAST(julianday(COALESCE(mg.data_fim, date('now'))) - julianday(mg.data_inicio) AS INTEGER)
        ELSE NULL
    END AS tempo_participacao_dias
FROM membro_grupo_cnpq mgc
INNER JOIN membro_grupo mg ON mgc.id = mg.id
INNER JOIN grupo_pesquisa_cnpq gpc ON mgc.id_grupo_pesquisa_cnpq = gpc.id
INNER JOIN grupo_pesquisa gp ON gpc.id = gp.id
INNER JOIN pessoa p ON mgc.id_pessoa = p.id
LEFT JOIN papel pap ON mg.id_papel = pap.id
LEFT JOIN pesquisador pesq ON p.id = pesq.id
LEFT JOIN titulacao tit ON pesq.id_titulacao = tit.id
LEFT JOIN organizacao org_campus ON gpc.id_campus = org_campus.id
LEFT JOIN area_conhecimento ac ON gp.id_area_conhecimento = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
LEFT JOIN (
    SELECT id_grupo_pesquisa_cnpq, GROUP_CONCAT(descricao_linha, '; ') AS linhas
    FROM (
        SELECT DISTINCT gplp.id_grupo_pesquisa_cnpq, lp.descricao AS descricao_linha
        FROM grupo_pesquisa_linha_pesquisa gplp
        INNER JOIN linha_pesquisa lp ON gplp.id_linha_pesquisa = lp.id
    ) l_dist
    GROUP BY id_grupo_pesquisa_cnpq
) lin_stat ON gpc.id = lin_stat.id_grupo_pesquisa_cnpq
LEFT JOIN (
    SELECT id_grupo_pesquisa_cnpq, GROUP_CONCAT(nome_parceira, '; ') AS parceiras
    FROM (
        SELECT DISTINCT pg.id_grupo_pesquisa_cnpq, org_p.nome AS nome_parceira
        FROM parceria_grupo pg
        INNER JOIN organizacao org_p ON pg.id_instituicao_parceira = org_p.id
    ) p_dist
    GROUP BY id_grupo_pesquisa_cnpq
) parc_grp_stat ON gpc.id = parc_grp_stat.id_grupo_pesquisa_cnpq;

-- ----------------------------------------------------------------------------
-- 7. vfact_extensao_equipe_execucao_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_extensao_equipe_execucao_resolved;
CREATE VIEW vfact_extensao_equipe_execucao_resolved AS
SELECT
    me.id AS id_membro_equipe,
    a.id AS id_acao,
    i.nome AS titulo_acao,
    atv.id AS id_atividade,
    COALESCE(NULLIF(TRIM(atv.nome), ''), 'Não Informado') AS nome_atividade,
    COALESCE(tatv.nome, 'Não Informado') AS tipo_atividade,
    COALESCE(ta.nome, 'Não Informado') AS tipo_acao,
    COALESCE(nat.nome, 'Não Informado') AS natureza,
    COALESCE(camp_stat.campi, 'Não Informado') AS campus,
    COALESCE(ga.nome, 'Não Informado') AS grande_area,
    me.id_pessoa AS id_pessoa_membro,
    COALESCE(p.nome, 'Não Informado') AS nome_membro,
    COALESCE(v.nome, 'Não Informado') AS vinculo,
    COALESCE(pap.nome, 'Não Informado') AS papel_membro,
    mg.data_inicio,
    mg.data_fim,
    CAST(strftime('%Y', mg.data_inicio) AS INTEGER) AS ano_inicio
FROM membro_equipe_execucao_src me
INNER JOIN membro_grupo mg ON me.id = mg.id
INNER JOIN atividade atv ON me.id_atividade = atv.id
INNER JOIN acao a ON atv.id_acao = a.id
INNER JOIN iniciativa i ON a.id = i.id
LEFT JOIN tipo_atividade tatv ON atv.id_tipo_atividade = tatv.id
LEFT JOIN tipo_acao ta ON a.id_tipo_acao = ta.id
LEFT JOIN natureza nat ON a.id_natureza = nat.id
LEFT JOIN pessoa p ON me.id_pessoa = p.id
LEFT JOIN vinculo v ON me.id_vinculo = v.id
LEFT JOIN papel pap ON mg.id_papel = pap.id
LEFT JOIN area_conhecimento ac ON a.id_area_conhecimento = ac.id
LEFT JOIN grande_area ga ON ac.id_grande_area = ga.id
LEFT JOIN (
    SELECT id_acao, GROUP_CONCAT(nome_campus, '; ') AS campi
    FROM (
        SELECT DISTINCT acamp.id_acao, org_c.nome AS nome_campus
        FROM acao_campus acamp
        INNER JOIN organizacao org_c ON acamp.id_organizacao = org_c.id
        ORDER BY acamp.id_acao, org_c.nome
    ) c_dist
    GROUP BY id_acao
) camp_stat ON a.id = camp_stat.id_acao;

-- ----------------------------------------------------------------------------
-- 8. vfact_pesquisador_curriculo_resolved
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vfact_pesquisador_curriculo_resolved;
CREATE VIEW vfact_pesquisador_curriculo_resolved AS
SELECT
    pl.id AS id_pessoa_pesquisador,
    COALESCE(p.nome, 'Não Informado') AS nome_pesquisador,
    COALESCE(NULLIF(TRIM(pl.id_lattes), ''), 'Não Informado') AS id_lattes,
    CASE
        WHEN org_vinc.id IS NOT NULL AND org_vinc.id_organizacao_pai IS NOT NULL
             AND (
                 LOWER(COALESCE(org_pai.nome, '')) LIKE '%instituto federal%esp%rito santo%'
                 OR LOWER(COALESCE(org_pai.nome, '')) LIKE '%instituto federal%do es%'
             )
            THEN org_vinc.nome
        WHEN org_vinc.id IS NULL
             OR LOWER(org_vinc.nome) LIKE '%instituto federal%esp%rito santo%'
             OR LOWER(org_vinc.nome) LIKE '%instituto federal%do es%'
             OR (
                 LOWER(TRIM(org_vinc.nome)) LIKE 'instituto federal de educa%'
                 AND LOWER(TRIM(org_vinc.nome)) LIKE '%tecnologia'
             )
            THEN 'Não Informado'
        ELSE 'Externo / Não Vinculado'
    END AS campus,
    COALESCE(org_pai.nome, org_vinc.nome, 'Não Informado') AS instituicao_vinculo,
    COALESCE(tit.nome, 'Não Informado') AS titulacao,
    CASE
        WHEN NULLIF(TRIM(pl.bolsa_produtividade), '') IS NOT NULL THEN 1
        ELSE 0
    END AS flag_bolsista_produtividade,
    CASE
        WHEN NULLIF(TRIM(pl.bolsa_produtividade), '') IS NULL THEN 'Sem Bolsa'
        WHEN UPPER(TRIM(pl.bolsa_produtividade)) = 'PQ'
             OR UPPER(TRIM(pl.bolsa_produtividade)) LIKE 'PQ %'
             OR UPPER(TRIM(pl.bolsa_produtividade)) LIKE 'PQ-%'
             OR LOWER(pl.bolsa_produtividade) LIKE '%produtividade em pesquisa%'
            THEN 'PQ'
        WHEN UPPER(TRIM(pl.bolsa_produtividade)) = 'DT'
             OR UPPER(TRIM(pl.bolsa_produtividade)) LIKE 'DT %'
             OR UPPER(TRIM(pl.bolsa_produtividade)) LIKE 'DT-%'
             OR UPPER(TRIM(pl.bolsa_produtividade)) LIKE 'DTI%'
             OR LOWER(pl.bolsa_produtividade) LIKE '%desen. tec%'
             OR LOWER(pl.bolsa_produtividade) LIKE '%desenvolvimento tecnol%'
            THEN 'DT'
        WHEN LOWER(pl.bolsa_produtividade) LIKE '%apoio t%cnico%'
            THEN 'Apoio Técnico'
        ELSE 'Outra Bolsa'
    END AS categoria_bolsa_produtividade,
    COALESCE(NULLIF(TRIM(pl.bolsa_produtividade), ''), 'Sem Bolsa de Produtividade') AS bolsa_produtividade,
    NULLIF(TRIM(pl.data_atualizacao_cv), '') AS data_atualizacao_cv,
    COALESCE(ga_stat.grandes_areas, 'Não Informado') AS grandes_areas,
    COALESCE(ar_stat.areas_atuacao, 'Não Informado') AS areas_atuacao,
    COALESCE(lin_stat.linhas_pesquisa, 'Sem Linha de Pesquisa Informada') AS linhas_pesquisa,
    COALESCE(id_stat.idiomas, 'Não Informado') AS idiomas,
    COALESCE(form_stat.formacoes_academicas, 'Não Informado') AS formacoes_academicas
FROM pessoa_lattes pl
INNER JOIN pessoa p ON pl.id = p.id
LEFT JOIN pesquisador pesq ON pl.id = pesq.id
LEFT JOIN titulacao tit ON pesq.id_titulacao = tit.id
LEFT JOIN organizacao org_vinc ON pesq.id_organizacao = org_vinc.id
LEFT JOIN organizacao org_pai ON org_vinc.id_organizacao_pai = org_pai.id
LEFT JOIN (
    SELECT id_pessoa_lattes, GROUP_CONCAT(nome_ga, '; ') AS grandes_areas
    FROM (
        SELECT DISTINCT aa.id_pessoa_lattes, ga.nome AS nome_ga
        FROM area_atuacao aa
        INNER JOIN grande_area ga ON aa.id_grande_area = ga.id
        WHERE NULLIF(TRIM(ga.nome), '') IS NOT NULL
        ORDER BY aa.id_pessoa_lattes, ga.nome
    ) ga_dist
    GROUP BY id_pessoa_lattes
) ga_stat ON pl.id = ga_stat.id_pessoa_lattes
LEFT JOIN (
    SELECT id_pessoa_lattes, GROUP_CONCAT(nome_area, '; ') AS areas_atuacao
    FROM (
        SELECT DISTINCT aa.id_pessoa_lattes, TRIM(aa.area) AS nome_area
        FROM area_atuacao aa
        WHERE NULLIF(TRIM(aa.area), '') IS NOT NULL
        ORDER BY aa.id_pessoa_lattes, TRIM(aa.area)
    ) ar_dist
    GROUP BY id_pessoa_lattes
) ar_stat ON pl.id = ar_stat.id_pessoa_lattes
LEFT JOIN (
    SELECT id_pessoa_lattes, GROUP_CONCAT(descricao_linha, '; ') AS linhas_pesquisa
    FROM (
        SELECT DISTINCT plp.id_pessoa_lattes, TRIM(lp.descricao) AS descricao_linha
        FROM pesquisador_linha_pesquisa plp
        INNER JOIN linha_pesquisa lp ON plp.id_linha_pesquisa = lp.id
        WHERE NULLIF(TRIM(lp.descricao), '') IS NOT NULL
        ORDER BY plp.id_pessoa_lattes, TRIM(lp.descricao)
    ) l_dist
    GROUP BY id_pessoa_lattes
) lin_stat ON pl.id = lin_stat.id_pessoa_lattes
LEFT JOIN (
    SELECT id_pessoa_lattes, GROUP_CONCAT(nome_idioma, '; ') AS idiomas
    FROM (
        SELECT DISTINCT pi.id_pessoa_lattes, TRIM(idi.nome_idioma) AS nome_idioma
        FROM proficiencia_idioma pi
        INNER JOIN idioma idi ON pi.id_idioma = idi.id
        WHERE NULLIF(TRIM(idi.nome_idioma), '') IS NOT NULL
        ORDER BY pi.id_pessoa_lattes, TRIM(idi.nome_idioma)
    ) i_dist
    GROUP BY id_pessoa_lattes
) id_stat ON pl.id = id_stat.id_pessoa_lattes
LEFT JOIN (
    SELECT id_pessoa_lattes, GROUP_CONCAT(rotulo_formacao, '; ') AS formacoes_academicas
    FROM (
        SELECT DISTINCT
            fa.id_pessoa_lattes,
            CASE
                WHEN NULLIF(TRIM(c.nome), '') IS NOT NULL
                     AND NULLIF(TRIM(org_inst.nome), '') IS NOT NULL
                     AND LENGTH(TRIM(org_inst.nome)) >= 3
                     AND LOWER(TRIM(org_inst.nome)) NOT LIKE '(carga hor%'
                    THEN COALESCE(tf.nome, 'FORMACAO') || ': ' || TRIM(c.nome) || ' (' || TRIM(org_inst.nome) || ')'
                WHEN NULLIF(TRIM(c.nome), '') IS NOT NULL
                    THEN COALESCE(tf.nome, 'FORMACAO') || ': ' || TRIM(c.nome)
                WHEN NULLIF(TRIM(org_inst.nome), '') IS NOT NULL
                     AND LENGTH(TRIM(org_inst.nome)) >= 3
                     AND LOWER(TRIM(org_inst.nome)) NOT LIKE '(carga hor%'
                    THEN tf.nome || ' (' || TRIM(org_inst.nome) || ')'
                ELSE tf.nome
            END AS rotulo_formacao
        FROM formacao_academica fa
        LEFT JOIN tipo_formacao tf ON fa.id_tipo_formacao = tf.id
        LEFT JOIN curso c ON fa.id_curso = c.id
        LEFT JOIN organizacao org_inst ON fa.id_instituicao = org_inst.id
        WHERE (NULLIF(TRIM(c.nome), '') IS NOT NULL OR tf.nome = 'POS_DOUTORADO')
          AND COALESCE(tf.nome, '') NOT IN (
              'ENSINO_MEDIO',
              'ENSINO_MEDIO_2O_GRAU',
              'GRADUACAO_INTERROMPIDA',
              'MESTRADO_INTERROMPIDO'
          )
        ORDER BY fa.id_pessoa_lattes, rotulo_formacao
    ) f_dist
    GROUP BY id_pessoa_lattes
) form_stat ON pl.id = form_stat.id_pessoa_lattes
WHERE NULLIF(TRIM(pl.id_lattes), '') IS NOT NULL;
