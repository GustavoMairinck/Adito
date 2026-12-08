"""
Testes unitários e de integração do Datastore SQLite (dados.db) e Authorizer de Segurança.
Execução: PYTHONPATH=Adito/app/backend/nucleo Adito/app/.venv/bin/python -m unittest core.test_datastore_sqlite
"""
from __future__ import annotations

import os
import sqlite3
import sys
import unittest
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[5]
NUCLEO_DIR = RAIZ_REPO / "Adito" / "app" / "backend" / "nucleo"
DADOS_DB_PATH = RAIZ_REPO / "Adito" / "app" / "data" / "dados.db"

if str(NUCLEO_DIR) not in sys.path:
    sys.path.insert(0, str(NUCLEO_DIR))

from core.datastore import (
    ReadPolicy,
    close_dados,
    connect_dados,
    custom_like,
    strip_accents,
    transpile_sql,
)


class DatastoreSQLiteSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DADOS_DB_PATH.exists():
            raise unittest.SkipTest(f"dados.db não encontrado em {DADOS_DB_PATH}")

    def setUp(self):
        close_dados()

    def tearDown(self):
        close_dados()

    def test_strip_accents(self):
        self.assertEqual(strip_accents("Vitória"), "vitoria")
        self.assertEqual(strip_accents("AÇÃO de EXTENSÃO"), "acao de extensao")
        self.assertEqual(strip_accents("José Da Silva"), "jose da silva")
        self.assertEqual(strip_accents(None), "")

    def test_custom_like_direto(self):
        self.assertEqual(custom_like("%vitoria%", "Campus Vitória"), 1)
        self.assertEqual(custom_like("%serra%", "Campus SERRA"), 1)
        self.assertEqual(custom_like("%acoes%", "Ações Comunitárias"), 1)
        self.assertEqual(custom_like("%nao_existe%", "Campus Vitória"), 0)

    def test_custom_like_com_escape(self):
        # `x LIKE y ESCAPE z` chama like/3: segue sem acento e sem caixa, e o escape vale.
        self.assertEqual(custom_like("%robotica%", "Robótica educacional 100%", "!"), 1)
        self.assertEqual(custom_like("%ACAO%", "AÇÃO", "!"), 1)
        self.assertEqual(custom_like("%100!%%", "Robótica educacional 100%", "!"), 1)
        self.assertEqual(custom_like("%100!%%", "Robótica educacional 1000", "!"), 0)
        self.assertEqual(custom_like("%a!_b%", "a_b", "!"), 1)
        self.assertEqual(custom_like("%a!_b%", "axb", "!"), 0)
        self.assertEqual(custom_like("%!!%", "sim!", "!"), 1)
        with self.assertRaises(ValueError):
            custom_like("%a%", "a", "!!")

    def test_authorizer_bloqueia_mutacoes_e_ddl(self):
        conn = connect_dados(path=DADOS_DB_PATH)
        try:
            # SELECT em view é permitido
            cur = conn.execute("SELECT COUNT(*) FROM vfact_extensao_acao_resolved")
            count = cur.fetchone()[0]
            self.assertGreater(count, 0)

            # PRAGMA de leitura seguro é permitido
            cur_info = conn._conn.execute("PRAGMA table_info(vfact_extensao_acao_resolved)")
            self.assertGreater(len(cur_info.fetchall()), 0)

            # PRAGMA perigoso de escrita é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("PRAGMA writable_schema = ON")

            # INSERT é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("INSERT INTO pessoa (id, nome) VALUES (999999, 'Hacker')")

            # UPDATE é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("UPDATE pessoa SET nome = 'Hacker' WHERE id = 1")

            # DELETE é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("DELETE FROM pessoa WHERE id = 1")

            # DROP VIEW é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("DROP VIEW vfact_extensao_acao_resolved")

            # ATTACH é bloqueado pelo authorizer
            with self.assertRaises(sqlite3.DatabaseError):
                conn._conn.execute("ATTACH DATABASE '/tmp/injetado.db' AS injetado")
        finally:
            conn.close()

    def test_custom_like_em_query_sqlite(self):
        conn = connect_dados(path=DADOS_DB_PATH)
        try:
            # Busca textual insensível a acento e maiúsculas/minúsculas:
            # "analise" sem acento deve casar com "Análise"
            cur1 = conn.execute(
                "SELECT COUNT(*) FROM vfact_producao_cientifica_resolved WHERE titulo_producao LIKE '%analise%'"
            )
            total_sem_acento = cur1.fetchone()[0]

            cur2 = conn.execute(
                "SELECT COUNT(*) FROM vfact_producao_cientifica_resolved WHERE titulo_producao LIKE '%Análise%'"
            )
            total_com_acento = cur2.fetchone()[0]

            self.assertGreater(total_sem_acento, 0)
            self.assertEqual(total_sem_acento, total_com_acento)

            # Busca por "serra" minúsculo casando com "Serra"
            cur3 = conn.execute(
                "SELECT COUNT(*) FROM vfact_extensao_acao_resolved WHERE campus LIKE '%serra%'"
            )
            total_serra = cur3.fetchone()[0]
            self.assertGreater(total_serra, 0)
        finally:
            conn.close()

    def test_transpile_sqlglot_ilike_para_sqlite(self):
        conn = connect_dados(path=DADOS_DB_PATH)
        try:
            # Query com ILIKE deve ser convertida para SQLite nativo e rodar com sucesso
            cur = conn.execute(
                "SELECT tipo_acao, COUNT(*) FROM vfact_extensao_acao_resolved WHERE campus ILIKE '%Serra%' GROUP BY tipo_acao"
            )
            rows = cur.fetchall()
            self.assertGreater(len(rows), 0)
        finally:
            conn.close()

    def test_read_policy_bloqueia_tabelas_internas_e_colunas_sensiveis(self):
        policy = ReadPolicy(
            exposed_views=frozenset({"vfact_extensao_acao_resolved"}),
            sensitive_columns=frozenset({("vfact_extensao_acao_resolved", "coordenador_cpf")}),
        )
        conn = connect_dados(policy=policy, path=DADOS_DB_PATH)
        try:
            # Acesso a view exposta é permitido
            cur = conn.execute("SELECT id_acao, campus FROM vfact_extensao_acao_resolved LIMIT 5")
            rows = cur.fetchall()
            self.assertEqual(len(rows), 5)

            # SELECT * é bloqueado
            with self.assertRaises(PermissionError):
                conn.execute("SELECT * FROM vfact_extensao_acao_resolved")

            # Coluna sensível explicitada é bloqueada
            with self.assertRaises(PermissionError):
                conn.execute("SELECT coordenador_cpf FROM vfact_extensao_acao_resolved")

            # Tabela base interna 3FN não exposta é bloqueada pelo ReadPolicy
            with self.assertRaises(PermissionError):
                conn.execute("SELECT id, nome FROM pessoa")
        finally:
            conn.close()

    def test_todas_as_8_views_dinamicas_operam_com_sucesso(self):
        views_obrigatorias = [
            "vfact_extensao_acao_resolved",
            "vfact_extensao_participacao_resolved",
            "vfact_extensao_equipe_execucao_resolved",
            "vfact_projeto_pesquisa_resolved",
            "vfact_orientacao_bolsa_resolved",
            "vfact_grupo_pesquisa_membro_resolved",
        ]
        views_lattes = [
            "vfact_producao_cientifica_resolved",
            "vfact_pesquisador_curriculo_resolved",
        ]
        conn = connect_dados(path=DADOS_DB_PATH)
        try:
            tem_lattes = conn._conn.execute(
                "SELECT COUNT(*) FROM pessoa_lattes WHERE NULLIF(TRIM(id_lattes), '') IS NOT NULL"
            ).fetchone()[0] > 0
            for v in views_obrigatorias + views_lattes:
                cur_schema = conn.execute(f"SELECT * FROM {v} LIMIT 0")
                self.assertGreater(len(cur_schema.description or ()), 0, f"View {v} sem colunas!")
                cur = conn.execute(f"SELECT COUNT(*) AS total FROM {v}")
                row = cur.fetchone()
                self.assertIsNotNone(row)
                if v in views_obrigatorias or tem_lattes:
                    self.assertGreater(row[0], 0, f"View {v} está vazia!")
                else:
                    self.assertGreaterEqual(row[0], 0)
        finally:
            conn.close()

    def test_campos_novos_v2_fatos(self):
        conn = connect_dados(path=DADOS_DB_PATH)
        try:
            tem_lattes = conn._conn.execute(
                "SELECT COUNT(*) FROM pessoa_lattes WHERE NULLIF(TRIM(id_lattes), '') IS NOT NULL"
            ).fetchone()[0] > 0

            # 1. Producao cientifica: id_pessoa_autor, flag_obra_unica, flag_software_sem_patente, instituicao_vinculo
            cur = conn.execute(
                "SELECT id_pessoa_autor, flag_obra_unica, flag_software_sem_patente, instituicao_vinculo "
                "FROM vfact_producao_cientifica_resolved LIMIT 1"
            )
            col_names = [d[0] for d in (cur.description or ())]
            for col in ("id_pessoa_autor", "flag_obra_unica", "flag_software_sem_patente", "instituicao_vinculo"):
                self.assertIn(col, col_names)
            row = cur.fetchone()
            if tem_lattes:
                self.assertIsNotNone(row)

            # 2. Orientacao bolsa: id_projeto, id_plano_trabalho, id_pessoa_orientador, id_pessoa_orientado, metricas efetivas
            cur = conn.execute(
                "SELECT id_projeto, id_plano_trabalho, id_pessoa_orientador, id_pessoa_orientado, "
                "duracao_meses_efetiva, investimento_total_estimado, investimento_previsto_original, "
                "titulacao_orientador, flag_cancelado, flag_relatorio_enviado "
                "FROM vfact_orientacao_bolsa_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            for col in (
                "id_projeto", "id_plano_trabalho", "id_pessoa_orientador", "id_pessoa_orientado",
                "duracao_meses_efetiva", "investimento_total_estimado", "investimento_previsto_original",
                "titulacao_orientador", "flag_cancelado", "flag_relatorio_enviado",
            ):
                self.assertIn(col, row.keys())

            # 3. Extensao acao: id_acao_pai, titulo_acao_pai, id_pessoa_coordenador, qtd_atividades_vinculadas, qtd_equipe_execucao, flag_relatorio_aprovado
            cur = conn.execute(
                "SELECT id_acao_pai, titulo_acao_pai, id_pessoa_coordenador, "
                "qtd_atividades_vinculadas, qtd_equipe_execucao, flag_relatorio_aprovado "
                "FROM vfact_extensao_acao_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            for col in (
                "id_acao_pai", "titulo_acao_pai", "id_pessoa_coordenador",
                "qtd_atividades_vinculadas", "qtd_equipe_execucao", "flag_relatorio_aprovado",
            ):
                self.assertIn(col, row.keys())

            # 4. Extensao participacao: id_pessoa_participante, natureza, flag_certificado, flag_aprovado
            cur = conn.execute(
                "SELECT id_pessoa_participante, natureza, flag_certificado, flag_aprovado "
                "FROM vfact_extensao_participacao_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            for col in ("id_pessoa_participante", "natureza", "flag_certificado", "flag_aprovado"):
                self.assertIn(col, row.keys())

            # 5. Projeto pesquisa: id_pessoa_coordenador, grupos_pesquisa, grupos_externos, equipes (flag_sigilo zerada para compatibilidade v0.2.0)
            cur = conn.execute(
                "SELECT duracao_meses_prevista, flag_projeto_completo, id_pessoa_coordenador, "
                "parceiros_demandantes, grupos_pesquisa, grupos_externos, "
                "qtd_pesquisadores_equipe, qtd_estudantes_equipe "
                "FROM vfact_projeto_pesquisa_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            for col in (
                "duracao_meses_prevista", "flag_projeto_completo", "id_pessoa_coordenador",
                "parceiros_demandantes", "grupos_pesquisa", "grupos_externos",
                "qtd_pesquisadores_equipe", "qtd_estudantes_equipe",
            ):
                self.assertIn(col, row.keys())

            # 6. Grupo pesquisa membro: id_pessoa_membro, linhas_pesquisa, instituicoes_parceiras, data_situacao, data_ultimo_envio, status_participacao, flag_ativo
            cur = conn.execute(
                "SELECT id_pessoa_membro, linhas_pesquisa, instituicoes_parceiras, "
                "data_situacao, data_ultimo_envio, status_participacao, flag_ativo "
                "FROM vfact_grupo_pesquisa_membro_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            for col in (
                "id_pessoa_membro", "linhas_pesquisa", "instituicoes_parceiras",
                "data_situacao", "data_ultimo_envio", "status_participacao", "flag_ativo",
            ):
                self.assertIn(col, row.keys())

            # 7. Views equipe de execucao (17 cols) e curriculo de pesquisador (15 cols) — EPIC-21/22
            cur = conn.execute(
                "SELECT id_membro_equipe, id_acao, titulo_acao, id_atividade, nome_atividade, "
                "tipo_atividade, tipo_acao, natureza, campus, grande_area, id_pessoa_membro, nome_membro, "
                "vinculo, papel_membro, data_inicio, data_fim, ano_inicio "
                "FROM vfact_extensao_equipe_execucao_resolved LIMIT 1"
            )
            row = cur.fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(len(row.keys()), 17)

            cur = conn.execute(
                "SELECT id_pessoa_pesquisador, nome_pesquisador, id_lattes, campus, "
                "instituicao_vinculo, titulacao, flag_bolsista_produtividade, categoria_bolsa_produtividade, "
                "bolsa_produtividade, data_atualizacao_cv, grandes_areas, areas_atuacao, linhas_pesquisa, "
                "idiomas, formacoes_academicas "
                "FROM vfact_pesquisador_curriculo_resolved LIMIT 1"
            )
            curriculo_cols = [d[0] for d in (cur.description or ())]
            self.assertEqual(len(curriculo_cols), 15)
            row = cur.fetchone()
            if tem_lattes:
                self.assertIsNotNone(row)

            # 7b. US-BI-01: rotulo limpo 'Sem Agência Financiadora' e categoria DT/PQ
            rotulo_antigo = conn.execute(
                "SELECT COUNT(*) FROM vfact_orientacao_bolsa_resolved "
                "WHERE agencia_financiadora = 'Recurso Institucional Ifes'"
            ).fetchone()[0]
            self.assertEqual(rotulo_antigo, 0)
            sem_fin = conn.execute(
                "SELECT COUNT(*) FROM vfact_orientacao_bolsa_resolved "
                "WHERE agencia_financiadora = 'Sem Agência Financiadora'"
            ).fetchone()[0]
            self.assertGreater(sem_fin, 0)
            if tem_lattes:
                dt_count = conn.execute(
                    "SELECT COUNT(*) FROM vfact_pesquisador_curriculo_resolved "
                    "WHERE categoria_bolsa_produtividade = 'DT'"
                ).fetchone()[0]
                self.assertEqual(dt_count, 4)

            # 8. Consistencia campus/instituicao_vinculo e formacoes limpas (Issue #139)
            for view_lattes in ("vfact_producao_cientifica_resolved", "vfact_pesquisador_curriculo_resolved"):
                ifes_externo = conn.execute(
                    f"SELECT COUNT(*) FROM {view_lattes} "
                    "WHERE campus = 'Externo / Não Vinculado' "
                    "AND (LOWER(instituicao_vinculo) LIKE '%instituto federal%esp%rito santo%' "
                    "     OR LOWER(instituicao_vinculo) LIKE '%instituto federal%do es%')"
                ).fetchone()[0]
                self.assertEqual(ifes_externo, 0, f"{view_lattes}: Ifes raiz classificado como Externo")

                campus_sem_ifes = conn.execute(
                    f"SELECT COUNT(*) FROM {view_lattes} "
                    "WHERE campus = 'Serra' "
                    "AND instituicao_vinculo <> 'Instituto Federal do Espírito Santo'"
                ).fetchone()[0]
                self.assertEqual(
                    campus_sem_ifes, 0, f"{view_lattes}: campus Serra deve subir para instituicao_vinculo Ifes"
                )

            ruido_carga = conn.execute(
                "SELECT COUNT(*) FROM vfact_pesquisador_curriculo_resolved "
                "WHERE LOWER(formacoes_academicas) LIKE '%(carga hor%'"
            ).fetchone()[0]
            self.assertEqual(ruido_carga, 0)

            # 9. Colunas redundantes removidas nao devem existir nas 8 views
            removidas = {
                "vfact_extensao_acao_resolved": ("relatorio_aprovado", "qtd_acoes", "area_conhecimento"),
                "vfact_extensao_participacao_resolved": ("certificado_emitido", "qtd_participacoes"),
                "vfact_extensao_equipe_execucao_resolved": ("area_conhecimento", "flag_coordenador", "duracao_dias"),
                "vfact_projeto_pesquisa_resolved": ("sigilo", "qtd_projetos", "id_grupo_pesquisa"),
                "vfact_orientacao_bolsa_resolved": ("cancelado", "relatorio_enviado", "qtd_orientacoes"),
                "vfact_producao_cientifica_resolved": ("qtd_autorias", "id_pessoa_lattes"),
                "vfact_pesquisador_curriculo_resolved": (
                    "texto_resumo", "url_lattes", "nome_citacoes", "ano_atualizacao_cv",
                    "instituicoes_atuacao_atual", "subareas_atuacao", "qtd_premios_titulos",
                ),
                "vfact_grupo_pesquisa_membro_resolved": ("qtd_membros",),
            }
            for view, cols in removidas.items():
                presentes = {r["name"] for r in conn.execute(f'PRAGMA table_info("{view}")').fetchall()}
                for col in cols:
                    self.assertNotIn(col, presentes, f"{view}.{col} deveria ter sido removida")

            # 10. Coerencia de cancelamento: flag_cancelado = 0 deve zerar nome_cancelador e data_cancelado
            incoerentes = conn.execute(
                "SELECT COUNT(*) FROM vfact_orientacao_bolsa_resolved "
                "WHERE flag_cancelado = 0 AND (nome_cancelador IS NOT NULL OR data_cancelado IS NOT NULL)"
            ).fetchone()[0]
            self.assertEqual(incoerentes, 0)

            # 11. Sigilo protegido na view: nenhum projeto sigiloso (sigilo = 1) nem orientacao vinculada aparece nas views
            vazamento_proj = conn.execute(
                "SELECT COUNT(*) FROM vfact_projeto_pesquisa_resolved v "
                "INNER JOIN projeto_pesquisa pp ON v.id_projeto = pp.id WHERE COALESCE(pp.sigilo, 0) = 1"
            ).fetchone()[0]
            self.assertEqual(vazamento_proj, 0)
            vazamento_orient = conn.execute(
                "SELECT COUNT(*) FROM vfact_orientacao_bolsa_resolved v "
                "INNER JOIN projeto_pesquisa pp ON v.id_projeto = pp.id WHERE COALESCE(pp.sigilo, 0) = 1"
            ).fetchone()[0]
            self.assertEqual(vazamento_orient, 0)

            # Compatibilidade v0.2.0: flag_sigilo mantida sempre zerada sem vazar sigilosos
            cols_proj = {r["name"] for r in conn.execute('PRAGMA table_info("vfact_projeto_pesquisa_resolved")').fetchall()}
            self.assertIn("flag_sigilo", cols_proj)
            max_flag_sigilo = conn.execute(
                "SELECT COALESCE(MAX(flag_sigilo), 0) FROM vfact_projeto_pesquisa_resolved"
            ).fetchone()[0]
            self.assertEqual(max_flag_sigilo, 0)
            compat_v020 = conn.execute(
                "SELECT COUNT(*) FROM vfact_projeto_pesquisa_resolved WHERE flag_sigilo = 1"
            ).fetchone()[0]
            self.assertEqual(compat_v020, 0)
        finally:
            conn.close()


class DashboardRpcSQLiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DADOS_DB_PATH.exists():
            raise unittest.SkipTest(f"dados.db não encontrado em {DADOS_DB_PATH}")

    def setUp(self):
        close_dados()

    def tearDown(self):
        close_dados()

    def test_dashboard_kpis(self):
        from rpc.dashboard import kpis
        res = kpis({})
        self.assertIn("total_investido", res)
        self.assertIn("projetos_ativos", res)
        self.assertIn("equipe_alocada", res)
        self.assertGreater(res["total_investido"], 0)
        self.assertGreater(res["projetos_ativos"], 0)
        self.assertGreater(res["equipe_alocada"], 0)

    def test_dashboard_top_projects(self):
        from rpc.dashboard import top_projects
        rows = top_projects({})
        self.assertIsInstance(rows, list)
        self.assertGreater(len(rows), 0)
        self.assertIn("nome", rows[0])
        self.assertIn("valor", rows[0])
        self.assertIn("valor_formatado", rows[0])

    def test_dashboard_charts(self):
        from rpc.dashboard import charts
        res = charts({})
        self.assertIn("por_ano", res)
        self.assertIn("mensal", res)
        self.assertIn("anos_disponiveis", res)
        self.assertIn("areas_disponiveis", res)
        self.assertIn("modalidades_disponiveis", res)
        self.assertIn("statuses_disponiveis", res)
        self.assertIn("ano_vigente", res)
        self.assertGreater(len(res["por_ano"]), 0)
        self.assertGreater(len(res["areas_disponiveis"]), 0)
        for campo in ("areas_disponiveis", "modalidades_disponiveis", "statuses_disponiveis"):
            self.assertNotIn("Não Informado", res[campo])


if __name__ == "__main__":
    unittest.main()
