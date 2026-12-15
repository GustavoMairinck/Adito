import sqlite3
import subprocess
import sys
from pathlib import Path
import pytest


def test_popular_banco_sqlite_execution(tmp_path):
    """Valida execução autocontida do popular_banco.py gerando e validando dados.db temporário."""
    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    etl_dir = repo_root / "etl"
    temp_db = tmp_path / "teste_dados.db"

    if not (etl_dir / "brutos").exists() or not (etl_dir / "trabalho" / "pessoas.json").exists():
        pytest.skip("ainda não há brutos/pessoas.json nesta máquina")

    cmd = [
        sys.executable,
        str(script_path),
        "--etl", str(etl_dir),
        "--banco", str(temp_db)
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Falha ao executar popular_banco.py:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"

    assert temp_db.exists(), "Arquivo dados.db temporário não foi gerado!"
    assert temp_db.stat().st_size > 1024 * 1024, "Banco dados.db gerado está com tamanho inesperadamente reduzido (< 1 MB)!"

    # Inspeciona banco gerado via sqlite3 read-only
    conn = sqlite3.connect(f"file:{temp_db}?mode=ro", uri=True)

    # 1. Integridade de chaves estrangeiras
    fk_errors = list(conn.execute("PRAGMA foreign_key_check;"))
    assert len(fk_errors) == 0, f"Erros de Foreign Key: {fk_errors}"

    # 1b. Contrato de tabelas da ADR-0003 revisada: 82 tabelas 3FN, sem tabelas PII vazias
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        )
    ]
    assert len(tables) == 82, f"Esperadas 82 tabelas 3FN (ADR-0003), encontradas {len(tables)}"
    for pii_table in ("email", "fax", "telefone"):
        assert pii_table not in tables, f"Tabela PII '{pii_table}' não deve existir em dados.db"

    # 2. As 8 views analíticas dinâmicas (tolerando 0 linhas nas 2 views Lattes se a carga não tiver Lattes)
    views_obrigatorias = [
        "vfact_extensao_acao_resolved",
        "vfact_extensao_participacao_resolved",
        "vfact_extensao_equipe_execucao_resolved",
        "vfact_grupo_pesquisa_membro_resolved",
        "vfact_orientacao_bolsa_resolved",
        "vfact_projeto_pesquisa_resolved",
    ]
    views_lattes = [
        "vfact_producao_cientifica_resolved",
        "vfact_pesquisador_curriculo_resolved",
    ]
    tem_lattes = conn.execute(
        "SELECT COUNT(*) FROM pessoa_lattes WHERE NULLIF(TRIM(id_lattes), '') IS NOT NULL;"
    ).fetchone()[0] > 0
    for v in views_obrigatorias:
        qtd = conn.execute(f"SELECT COUNT(*) FROM {v};").fetchone()[0]
        assert qtd > 0, f"View {v} está vazia!"
    for v in views_lattes:
        qtd = conn.execute(f"SELECT COUNT(*) FROM {v};").fetchone()[0]
        if tem_lattes:
            assert qtd > 0, f"View {v} está vazia apesar de haver dados Lattes!"
        else:
            assert qtd >= 0

    # 3. Validações de sanidade de regras P1 a P12
    # P1: Nenhuma ocorrência de FAPES ou UFES na coluna campus de produção científica
    fapes_ufes = conn.execute(
        "SELECT COUNT(*) FROM vfact_producao_cientifica_resolved WHERE campus IN ('FAPES', 'UFES');"
    ).fetchone()[0]
    assert fapes_ufes == 0, f"P1 violado: {fapes_ufes} registros com campus FAPES/UFES"

    # Flag líder > 0
    lideres = conn.execute("SELECT SUM(flag_lider) FROM vfact_grupo_pesquisa_membro_resolved;").fetchone()[0]
    assert lideres > 0, "Nenhum líder identificado nas lideranças de grupo CNPq"

    # Tempo de participação dias >= 0 ou nulo
    neg_dias = conn.execute(
        "SELECT COUNT(*) FROM vfact_grupo_pesquisa_membro_resolved WHERE tempo_participacao_dias < 0;"
    ).fetchone()[0]
    assert neg_dias == 0, f"P3 violado: {neg_dias} registros com dias negativos"

    # Obra única (tolera 0 linhas quando carga local não possui Lattes)
    row_prod = conn.execute(
        "SELECT SUM(flag_obra_unica), COUNT(DISTINCT id_producao) FROM vfact_producao_cientifica_resolved;"
    ).fetchone()
    assert (row_prod[0] or 0) == (row_prod[1] or 0), f"P4 violado: flag_obra_unica ({row_prod[0]}) != distinct id_producao ({row_prod[1]})"

    # Unicidade de orientacao por id_origem
    dup_orient = conn.execute(
        "SELECT COUNT(*) FROM (SELECT id_origem FROM orientacao WHERE id_origem IS NOT NULL GROUP BY id_origem HAVING COUNT(*) > 1);"
    ).fetchone()[0]
    assert dup_orient == 0, f"orientacao possui {dup_orient} id_origem duplicado(s)"

    conn.close()


