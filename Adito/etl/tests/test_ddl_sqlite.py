import sqlite3
from pathlib import Path
import pytest


def test_ddl_sqlite_execution_and_integrity():
    """Valida a integridade do DDL 100% SQLite e compilação das 8 Views de Fatos."""
    # Localiza o diretório de scripts SQL relativo à raiz do repositório
    root_dir = Path(__file__).resolve().parents[2]
    sql_dir = root_dir / "scripts" / "sql"
    assert sql_dir.is_dir(), f"Diretório {sql_dir} não encontrado!"

    files = [
        "00_schema.sql",
        "01_tipos_e_dominios.sql",
        "02_tabelas.sql",
        "03_relacionamentos_e_juncoes.sql",
        "04_fatos_views.sql"
    ]

    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")

    for fname in files:
        fpath = sql_dir / fname
        assert fpath.exists(), f"Arquivo SQL {fname} ausente!"
        sql_text = fpath.read_text(encoding="utf-8")
        conn.executescript(sql_text)

    # 1. Verifica integridade de chaves estrangeiras
    fk_errors = list(conn.execute("PRAGMA foreign_key_check;"))
    assert len(fk_errors) == 0, f"Erros de Foreign Key encontrados: {fk_errors}"

    # 2. Contrato de tabelas da ADR-0003 revisada: 82 tabelas 3FN, sem tabelas PII vazias
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        )
    ]
    assert len(tables) == 82, f"Esperadas 82 tabelas 3FN (ADR-0003), encontradas {len(tables)}"
    for pii_table in ("email", "fax", "telefone"):
        assert pii_table not in tables, f"Tabela de contato/PII '{pii_table}' não deve existir no schema"

    # 3. Verifica as 8 views analíticas criadas
    views = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name;")]
    expected_views = {
        "vfact_extensao_acao_resolved": 20,
        "vfact_extensao_equipe_execucao_resolved": 17,
        "vfact_extensao_participacao_resolved": 19,
        "vfact_grupo_pesquisa_membro_resolved": 24,
        "vfact_orientacao_bolsa_resolved": 34,
        "vfact_pesquisador_curriculo_resolved": 15,
        "vfact_producao_cientifica_resolved": 18,
        "vfact_projeto_pesquisa_resolved": 27,
    }
    assert set(views) == set(expected_views.keys()), f"Views esperadas {sorted(expected_views)}, encontradas {views}"
    cols_by_view = {}
    for ev, expected_cols in expected_views.items():
        # Testa compilação da query da view e contagem exata de colunas
        cursor = conn.execute(f"SELECT * FROM {ev} LIMIT 0;")
        col_names = [desc[0] for desc in cursor.description]
        assert len(col_names) == expected_cols, f"View {ev}: esperadas {expected_cols} colunas, obtidas {len(col_names)}"
        cols_by_view[ev] = set(col_names)

    assert "natureza" in cols_by_view["vfact_extensao_participacao_resolved"]
    assert "natureza" in cols_by_view["vfact_extensao_equipe_execucao_resolved"]
    assert "categoria_bolsa_produtividade" in cols_by_view["vfact_pesquisador_curriculo_resolved"]

    conn.close()
