import pytest

from adito_etl.comum import gravar_json
from adito_etl.cruzamento.leitores import ler_cnpq
from adito_etl.fontes.cnpq.grupos import (
    SemBrutoSigPesq, extrair_cnpq, filtrar_grupo, grupos_do_sigpesq, id_do_espelho)

ID = "1234123412341234"


@pytest.mark.parametrize("url, esperado", [
    (f"http://dgp.cnpq.br/dgp/espelhogrupo/{ID}", ID),
    (f"http://dgp.cnpq.br//dgp/espelhogrupo/{ID}", ID),          # barra dupla
    (f"https://dgp.cnpq.br/dgp/espelhogrupo/{ID} ", ID),
    ("http://dgp.cnpq.br/dgp/espelhogrupo/", None),               # sem id
    ("http://dgp.cnpq.br/dgp/espelhogrupo/123", None),
    (None, None), ("", None),
])
def test_id_do_espelho(url, esperado):
    assert id_do_espelho(url) == esperado


def test_grupos_do_sigpesq(base):
    gravar_json(base / "brutos" / "sigpesq" / "grupos" / "relatorio.json", {"linhas": [
        {"Nome": "LEDS", "Unidade": "Serra", "Column1": f"http://dgp.cnpq.br/dgp/espelhogrupo/{ID}"},
        {"Nome": "Campus Prefixo", "Unidade": "Campus Serra", "Column1": "http://dgp.cnpq.br/dgp/espelhogrupo/2222222222222222"},
        {"Nome": "Agrária CS", "Unidade": "Centro-Serrano", "Column1": "http://dgp.cnpq.br/dgp/espelhogrupo/8888888888888888"},
        {"Nome": "Outro", "Unidade": "Vitória", "Column1": "http://dgp.cnpq.br/dgp/espelhogrupo/9999999999999999"},
        {"Nome": "Sem URL", "Unidade": "Serra", "Column1": None},
    ]})
    validos, invalidos = grupos_do_sigpesq("serra")
    assert [g["id"] for g in validos] == [ID, "2222222222222222"]
    assert [g["nome"] for g in invalidos] == ["Sem URL"]
    # Garante que 'Serra' não captura 'Centro-Serrano' e aceita acento normalizado
    assert [g["id"] for g in grupos_do_sigpesq("Centro-Serrano")[0]] == ["8888888888888888"]
    assert [g["id"] for g in grupos_do_sigpesq("Vitoria")[0]] == ["9999999999999999"]
    # Prefixo isolado sem nome de campus não desliga o filtro
    assert grupos_do_sigpesq("Campus")[0] == []
    assert grupos_do_sigpesq("Ifes - Campus")[0] == []
    assert len(grupos_do_sigpesq()[0]) == 4


def test_extrair_cnpq_remove_cache_antigo_de_outra_unidade(base):
    gravar_json(base / "brutos" / "sigpesq" / "grupos" / "relatorio.json", {"linhas": [
        {"Nome": "LEDS", "Unidade": "Serra", "Column1": f"http://dgp.cnpq.br/dgp/espelhogrupo/{ID}"},
        {"Nome": "Agrária CS", "Unidade": "Centro-Serrano", "Column1": "http://dgp.cnpq.br/dgp/espelhogrupo/8888888888888888"},
    ]})
    arq_serra = base / "brutos" / "cnpq" / f"grupo_{ID}.json"
    arq_cs = base / "brutos" / "cnpq" / "grupo_8888888888888888.json"
    gravar_json(arq_serra, {"id_espelho": ID, "nome_grupo": "LEDS"})
    gravar_json(arq_cs, {"id_espelho": "8888888888888888", "nome_grupo": "Agrária CS"})

    exe = extrair_cnpq(unidade="Serra", pausa_s=0, log=lambda _: None)

    assert arq_serra.exists()
    assert not arq_cs.exists()
    assert exe.contagens["grupos_ja_gravados"] == 1
    assert exe.contagens["grupos_removidos_fora_unidade"] == 1


def test_extrair_cnpq_preserva_cache_quando_unidade_nao_casa_nenhum_grupo(base):
    gravar_json(base / "brutos" / "sigpesq" / "grupos" / "relatorio.json", {"linhas": [
        {"Nome": "LEDS", "Unidade": "Serra", "Column1": f"http://dgp.cnpq.br/dgp/espelhogrupo/{ID}"},
    ]})
    arq_serra = base / "brutos" / "cnpq" / f"grupo_{ID}.json"
    gravar_json(arq_serra, {"id_espelho": ID, "nome_grupo": "LEDS"})

    exe = extrair_cnpq(unidade="Serro", pausa_s=0, log=lambda _: None)

    assert arq_serra.exists()
    assert exe.contagens["grupos_listados"] == 0
    assert "grupos_removidos_fora_unidade" not in exe.contagens
    assert any("cache preservado" in a for a in exe.avisos)


def test_sem_bruto_do_sigpesq_explica(base):
    with pytest.raises(SemBrutoSigPesq, match="sigpesq"):
        grupos_do_sigpesq()


def test_filtro_tira_endereco_e_chave_pessoal():
    filtrado, descartadas = filtrar_grupo({
        "nome_grupo": "LEDS",
        "identificacao": {"lideres_do_grupo": ["Ana Souza"], "email": "x@y.com"},
        "endereco_contato": {"telefone": "2733489200", "fax": "()", "contato_do_grupo": "a@b.com",
                             "logradouro": "Rodovia ES-010", "cep": "29173087", "website": "http://x",
                             "latitude": "-20.1976045299999"},
        "secao_nova": {},
    })
    assert set(filtrado) == {"nome_grupo", "identificacao", "endereco_contato"}
    assert filtrado["endereco_contato"] == {"logradouro": "Rodovia ES-010", "cep": "29173087",
                                           "website": "http://x", "latitude": "-20.197605"}
    assert "email" not in filtrado["identificacao"]
    assert descartadas == {"secao_nova"}


def test_leitor_cnpq(base):
    gravar_json(base / "brutos" / "cnpq" / f"grupo_{ID}.json", {
        "id_espelho": ID,
        "identificacao": {"lideres_do_grupo": ["Ana Souza", "ui-button"]},
        "recursos_humanos": {
            "pesquisadores": [{"pesquisadores": "Bruno Lima", "titulacao_maxima": "Doutorado"}],
            "estudantes": [{"estudantes": "Carla Dias", "nivel_de_treinamento": "Graduação"}],
            "egressos_pesquisadores": [{"nome": "Davi Reis", "data_fim": "2020"}],
            "egressos_colaboradores_estrangeiros": [{"colaboradores_estrangeiros": "Eva Cunha", "pais": "PT"}],
        },
    })
    ocs = {(o.nome, o.papel, o.ref) for o in ler_cnpq(base / "brutos" / "cnpq")}
    ref = f"grupo_cnpq:{ID}"
    assert ocs == {("Ana Souza", "lider_grupo", ref), ("Bruno Lima", "pesquisador_grupo", ref),
                   ("Carla Dias", "estudante_grupo", ref), ("Davi Reis", "egresso_grupo", ref),
                   ("Eva Cunha", "egresso_grupo", ref)}