def test_deduplicacao_orientacao_por_id_origem_preserva_estado_mais_recente(tmp_path):
    """Mesma orientação em dois arquivos anuais deve virar 1 registro com o estado mais recente."""
    import importlib.util
    import json

    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    spec = importlib.util.spec_from_file_location("popular_banco_mod", script_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    etl_dir = tmp_path / "etl"
    (etl_dir / "brutos" / "sigpesq" / "orientacoes").mkdir(parents=True)
    (etl_dir / "trabalho").mkdir(parents=True)

    pessoas = [
        {
            "nome": "Orientador Exemplo Um",
            "nome_normalizado": "orientador exemplo um",
            "variantes": [],
            "fontes": {"sigpesq": [{"id_fonte": None}]},
        },
        {
            "nome": "Estudante Exemplo Um",
            "nome_normalizado": "estudante exemplo um",
            "variantes": [],
            "fontes": {"sigpesq": [{"id_fonte": None}]},
        },
        {
            "nome": "Estudante Exemplo Dois",
            "nome_normalizado": "estudante exemplo dois",
            "variantes": [],
            "fontes": {"sigpesq": [{"id_fonte": None}]},
        },
    ]
    (etl_dir / "trabalho" / "pessoas.json").write_text(json.dumps(pessoas, ensure_ascii=False), encoding="utf-8")

    linha_base = {
        "Id": 9636,
        "Ano": 2025,
        "Gerenciamento": "Reitoria",
        "Modalidade": "Bolsista",
        "Programa": "Pibic",
        "Valor": "900,00",
        "Inicio": "01-09-25",
        "Fim": "31-08-26",
        "AgFinanciadora": "Fapes",
        "Cancelado": False,
        "CanceladoPor": None,
        "AvaliacaoRelatorio": "Não enviado",
        "CampusExecucao": "Serra",
        "Orientador": "Orientador Exemplo Um",
        "CampusOrientador": "Serra",
        "Orientado": "Estudante Exemplo Um",
        "Curso": "Sistemas de Informação",
        "Campus": "Serra",
        "Edital": "04/2025 - Picti",
        "CodPT": "PT 17339",
        "TituloPT": "Plano de Trabalho A",
        "CodPJ": "PJ 8302",
        "TituloPJ": "Projeto A",
        "AreaConhecimento": "Ciência da Computação",
        "GradeArea": "Ciências Exatas e da Terra",
    }
    linha_atualizada = dict(
        linha_base,
        Cancelado=True,
        CanceladoPor="Por Gestor Exemplo em 15/03/2026",
        AvaliacaoRelatorio="Enviado",
    )
    linha_distinta = dict(
        linha_base,
        Id=9637,
        Orientado="Estudante Exemplo Dois",
    )
    linha_reativada_2025 = dict(
        linha_base,
        Id=9638,
        Orientado="Estudante Exemplo Dois",
        Cancelado=True,
        CanceladoPor="Por Gestor Exemplo em 10/11/2025",
        Modalidade="Bolsista",
        AgFinanciadora="Fapes",
        Valor="900,00",
    )
    linha_reativada_2026 = dict(
        linha_reativada_2025,
        Cancelado=False,
        CanceladoPor=None,
        Modalidade="Voluntario",
        AgFinanciadora="Voluntario",
        Valor=None,
    )
    (etl_dir / "brutos" / "sigpesq" / "orientacoes" / "2025.json").write_text(
        json.dumps({"linhas": [linha_base, linha_reativada_2025]}, ensure_ascii=False), encoding="utf-8"
    )
    (etl_dir / "brutos" / "sigpesq" / "orientacoes" / "2026.json").write_text(
        json.dumps({"linhas": [linha_atualizada, linha_distinta, linha_reativada_2026]}, ensure_ascii=False),
        encoding="utf-8",
    )

    carga = mod.Carga(etl_dir)
    carga.carregar_pessoas()
    carga.sigpesq()
    carga.completar_areas()

    db_path = tmp_path / "orient_dedup.db"
    conn = mod.inicializar_banco_sqlite(db_path)
    try:
        conn.executescript(carga.sql())
        rows = conn.execute(
            "SELECT id_origem, cancelado, relatorio_enviado, nome_cancelador, data_cancelado, "
            "modalidade, id_financiador, valor_bolsa "
            "FROM orientacao ORDER BY id_origem"
        ).fetchall()
        assert len(rows) == 3
        assert rows[0][:5] == (9636, 1, 1, "Gestor Exemplo", "2026-03-15")
        assert rows[1][0] == 9637
        assert rows[1][1] == 0
        # Registro 9638: descancelado e alterado de bolsista (Fapes) para voluntário no arquivo mais recente
        assert rows[2] == (9638, 0, 0, None, None, "VOLUNTARIO", None, None)

        # Valida também guarda na view: data_cancelado e nome_cancelador ficam NULL quando flag_cancelado = 0
        conn.execute("UPDATE orientacao SET data_cancelado = '2025-12-01', nome_cancelador = 'Residuo' WHERE id_origem = 9637")
        vrow = conn.execute(
            "SELECT flag_cancelado, nome_cancelador, data_cancelado "
            "FROM vfact_orientacao_bolsa_resolved WHERE id_origem_sigpesq = 9637"
        ).fetchone()
        assert vrow == (0, None, None)
    finally:
        conn.close()


def test_projeto_com_multiplos_grupos_preserva_grao_e_sigla_palavra_inteira(tmp_path):
    """Projeto ligado a 2 grupos mantém 1 linha em vfact_projeto_pesquisa_resolved e formata siglas por palavra inteira."""
    import importlib.util
    import json

    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    spec = importlib.util.spec_from_file_location("popular_banco_mod_grp", script_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    etl_dir = tmp_path / "etl"
    (etl_dir / "brutos" / "sigpesq" / "grupos").mkdir(parents=True)
    (etl_dir / "brutos" / "sigpesq" / "projetos").mkdir(parents=True)
    (etl_dir / "brutos" / "sigpesq" / "orientacoes").mkdir(parents=True)
    (etl_dir / "trabalho").mkdir(parents=True)

    pessoas = [
        {
            "nome": "Coordenador Exemplo Um",
            "nome_normalizado": "coordenador exemplo um",
            "variantes": [],
            "fontes": {"sigpesq": [{"id_fonte": None}]},
        }
    ]
    (etl_dir / "trabalho" / "pessoas.json").write_text(json.dumps(pessoas, ensure_ascii=False), encoding="utf-8")

    grupos = [
        {
            "Nome": "Grupo de Estudo em Formação Colaborativa",
            "Sigla": "COLABORA",
            "AreaConhecimento": "Ciência da Computação",
            "Unidade": "Serra",
            "Lideres": "Coordenador Exemplo Um",
        },
        {
            "Nome": "Grupo de Automação Industrial - GAIn",
            "Sigla": "GAIn",
            "AreaConhecimento": "Engenharia Elétrica",
            "Unidade": "Serra",
            "Lideres": "Coordenador Exemplo Um",
        },
    ]
    projetos = [
        {
            "Id": 501,
            "Titulo": "Projeto Multigrupo Exemplo",
            "Natureza": "Pesquisa Aplicada",
            "ParecerDiretoria": "Aprovado",
            "Sigilo": False,
            "Inicio": "01-03-25",
            "Fim": "28-02-26",
            "CampusExecucao": "Serra",
            "AreaConhecimento": "Ciência da Computação",
            "Coordenador": "Coordenador Exemplo Um",
            "GrupoPesquisa": "Grupo de Estudo em Formação Colaborativa; Grupo de Automação Industrial - GAIn",
        }
    ]
    (etl_dir / "brutos" / "sigpesq" / "grupos" / "relatorio.json").write_text(
        json.dumps({"linhas": grupos}, ensure_ascii=False), encoding="utf-8"
    )
    (etl_dir / "brutos" / "sigpesq" / "projetos" / "relatorio.json").write_text(
        json.dumps({"linhas": projetos}, ensure_ascii=False), encoding="utf-8"
    )

    carga = mod.Carga(etl_dir)
    carga.carregar_pessoas()
    carga.sigpesq()
    carga.completar_areas()

    db_path = tmp_path / "proj_multigrupo.db"
    conn = mod.inicializar_banco_sqlite(db_path)
    try:
        conn.executescript(carga.sql())
        cols = {r[1] for r in conn.execute("PRAGMA table_info(vfact_projeto_pesquisa_resolved)").fetchall()}
        assert "id_grupo_pesquisa" not in cols
        rows = conn.execute(
            "SELECT id_origem_sigpesq, grupos_pesquisa FROM vfact_projeto_pesquisa_resolved"
        ).fetchall()
        assert len(rows) == 1
        rotulos = {p.strip() for p in rows[0][1].split(";")}
        assert rotulos == {
            "Grupo de Estudo em Formação Colaborativa (COLABORA)",
            "Grupo de Automação Industrial - GAIn",
        }
    finally:
        conn.close()


def test_makefile_db_dispara_cruzar_quando_brutos_mais_novo():
    """Garante que o alvo `db` do Makefile checa arquivos em brutos/ mais novos que pessoas.json."""
    makefile_path = Path(__file__).resolve().parents[3] / "Makefile"
    text = makefile_path.read_text(encoding="utf-8")
    assert '-newer "$(ETL_DIR)/trabalho/pessoas.json"' in text


def test_curriculo_preserva_pos_doutorado_e_separa_outros_ifs_do_ifes(tmp_path):
    """Valida POS_DOUTORADO sem curso, filtro por id_lattes (sem url_lattes) e outros IFs como externos."""
    import importlib.util

    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    spec = importlib.util.spec_from_file_location("popular_banco_mod_cv", script_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    db_path = tmp_path / "curriculo_edge.db"
    conn = mod.inicializar_banco_sqlite(db_path)
    try:
        conn.executescript(
            """
            INSERT INTO organizacao (id, nome, id_organizacao_pai) VALUES
                (1, 'Instituto Federal do Espírito Santo', NULL),
                (2, 'Serra', 1),
                (3, 'Instituto Federal Fluminense', NULL),
                (4, 'Campus Campos Centro', 3),
                (5, 'Universidade Federal do Espírito Santo', NULL),
                (6, '(Carga Horária: 360h)', NULL),
                (7, 'D', NULL);
            INSERT INTO instituicao_lattes (id) VALUES (5), (6), (7);
            INSERT INTO titulacao (id, nome) VALUES (1, 'Pós-Doutorado'), (2, 'Doutorado');
            INSERT INTO curso (id, nome) VALUES (1, 'Engenharia Elétrica'), (2, 'Redes de Computadores');
            INSERT INTO pessoa (id, nome) VALUES
                (10, 'Pesquisador Campus Serra'),
                (11, 'Pesquisador Ifes Raiz'),
                (12, 'Pesquisador Outro IF Raiz'),
                (13, 'Pesquisador Outro IF Campus'),
                (14, 'Coautor Sem Lattes');
            INSERT INTO pesquisador (id, id_titulacao, id_organizacao) VALUES
                (10, 1, 2),
                (11, 2, 1),
                (12, 2, 3),
                (13, 2, 4);
            -- url_lattes propositalmente NULL no id=10 para garantir que o filtro depende de id_lattes
            INSERT INTO pessoa_lattes (id, id_lattes, url_lattes, data_atualizacao_cv) VALUES
                (10, '1111111111111111', NULL, '2026-10-01'),
                (11, '2222222222222222', 'http://lattes.cnpq.br/2222222222222222', '2026-10-02'),
                (12, '3333333333333333', 'http://lattes.cnpq.br/3333333333333333', '2026-10-03'),
                (13, '4444444444444444', 'http://lattes.cnpq.br/4444444444444444', '2026-10-04'),
                (14, NULL, NULL, NULL);
            INSERT INTO formacao_academica (id_tipo_formacao, id_pessoa_lattes, id_instituicao, id_curso) VALUES
                ((SELECT id FROM tipo_formacao WHERE nome = 'POS_DOUTORADO'), 10, 5, NULL),
                ((SELECT id FROM tipo_formacao WHERE nome = 'DOUTORADO'), 10, 5, 1),
                ((SELECT id FROM tipo_formacao WHERE nome = 'ESPECIALIZACAO'), 10, 6, 2),
                ((SELECT id FROM tipo_formacao WHERE nome = 'ENSINO_MEDIO'), 10, 5, NULL),
                ((SELECT id FROM tipo_formacao WHERE nome = 'GRADUACAO_INTERROMPIDA'), 10, 7, 1);
            """
        )
        rows = {
            r[0]: r[1:]
            for r in conn.execute(
                "SELECT id_pessoa_pesquisador, campus, instituicao_vinculo, formacoes_academicas "
                "FROM vfact_pesquisador_curriculo_resolved ORDER BY id_pessoa_pesquisador"
            ).fetchall()
        }
        assert set(rows.keys()) == {10, 11, 12, 13}
        # 10: Campus Serra sobe para Ifes; POS_DOUTORADO sem curso preservado; ruido carga horaria omitido;
        # ENSINO_MEDIO e GRADUACAO_INTERROMPIDA excluidos; ordenacao deterministica
        assert rows[10][0] == "Serra"
        assert rows[10][1] == "Instituto Federal do Espírito Santo"
        assert rows[10][2] == (
            "DOUTORADO: Engenharia Elétrica (Universidade Federal do Espírito Santo); "
            "ESPECIALIZACAO: Redes de Computadores; "
            "POS_DOUTORADO (Universidade Federal do Espírito Santo)"
        )
        # 11: Ifes raiz -> campus 'Não Informado'
        assert rows[11][:2] == ("Não Informado", "Instituto Federal do Espírito Santo")
        # 12 e 13: outro IF do país (raiz e unidade filha) -> 'Externo / Não Vinculado'
        assert rows[12][:2] == ("Externo / Não Vinculado", "Instituto Federal Fluminense")
        assert rows[13][:2] == ("Externo / Não Vinculado", "Instituto Federal Fluminense")
    finally:
        conn.close()


def test_views_epic23_categoria_bolsa_natureza_e_agencia_sem_financiadora(tmp_path: Path):
    """Valida US-BI-01: categoria_bolsa_produtividade, natureza em SRC e 'Sem Agência Financiadora'."""
    import importlib.util

    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    spec = importlib.util.spec_from_file_location("popular_banco_mod_epic23", script_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    db_path = tmp_path / "epic23_views.db"
    conn = mod.inicializar_banco_sqlite(db_path)
    try:
        conn.executescript(
            """
            INSERT INTO pessoa (id, nome) VALUES
                (1, 'Bolsista PQ Curto'),
                (2, 'Bolsista DT Longo'),
                (3, 'Bolsista DT Curto'),
                (4, 'Bolsista Apoio Tecnico'),
                (5, 'Pesquisador Sem Bolsa'),
                (6, 'Aluno Voluntario');
            INSERT INTO pessoa_lattes (id, id_lattes, bolsa_produtividade) VALUES
                (1, '1000000000000001', 'PQ'),
                (2, '1000000000000002', 'Produtividade Desen. Tec. e Extensão Inovadora - Nível C'),
                (3, '1000000000000003', 'DT'),
                (4, '1000000000000004', 'Apoio Técnico em Extensão no País - Nível A'),
                (5, '1000000000000005', NULL);

            -- SRC: acao com natureza 'Ensino', atividade, participante e membro de equipe
            INSERT OR IGNORE INTO natureza (nome) VALUES ('Ensino');
            INSERT OR IGNORE INTO tipo_acao (nome) VALUES ('Projeto');
            INSERT INTO iniciativa (id, nome) VALUES (100, 'Ação de Ensino Teste');
            INSERT INTO acao (id, id_origem, id_tipo_acao, id_natureza, id_coordenador)
            VALUES (
                100,
                'SRC-100',
                (SELECT id FROM tipo_acao WHERE nome = 'Projeto'),
                (SELECT id FROM natureza WHERE nome = 'Ensino'),
                1
            );
            INSERT INTO atividade (id, id_acao, nome) VALUES (200, 100, 'Oficina Principal');
            INSERT INTO registro_participante (id, id_atividade, id_pessoa, carga_horaria)
            VALUES (300, 200, 6, 8.0);
            INSERT INTO membro_grupo (id) VALUES (400);
            INSERT INTO membro_equipe_execucao_src (id, id_atividade, id_pessoa)
            VALUES (400, 200, 1);

            -- SigPesq: orientacao voluntaria sem financiador -> 'Sem Agência Financiadora'
            INSERT INTO pesquisador (id) VALUES (1);
            INSERT INTO estudante (id) VALUES (6);
            INSERT INTO iniciativa (id, nome) VALUES (500, 'Projeto SigPesq Teste');
            INSERT INTO projeto_pesquisa (id, id_origem, id_coordenador, sigilo)
            VALUES (500, 'SIG-500', 1, 0);
            INSERT INTO plano_trabalho (id, id_projeto_pesquisa, titulo)
            VALUES (600, 500, 'Plano Voluntário');
            INSERT INTO orientacao (id, id_origem, id_plano_trabalho, id_orientador, id_orientado, modalidade, id_financiador)
            VALUES (700, 'ORI-700', 600, 1, 6, 'VOLUNTARIO', NULL);
            """
        )

        cats = dict(
            conn.execute(
                "SELECT id_pessoa_pesquisador, categoria_bolsa_produtividade "
                "FROM vfact_pesquisador_curriculo_resolved"
            ).fetchall()
        )
        assert cats == {
            1: "PQ",
            2: "DT",
            3: "DT",
            4: "Apoio Técnico",
            5: "Sem Bolsa",
        }

        nat_part = conn.execute(
            "SELECT natureza, tipo_acao FROM vfact_extensao_participacao_resolved WHERE id_participacao = 300"
        ).fetchone()
        assert nat_part == ("Ensino", "Projeto")

        nat_eq = conn.execute(
            "SELECT natureza, tipo_acao FROM vfact_extensao_equipe_execucao_resolved WHERE id_membro_equipe = 400"
        ).fetchone()
        assert nat_eq == ("Ensino", "Projeto")

        agencia = conn.execute(
            "SELECT agencia_financiadora FROM vfact_orientacao_bolsa_resolved WHERE id_orientacao = 700"
        ).fetchone()[0]
        assert agencia == "Sem Agência Financiadora"
    finally:
        conn.close()


def test_pesquisador_preserva_campus_especifico_frente_a_ifes_generico(tmp_path: Path):
    """IFES genérico vindo do Lattes não deve sobrescrever campus específico do SigPesq/Lattes."""
    import importlib.util

    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "scripts" / "popular_banco.py"
    spec = importlib.util.spec_from_file_location("popular_banco_mod_campus", script_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    import json

    etl_dir = tmp_path / "etl"
    (etl_dir / "brutos").mkdir(parents=True)
    (etl_dir / "trabalho").mkdir(parents=True)
    (etl_dir / "trabalho" / "pessoas.json").write_text(
        json.dumps(
            [
                {"nome": "Maria Silva", "nome_normalizado": "maria silva", "variantes": [], "fontes": {}},
                {"nome": "João Souza", "nome_normalizado": "joao souza", "variantes": [], "fontes": {}},
                {"nome": "Carla Mendes", "nome_normalizado": "carla mendes", "variantes": [], "fontes": {}},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    carga = mod.Carga(etl_dir)
    carga.carregar_pessoas()

    campus_vitoria = carga.campus("Vitória")
    campus_serra = carga.campus("Serra")
    ifes_raiz = carga.ifes()
    ufes = carga.instituicao_lattes("Universidade Federal do Espírito Santo, UFES, Brasil")

    # 1) SigPesq define Campus Vitória -> Lattes traz IFES genérico -> mantém Campus Vitória
    pid1 = carga.pesquisador("Maria Silva", "sigpesq", organizacao=campus_vitoria)
    carga.pesquisador("Maria Silva", "lattes", organizacao=ifes_raiz)
    assert carga.linhas["pesquisador"][pid1]["id_organizacao"] == campus_vitoria

    # 2) Instituição externa -> IFES genérico -> Campus Serra (upgrade progressivo)
    pid2 = carga.pesquisador("João Souza", "lattes", organizacao=ufes)
    assert carga.linhas["pesquisador"][pid2]["id_organizacao"] == ufes
    carga.pesquisador("João Souza", "lattes", organizacao=ifes_raiz)
    assert carga.linhas["pesquisador"][pid2]["id_organizacao"] == ifes_raiz
    carga.pesquisador("João Souza", "sigpesq", organizacao=campus_serra)
    assert carga.linhas["pesquisador"][pid2]["id_organizacao"] == campus_serra

    # 3) Dentro do mesmo currículo Lattes, atuação atual com campus específico vence IFES genérico
    carga.um_curriculo(
        {
            "informacoes_pessoais": {
                "id_lattes": "9999888877776666",
                "nome_completo": "Carla Mendes",
            },
            "atuacao_profissional": [
                {
                    "instituicao": "Instituto Federal de Educação, Ciência e Tecnologia do Espírito Santo",
                    "ano_inicio": "2018",
                    "ano_fim": "Atual",
                },
                {
                    "instituicao": "Instituto Federal do Espírito Santo - Campus Colatina",
                    "ano_inicio": "2020",
                    "ano_fim": "Atual",
                },
            ],
        },
        "9999888877776666",
    )
    pid3 = carga.pessoa("Carla Mendes", "lattes", "9999888877776666")
    assert carga.linhas["pesquisador"][pid3]["id_organizacao"] == carga.campus("Colatina")


