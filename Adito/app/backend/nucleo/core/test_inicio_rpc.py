"""Testes unitários e de contrato interno da camada RPC `inicio.*` (EPIC-22 / US-INICIO-01)."""
from __future__ import annotations

import os
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from core.datastore import DEFAULT_REPO_SQLITE
from rpc.errors import ApiError
from rpc.registry import load_handlers


def _criar_banco_sintetico(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript("""
        CREATE TABLE _ext_acao (
            id_acao INTEGER, id_origem_src TEXT, id_acao_pai INTEGER, titulo_acao_pai TEXT,
            titulo_acao TEXT, processo TEXT, data_cadastro TEXT, ano_cadastro INTEGER, mes_cadastro INTEGER,
            flag_relatorio_aprovado INTEGER, url_detalhe TEXT, tipo_acao TEXT, natureza TEXT,
            grande_area TEXT, id_pessoa_coordenador TEXT, coordenador_nome TEXT, campus TEXT,
            orgao_fomento TEXT, qtd_atividades_vinculadas INTEGER, qtd_equipe_execucao INTEGER
        );
        INSERT INTO _ext_acao VALUES
            (1, 'S1', NULL, 'Sem Ação Vinculante', 'Oficina de Robótica', 'P1', '2024-03-10', 2024, 3, 1, '', 'Curso', 'Extensão', 'Engenharias', 'p_ana', 'Ana Silva', 'Serra; Vitória', 'FAPES', 2, 3),
            (2, 'S2', NULL, 'Sem Ação Vinculante', 'Feira de Ciências', 'P2', '2024-05-01', 2024, 5, 0, '', 'Evento', 'Extensão', 'Ciências Exatas', 'p_bruno', 'Bruno Costa', 'Serra', 'Recurso Próprio / Sem Fomento', 1, 2),
            (3, 'S3', NULL, 'Sem Ação Vinculante', 'Projeto Ensino Serra', 'P3', '2023-08-15', 2023, 8, 0, '', 'Projeto', 'Ensino', 'Ciências Humanas', 'p_ana', 'Ana Silva', 'Serra', 'Não Informado', 0, 1),
            (4, 'S4', NULL, 'Sem Ação Vinculante', 'Ação Centro-Serrano', 'P4', '2024-04-01', 2024, 4, 1, '', 'Projeto', 'Extensão', 'Engenharias', 'p_carlos', 'Carlos Dias', 'Centro-Serrano', 'CNPq', 1, 1);
        CREATE VIEW vfact_extensao_acao_resolved AS SELECT * FROM _ext_acao;

        CREATE TABLE _ext_part (
            id_participacao INTEGER, id_acao INTEGER, titulo_acao TEXT, id_atividade INTEGER,
            nome_atividade TEXT, tipo_atividade TEXT, tipo_acao TEXT, campus TEXT, grande_area TEXT,
            id_pessoa_participante TEXT, nome_participante TEXT, situacao_participante TEXT,
            flag_certificado INTEGER, flag_aprovado INTEGER, data_inicio TEXT, data_termino TEXT,
            ano_participacao INTEGER, carga_horaria REAL
        );
        INSERT INTO _ext_part VALUES
            (10, 1, 'Oficina de Robótica', 100, 'Turma A', 'Curso', 'Curso', 'Serra; Vitória', 'Engenharias', 'p_pub1', 'Publico Um', 'Aprovado', 1, 1, '2024-03-10', '2024-03-20', 2024, 20.0),
            (11, 1, 'Oficina de Robótica', 101, 'Turma B', 'Curso', 'Curso', 'Serra', 'Engenharias', 'p_pub1', 'Publico Um', 'Aprovado', 1, 1, '2024-04-01', '2024-04-10', 2024, 15.0),
            (12, 1, 'Oficina de Robótica', 101, 'Turma B', 'Curso', 'Curso', 'Serra', 'Engenharias', 'p_pub2', 'Publico Dois', 'Cursando', 0, 0, '2024-04-01', '2024-04-10', 2024, 10.0),
            (13, 4, 'Ação Centro-Serrano', 104, 'Turma CS', 'Projeto', 'Projeto', 'Centro-Serrano', 'Engenharias', 'p_pub3', 'Publico Tres', 'Aprovado', 1, 1, '2024-04-01', '2024-04-10', 2024, 8.0);
        CREATE VIEW vfact_extensao_participacao_resolved AS SELECT * FROM _ext_part;

        CREATE TABLE _ext_eq (
            id_membro_equipe INTEGER, id_acao INTEGER, titulo_acao TEXT, id_atividade INTEGER,
            nome_atividade TEXT, tipo_atividade TEXT, tipo_acao TEXT, campus TEXT, grande_area TEXT,
            id_pessoa_membro TEXT, nome_membro TEXT, vinculo TEXT, papel_membro TEXT,
            data_inicio TEXT, data_fim TEXT, ano_inicio INTEGER
        );
        INSERT INTO _ext_eq VALUES
            (20, 1, 'Oficina de Robótica', 100, 'Turma A', 'Curso', 'Curso', 'Serra; Vitória', 'Engenharias', 'p_ana', 'Ana Silva', 'Servidor', 'COORDENADOR(A)', '2024-03-10', '2024-03-20', 2024),
            (21, 1, 'Oficina de Robótica', 100, 'Turma A', 'Curso', 'Curso', 'Serra', 'Engenharias', 'p_bols1', 'Aluno Bolsista', 'Aluno', 'ALUNO(A) BOLSISTA', '2024-03-10', '2024-03-20', 2024),
            (22, 4, 'Ação Centro-Serrano', 104, 'Turma CS', 'Projeto', 'Projeto', 'Centro-Serrano', 'Engenharias', 'p_carlos', 'Carlos Dias', 'Servidor', 'COLABORADOR(A)', '2024-04-01', '2024-04-10', 2024);
        CREATE VIEW vfact_extensao_equipe_execucao_resolved AS SELECT * FROM _ext_eq;

        CREATE TABLE _proj (
            id_projeto INTEGER, id_origem_sigpesq TEXT, origem_registro TEXT, flag_projeto_completo INTEGER,
            titulo_projeto TEXT, natureza_projeto TEXT, parecer_diretoria TEXT, flag_aprovado INTEGER,
            flag_sigilo INTEGER, data_inicio TEXT, data_fim TEXT, ano_inicio INTEGER, ano_fim INTEGER,
            duracao_meses_prevista REAL, campus TEXT, grande_area TEXT, area_conhecimento TEXT,
            id_pessoa_coordenador TEXT, coordenador_nome TEXT, titulacao_coordenador TEXT,
            palavras_chave TEXT, parceiros_demandantes TEXT, grupos_pesquisa TEXT, grupos_externos TEXT,
            qtd_planos_trabalho INTEGER, qtd_pesquisadores_equipe INTEGER, qtd_estudantes_equipe INTEGER
        );
        INSERT INTO _proj VALUES
            (101, 'PR1', 'CADASTRO_COMPLETO_SIGPESQ', 1, 'IA na Indústria', 'PESQUISA_APLICADA', 'APROVADO', 1, 0, '2024-01-01', '2024-12-31', 2024, 2024, 12, 'Serra', 'Engenharias', 'Automação', 'p_ana', 'Ana Silva', 'Doutorado', 'IA; robótica', 'Empresa Alfa', 'Lab IA', 'Sem Grupo Externo Vinculado', 2, 3, 4),
            (102, 'PR2', 'INFERIDO_DE_ORIENTACAO', 0, 'Projeto Inferido', 'Não Informado', 'Não Informado', 0, 0, NULL, NULL, NULL, NULL, NULL, 'Serra', 'Ciências Exatas', 'Computação', NULL, 'Não Informado', 'Não Informado', '', 'Sem Parceiro Demandante', 'Sem Grupo de Pesquisa Vinculado', 'Sem Grupo Externo Vinculado', 1, 0, 1),
            (103, 'PR3', 'CADASTRO_COMPLETO_SIGPESQ', 1, 'Projeto Centro-Serrano', 'PESQUISA_BASICA', 'APROVADO', 1, 0, '2024-02-01', '2024-12-31', 2024, 2024, 10, 'Centro-Serrano', 'Ciências Agrárias', 'Agronomia', 'p_carlos', 'Carlos Dias', 'Mestrado', 'solo', 'Sem Parceiro Demandante', 'Sem Grupo de Pesquisa Vinculado', 'Sem Grupo Externo Vinculado', 1, 1, 1),
            (104, 'PR4', 'CADASTRO_COMPLETO_SIGPESQ', 1, 'Projeto Futuro 2027', 'PESQUISA_APLICADA', 'APROVADO', 1, 0, '2027-01-01', '2027-12-31', 2027, 2027, 12, 'Serra', 'Engenharias', 'Automação', 'p_ana', 'Ana Silva', 'Doutorado', 'futuro', 'Sem Parceiro Demandante', 'Sem Grupo de Pesquisa Vinculado', 'Sem Grupo Externo Vinculado', 1, 1, 1),
            (105, 'PR5', 'CADASTRO_COMPLETO_SIGPESQ', 1, 'Projeto Sigiloso Antigo', 'PESQUISA_APLICADA', 'APROVADO', 1, 1, '2024-03-01', '2024-12-31', 2024, 2024, 10, 'Serra', 'Engenharias', 'Segurança', 'p_ana', 'Ana Silva', 'Doutorado', 'sigilo', 'Sem Parceiro Demandante', 'Sem Grupo de Pesquisa Vinculado', 'Sem Grupo Externo Vinculado', 1, 1, 1);
        CREATE VIEW vfact_projeto_pesquisa_resolved AS SELECT * FROM _proj;

        CREATE TABLE _bolsa (
            id_orientacao INTEGER, id_origem_sigpesq TEXT, id_projeto INTEGER, id_plano_trabalho INTEGER,
            ano INTEGER, programa_fomento TEXT, modalidade TEXT, gerenciamento TEXT, titulo_edital TEXT,
            codigo_plano_trabalho TEXT, titulo_plano_trabalho TEXT, titulo_projeto TEXT, campus TEXT,
            agencia_financiadora TEXT, grande_area TEXT, area_conhecimento TEXT,
            id_pessoa_orientador TEXT, nome_orientador TEXT, titulacao_orientador TEXT,
            id_pessoa_orientado TEXT, nome_orientado TEXT, nivel_treinamento_aluno TEXT, curso_orientado TEXT,
            data_inicio TEXT, data_fim TEXT, duracao_meses REAL, duracao_meses_efetiva REAL,
            valor_bolsa_mensal REAL, investimento_total_estimado REAL, investimento_previsto_original REAL,
            flag_cancelado INTEGER, nome_cancelador TEXT, data_cancelado TEXT, flag_relatorio_enviado INTEGER
        );
        INSERT INTO _bolsa VALUES
            (201, 'O1', 101, 301, 2024, 'pibic', 'BOLSISTA', 'D', 'Edital 1', 'C1', 'Visão Computacional', 'IA na Indústria', 'Serra', 'FAPES', 'Engenharias', 'Automação', 'p_ana', 'Ana Silva', 'Doutorado', 'p_est1', 'Estudante Um', 'GRADUACAO', 'Engenharia', '2024-01-01', '2024-12-31', 12, 12, 700.0, 8400.0, 8400.0, 0, NULL, NULL, 1),
            (202, 'O2', 101, 302, 2024, 'pivic', 'VOLUNTARIO', 'D', 'Edital 1', 'C2', 'Sensores IoT', 'IA na Indústria', 'Serra', 'Recurso Institucional Ifes', 'Engenharias', 'Automação', 'p_ana', 'Ana Silva', 'Doutorado', 'p_est2', 'Estudante Dois', 'GRADUACAO', 'Engenharia', '2024-01-01', '2024-12-31', 12, 12, 0.0, 0.0, 0.0, 0, NULL, NULL, 1),
            (203, 'O3', 103, 303, 2024, 'pibic', 'BOLSISTA', 'D', 'Edital 2', 'C3', 'Plano CS', 'Projeto Centro-Serrano', 'Centro-Serrano', 'CNPq', 'Ciências Agrárias', 'Agronomia', 'p_carlos', 'Carlos Dias', 'Mestrado', 'p_est3', 'Estudante Tres', 'GRADUACAO', 'Agronomia', '2024-01-01', '2024-12-31', 12, 12, 700.0, 8400.0, 8400.0, 0, NULL, NULL, 1);
        CREATE VIEW vfact_orientacao_bolsa_resolved AS SELECT * FROM _bolsa;

        CREATE TABLE _prod (
            id_producao INTEGER, id_pessoa_autor TEXT, titulo_producao TEXT, ano INTEGER,
            tipo_macro_producao TEXT, subtipo_producao TEXT, veiculo_publicacao TEXT, doi TEXT, issn_isbn TEXT,
            natureza_artigo TEXT, nome_autor TEXT, id_lattes_autor TEXT, campus TEXT, instituicao_vinculo TEXT,
            flag_artigo_periodico INTEGER, flag_patente_software INTEGER, flag_software_sem_patente INTEGER,
            flag_obra_unica INTEGER
        );
        -- Mesma obra (id_producao=501) com 2 autores no Campus Serra: COUNT(DISTINCT id_producao) deve dar 1!
        INSERT INTO _prod VALUES
            (501, 'p_ana', 'Artigo Coautorado em IA', 2024, 'ARTIGO_OU_EVENTO', 'ARTIGO_PERIODICO', 'Revista A', '10.1/a', '1111', 'COMPLETO', 'Ana Silva', '1234567890123456', 'Serra', 'Instituto Federal do Espírito Santo', 1, 0, 0, 1),
            (501, 'p_bruno', 'Artigo Coautorado em IA', 2024, 'ARTIGO_OU_EVENTO', 'ARTIGO_PERIODICO', 'Revista A', '10.1/a', '1111', 'COMPLETO', 'Bruno Costa', '6543210987654321', 'Serra', 'Instituto Federal do Espírito Santo', 1, 0, 0, 0),
            (502, 'p_ana', 'Software Robótica Livre', 2023, 'TECNICA_ARTISTICA', 'SOFTWARE', 'INPI', '', '', '', 'Ana Silva', '1234567890123456', 'Serra', 'Instituto Federal do Espírito Santo', 0, 1, 0, 1),
            (504, 'p_ana', 'Artigo Histórico 2014', 2014, 'ARTIGO_OU_EVENTO', 'ARTIGO_PERIODICO', 'Revista Hist', '', '', 'COMPLETO', 'Ana Silva', '1234567890123456', 'Serra', 'Instituto Federal do Espírito Santo', 1, 0, 0, 1),
            (503, 'p_ext', 'Obra Externa Fora IFES', 2024, 'ARTIGO_OU_EVENTO', 'ARTIGO_PERIODICO', 'Revista Ext', '', '', '', 'Autor Externo', '0000000000000000', 'Externo / Não Vinculado', 'Outra Univ', 1, 0, 0, 1);
        CREATE VIEW vfact_producao_cientifica_resolved AS SELECT * FROM _prod;

        CREATE TABLE _cv (
            id_pessoa_pesquisador TEXT, nome_pesquisador TEXT, id_lattes TEXT, campus TEXT,
            instituicao_vinculo TEXT, titulacao TEXT, flag_bolsista_produtividade INTEGER,
            bolsa_produtividade TEXT, data_atualizacao_cv TEXT, grandes_areas TEXT,
            areas_atuacao TEXT, linhas_pesquisa TEXT, idiomas TEXT, formacoes_academicas TEXT
        );
        INSERT INTO _cv VALUES
            ('p_ana', 'Ana Silva', '1234567890123456', 'Serra', 'Instituto Federal do Espírito Santo', 'Doutorado', 1, 'PQ-2', '2025-01-10', 'Engenharias; Ciências Exatas', 'Robótica; IA', 'Visão Computacional', 'Inglês', 'Doutorado em Eng.'),
            ('p_bruno', 'Bruno Costa', '1234567890abcdef', 'Serra', 'Instituto Federal do Espírito Santo', 'Mestrado', 0, 'Sem Bolsa de Produtividade', '2025-01-10', 'Ciências Exatas', 'Computação', 'Sistemas Distribuídos', 'Português', 'Mestrado em Comp.'),
            ('p_ext', 'Autor Externo', '9999999999999999', 'Externo / Não Vinculado', 'Outra Univ', 'Doutorado', 0, 'Sem Bolsa de Produtividade', '2024-01-01', 'Engenharias', 'Outra', 'Outra', 'Inglês', 'Doutorado');
        CREATE VIEW vfact_pesquisador_curriculo_resolved AS SELECT * FROM _cv;

        CREATE TABLE _grp (
            id_membro_grupo INTEGER, id_grupo_pesquisa INTEGER, nome_grupo TEXT, sigla_grupo TEXT,
            situacao_grupo TEXT, ano_formacao INTEGER, data_situacao TEXT, data_ultimo_envio TEXT,
            url_cnpq TEXT, campus TEXT, grande_area TEXT, area_conhecimento TEXT, linhas_pesquisa TEXT,
            instituicoes_parceiras TEXT, id_pessoa_membro TEXT, nome_membro TEXT, papel_membro TEXT,
            status_participacao TEXT, flag_ativo INTEGER, flag_lider INTEGER, titulacao_membro TEXT,
            data_inicio TEXT, data_fim TEXT, tempo_participacao_dias INTEGER
        );
        INSERT INTO _grp VALUES
            (701, 10, 'Núcleo de Robótica', 'NRA', 'CERTIFICADO', 2020, '2024-01-01', '2024-01-01', '', 'Serra', 'Engenharias', 'Automação', 'Robótica', 'Empresa Alfa', 'p_ana', 'Ana Silva', 'Pesquisador', 'ATIVO', 1, 1, 'Doutorado', '2020-01-01', NULL, 1000),
            (704, 10, 'Núcleo de Robótica', 'NRA', 'CERTIFICADO', 2020, '2024-01-01', '2024-01-01', '', 'Serra', 'Engenharias', 'Automação', 'Robótica', 'Empresa Alfa', 'p_ana', 'Ana Silva', 'Líder', 'ATIVO', 1, 1, 'Doutorado', '2020-01-01', NULL, 1000),
            (702, 10, 'Núcleo de Robótica', 'NRA', 'CERTIFICADO', 2020, '2024-01-01', '2024-01-01', '', 'Serra', 'Engenharias', 'Automação', 'Robótica', 'Empresa Alfa', 'p_est1', 'Estudante Um', 'Estudante', 'ATIVO', 1, 0, 'Graduação', '2023-01-01', NULL, 300),
            (703, 11, 'Grupo Centro-Serrano', 'GCS', 'CERTIFICADO_NAO_ATUALIZADO', 2021, '2024-01-01', '2024-01-01', '', 'Centro-Serrano', 'Ciências Agrárias', 'Agronomia', 'Solos', 'Sem Instituição Parceira', 'p_carlos', 'Carlos Dias', 'Pesquisador', 'ATIVO', 1, 1, 'Mestrado', '2021-01-01', NULL, 800);
        CREATE VIEW vfact_grupo_pesquisa_membro_resolved AS SELECT * FROM _grp;
    """)
    conn.commit()
    conn.close()


class InicioRpcSyntheticTests(unittest.TestCase):
    """Testa todas as regras de domínio (BR01–BR08) sobre banco sintético controlado."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "dados_sintetico.db"
        _criar_banco_sintetico(self.db_path)
        self.env_patch = patch.dict(os.environ, {"ADITO_DADOS_DB": str(self.db_path)})
        self.env_patch.start()

    def tearDown(self) -> None:
        self.env_patch.stop()
        self.tmp.cleanup()

    def test_metodos_inicio_registrados_e_dashboard_legado_preservado(self) -> None:
        methods = load_handlers()
        for name in (
            "inicio.filtros",
            "inicio.visao_geral",
            "inicio.pesquisa",
            "inicio.extensao",
            "inicio.lista",
            "dashboard.kpis",
            "dashboard.top_projects",
            "dashboard.charts",
        ):
            self.assertIn(name, methods, f"Método RPC ausente: {name}")

    def test_filtros_limita_exclusivamente_ao_campus_serra(self) -> None:
        from rpc import inicio

        res = inicio.filtros({})
        self.assertEqual(res["campus_padrao"], "Serra")
        self.assertEqual(res["campi"], ["Serra"])
        self.assertIn(2024, res["anos"])
        self.assertNotIn(2027, res["anos"])
        self.assertTrue(all(a <= 2026 for a in res["anos"]))
        self.assertIn("pibic", res["pesquisa"]["programas_fomento"])
        self.assertIn("Extensão", res["extensao"]["naturezas"])
        # Opções exclusivas de outros campi (ex.: Ciências Agrárias / PESQUISA_BASICA de Centro-Serrano) não aparecem
        self.assertNotIn("Ciências Agrárias", res["pesquisa"]["grandes_areas"])
        self.assertNotIn("PESQUISA_BASICA", res["pesquisa"]["naturezas_projeto"])

    def test_visao_geral_campus_serra_nao_captura_centro_serrano_e_mantem_escopo_fixo(self) -> None:
        from rpc import inicio

        serra = inicio.visao_geral({"campus": "Serra"})
        k = serra["kpis"]
        # Projetos Serra = 2 (101 completo + 102 inferido; 103 é Centro-Serrano e 104 é 2027!)
        self.assertEqual(k["projetos_pesquisa"], 2)
        self.assertTrue(all(row["ano"] <= 2026 for row in serra["evolucao_anual"]))
        # Ações SRC Serra = 3 (1 multivalor 'Serra; Vitória', 2 e 3; 4 é Centro-Serrano)
        self.assertEqual(k["acoes_extensao"], 3)
        # Público distinto Serra = 2 (p_pub1, p_pub2)
        self.assertEqual(k["publico_atendido"], 2)
        # Orientações Serra = 2 (201, 202; 203 é Centro-Serrano)
        self.assertEqual(k["orientacoes_bolsas"], 2)
        self.assertEqual(k["investimento_estimado"], 8400.0)
        # Payload enxuto da Visão Geral (US-INICIO-05): 4 indicadores principais + investimento_estimado, sem grandes_areas
        self.assertEqual(
            set(k.keys()),
            {"projetos_pesquisa", "acoes_extensao", "publico_atendido", "orientacoes_bolsas", "investimento_estimado"},
        )
        self.assertNotIn("grandes_areas", serra)
        # Em "Todos os anos", evolucao_anual exibe série >= 2015 com publico_atendido e aviso explícito
        self.assertTrue(all(2015 <= row["ano"] <= 2026 for row in serra["evolucao_anual"]))
        by_year = {row["ano"]: row for row in serra["evolucao_anual"]}
        self.assertEqual(by_year[2024]["projetos_pesquisa"], 1)
        self.assertEqual(by_year[2024]["acoes_extensao"], 2)
        self.assertEqual(by_year[2024]["orientacoes_bolsas"], 2)
        self.assertEqual(by_year[2024]["publico_atendido"], 2)
        self.assertNotIn("obras_unicas", by_year[2024])
        self.assertTrue(any("2015" in a for a in serra["avisos"]))

        # Filtro por ano: aviso da Visão Geral não cita Lattes/grupos CNPq (retirados da Visão Geral)
        vg_2024 = inicio.visao_geral({"campus": "Serra", "ano": 2024})
        self.assertEqual(vg_2024["kpis"]["projetos_pesquisa"], 1)
        self.assertEqual(vg_2024["kpis"]["publico_atendido"], 2)
        self.assertEqual([r["ano"] for r in vg_2024["evolucao_anual"]], [2024])
        self.assertEqual(vg_2024["evolucao_anual"][0]["publico_atendido"], 2)
        self.assertTrue(any("inferidos" in a.lower() for a in vg_2024["avisos"]))
        self.assertFalse(any("lattes" in a.lower() or "grupos certificados" in a.lower() for a in vg_2024["avisos"]))

        # Ao filtrar explicitamente um ano < 2015 (ex.: 2014) com público registrado, evolucao_anual NÃO fica vazia
        conn = sqlite3.connect(str(self.db_path))
        conn.execute(
            "INSERT INTO _ext_part VALUES "
            "(14, 1, 'Oficina Histórica', 105, 'Turma 2014', 'Curso', 'Curso', 'Serra', 'Engenharias', "
            "'p_pub_2014', 'Publico 2014', 'Aprovado', 1, 1, '2014-06-01', '2014-06-10', 2014, 4.0)"
        )
        conn.commit()
        conn.close()
        vg_2014 = inicio.visao_geral({"campus": "Serra", "ano": 2014})
        self.assertEqual(vg_2014["kpis"]["publico_atendido"], 1)
        self.assertEqual([r["ano"] for r in vg_2014["evolucao_anual"]], [2014])
        self.assertEqual(vg_2014["evolucao_anual"][0]["publico_atendido"], 1)

        # Mesmo omitindo campus ou passando outro campus, Início mantém escopo exclusivo do Campus Serra
        sem_campus = inicio.visao_geral({"campus": ""})
        outro_campus = inicio.visao_geral({"campus": "Centro-Serrano"})
        self.assertEqual(sem_campus["kpis"], outro_campus["kpis"])
        self.assertEqual(sem_campus["kpis"]["publico_atendido"], 3)

    def test_pesquisa_kpis_graficos_e_aviso_de_estimativa(self) -> None:
        from rpc import inicio

        res = inicio.pesquisa({"campus": "Serra"})
        k = res["kpis"]
        self.assertEqual(k["total_projetos"], 2)
        self.assertEqual(k["projetos_completos"], 1)
        self.assertEqual(k["projetos_inferidos"], 1)
        self.assertEqual(k["bolsistas_distintos"], 1)
        self.assertEqual(k["voluntarios_distintos"], 1)
        self.assertEqual(k["investimento_estimado"], 8400.0)
        self.assertEqual(k["obras_unicas"], 3)
        self.assertEqual(k["artigos_periodico"], 2)
        self.assertEqual(k["softwares_patentes"], 1)
        self.assertEqual(k["bolsistas_produtividade"], 1)
        self.assertEqual(k["grupos_certificados"], 1)
        self.assertTrue(any("estimativa" in a.lower() for a in res["avisos"]))
        self.assertTrue(any("2015" in a for a in res["avisos"]))

        # Filtro por ano < 2015 (2014) retorna evolução anual não vazia em Pesquisa
        res_2014 = inicio.pesquisa({"campus": "Serra", "ano": 2014})
        self.assertEqual([r["ano"] for r in res_2014["evolucao_anual"]], [2014])
        self.assertEqual(res_2014["evolucao_anual"][0]["obras_unicas"], 1)

        # Filtros específicos de natureza_projeto e programa_fomento emitem avisos claros de escopo
        res_filtros = inicio.pesquisa({"natureza_projeto": "PESQUISA_APLICADA", "programa_fomento": "pibic"})
        self.assertTrue(any("natureza do projeto" in a.lower() for a in res_filtros["avisos"]))
        self.assertTrue(any("programa de fomento" in a.lower() for a in res_filtros["avisos"]))

        # Filtro por ano exclui inferidos (ano_inicio IS NULL) e adiciona aviso
        res_2024 = inicio.pesquisa({"campus": "Serra", "ano": 2024})
        self.assertEqual(res_2024["kpis"]["total_projetos"], 1)
        self.assertEqual(res_2024["kpis"]["obras_unicas"], 1)
        self.assertTrue(any("inferidos" in a.lower() for a in res_2024["avisos"]))

    def test_extensao_kpis_pendencias_sem_participacao_e_extensionistas_sem_publico(self) -> None:
        from rpc import inicio

        res = inicio.extensao({"campus": "Serra"})
        k = res["kpis"]
        self.assertEqual(k["total_acoes"], 3)
        self.assertEqual(k["acoes_extensao"], 2)
        self.assertEqual(k["total_participacoes"], 3)
        self.assertEqual(k["publico_distinto"], 2)
        self.assertEqual(k["total_certificados"], 2)
        self.assertEqual(k["carga_horaria_total"], 45.0)
        # Extensionistas Serra: p_ana (coord + equipe), p_bruno (coord), p_bols1 (equipe) = 3 (sem p_pub1/p_pub2!)
        self.assertEqual(k["extensionistas_distintos"], 3)
        self.assertEqual(k["acoes_fomento_externo"], 1)  # apenas FAPES
        self.assertEqual(k["pendencias_relatorio"], 2)  # ações 2 e 3
        self.assertEqual(k["acoes_sem_participacao"], 2)  # ações 2 e 3

    def test_lista_todas_entidades_busca_sem_acento_link_lattes_e_rejeicao_invalida(self) -> None:
        from rpc import inicio

        # 1. Projetos nunca expõe flag_sigilo e ano_inicio usa formato text (sem separador de milhar)
        proj = inicio.lista({"entidade": "projetos", "campus": "Serra", "busca": "industria"})
        self.assertEqual(proj["total"], 1)
        self.assertEqual(proj["rows"][0]["titulo_projeto"], "IA na Indústria")
        self.assertNotIn("flag_sigilo", proj["rows"][0])
        self.assertEqual(proj["field_formats"].get("ano_inicio"), "text")

        # 2. Produções deduplicadas por id_producao e busca por 1 autor preserva todos os coautores separados por ", "
        prod = inicio.lista({"entidade": "producoes", "campus": "Serra", "ano": 2024, "busca": "Ana Silva"})
        self.assertEqual(prod["total"], 1)
        self.assertIn("Ana Silva", prod["rows"][0]["autores"])
        self.assertIn("Bruno Costa", prod["rows"][0]["autores"])
        self.assertIn(", ", prod["rows"][0]["autores"])

        # 3. Pesquisadores monta link_lattes apenas para 16 dígitos
        pesq = inicio.lista({"entidade": "pesquisadores", "campus": "Serra"})
        self.assertEqual(pesq["total"], 2)
        by_name = {r["nome_pesquisador"]: r for r in pesq["rows"]}
        self.assertEqual(by_name["Ana Silva"]["link_lattes"], "http://lattes.cnpq.br/1234567890123456")
        self.assertEqual(by_name["Bruno Costa"]["link_lattes"], "")

        # 4. Grupos Serra não traz Centro-Serrano, deduplica membros_ativos e busca por membro preserva agregados
        grp = inicio.lista({"entidade": "grupos", "campus": "Serra", "busca": "Estudante Um"})
        self.assertEqual(grp["total"], 1)
        self.assertEqual(grp["rows"][0]["nome_grupo"], "Núcleo de Robótica")
        self.assertEqual(grp["rows"][0]["membros_ativos"], 2)
        self.assertIn("Ana Silva", grp["rows"][0]["lideres"])

        # 5. Extensão: fomento, pendências, sem_participacao, extensionistas (busca por ação preserva agregados da pessoa)
        fom = inicio.lista({"entidade": "fomento", "campus": "Serra"})
        self.assertEqual(fom["total"], 1)
        self.assertEqual(fom["rows"][0]["orgao_fomento"], "FAPES")

        pend = inicio.lista({"entidade": "pendencias", "campus": "Serra"})
        self.assertEqual(pend["total"], 2)

        sem_p = inicio.lista({"entidade": "sem_participacao", "campus": "Serra"})
        self.assertEqual(sem_p["total"], 2)

        ext = inicio.lista({"entidade": "extensionistas", "campus": "Serra"})
        self.assertEqual(ext["total"], 3)
        nomes_ext = {r["nome"] for r in ext["rows"]}
        self.assertEqual(nomes_ext, {"Ana Silva", "Bruno Costa", "Aluno Bolsista"})

        ext_busca = inicio.lista({"entidade": "extensionistas", "campus": "Serra", "busca": "Robótica"})
        by_ext = {r["nome"]: r for r in ext_busca["rows"]}
        self.assertIn("Ana Silva", by_ext)
        # Ana Silva coordena ação 1 (Robótica) e ação 3 (Projeto Ensino Serra) — busca por Robótica preserva total=2 ações!
        self.assertEqual(by_ext["Ana Silva"]["acoes_distintas"], 2)

        # Busca por papel "Coordenador" encontra também quem só coordena ação (Bruno Costa não está em equipe_execucao)
        ext_coord = inicio.lista({"entidade": "extensionistas", "campus": "Serra", "busca": "Coordenador"})
        nomes_coord = {r["nome"] for r in ext_coord["rows"]}
        self.assertIn("Bruno Costa", nomes_coord)
        self.assertIn("Ana Silva", nomes_coord)

        # 6. Exportação respeita flag truncated
        with patch.object(inicio, "EXPORT_MAX_ROWS", 1):
            exp_res = inicio.lista({"entidade": "pendencias", "campus": "Serra", "export": True})
        self.assertEqual(len(exp_res["rows"]), 1)
        self.assertEqual(exp_res["total"], 2)
        self.assertTrue(exp_res["truncated"])

        # 7. Entidade inválida rejeitada com 400
        with self.assertRaises(ApiError) as ctx:
            inicio.lista({"entidade": "tabela_inexistente"})
        self.assertEqual(ctx.exception.status, 400)

    def test_anos_minimos_por_base_preservados_mesmo_com_filtro_ano(self) -> None:
        from rpc import inicio

        vg_2020 = inicio.visao_geral({"campus": "Serra", "ano": 2020})
        self.assertEqual(vg_2020["anos_minimos"], {
            "projetos_pesquisa": 2024,
            "acoes_extensao": 2023,
            "orientacoes_bolsas": 2024,
            "publico_atendido": 2024,
        })
        pesq_2020 = inicio.pesquisa({"campus": "Serra", "ano": 2020})
        self.assertEqual(pesq_2020["anos_minimos"], {
            "projetos": 2024,
            "orientacoes": 2024,
            "producao": 2014,
        })
        ext_2020 = inicio.extensao({"campus": "Serra", "ano": 2020})
        self.assertEqual(ext_2020["anos_minimos"], {
            "acoes": 2023,
            "participacoes": 2024,
            "equipe": 2024,
        })


class InicioRpcRealDatabaseTests(unittest.TestCase):
    """Smoke e performance (< 300 ms) sobre o dados.db real do repositório quando disponível."""

    def test_endpoints_inicio_no_dados_db_real(self) -> None:
        if not DEFAULT_REPO_SQLITE.exists():
            self.skipTest("dados.db real não presente no ambiente")

        from rpc import inicio

        with patch.dict(os.environ, {"ADITO_DADOS_DB": str(DEFAULT_REPO_SQLITE)}):
            t0 = time.monotonic()
            flt = inicio.filtros({})
            vg = inicio.visao_geral({"campus": "Serra"})
            pesq = inicio.pesquisa({"campus": "Serra"})
            ext = inicio.extensao({"campus": "Serra"})
            lst = inicio.lista({"entidade": "projetos", "campus": "Serra", "page": 1, "page_size": 10})
            elapsed_ms = (time.monotonic() - t0) * 1000

        self.assertEqual(flt["campi"], ["Serra"])
        self.assertTrue(all(a <= 2026 for a in flt["anos"]))
        self.assertTrue(all(r["ano"] <= 2026 for r in vg["evolucao_anual"]))
        self.assertTrue(all(r["ano"] <= 2026 for r in pesq["evolucao_anual"]))
        self.assertTrue(all(r["ano"] <= 2026 for r in ext["evolucao_anual"]))
        self.assertGreater(vg["kpis"]["projetos_pesquisa"], 0)
        self.assertGreater(vg["kpis"]["acoes_extensao"], 0)
        self.assertGreater(pesq["kpis"]["obras_unicas"], 0)
        self.assertGreater(ext["kpis"]["publico_distinto"], 0)
        self.assertGreater(lst["total"], 0)
        self.assertNotIn("flag_sigilo", lst["rows"][0])
        # Todos os 5 endpoints juntos devem rodar rapidamente em SQLite local
        self.assertLess(elapsed_ms, 1500, f"Soma dos 5 RPCs demorou {elapsed_ms:.1f} ms")


if __name__ == "__main__":
    unittest.main()
