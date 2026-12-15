import json

import httpx
import pytest

from adito_etl.comum import Execucao, ler_json
from adito_etl.cruzamento.leitores import ler_lattes
from adito_etl.fontes.lattes.api_cnpq import ClienteLattesAPI, CurriculoIndisponivel
from adito_etl.fontes.lattes.converter import converter_pasta, filtrar_curriculo, sem_contato
from adito_etl.fontes.lattes.download import extrair_lattes, ler_lista
from adito_etl.fontes.lattes.mapeador import mapear_curriculo

ID = "1234567890123456"
ID2 = "6543210987654321"


def _cv(nome="Ana Souza"):
    return {
        "informacoes_pessoais": {
            "id_lattes": ID, "nome_completo": nome, "nome_citacoes": "SOUZA, A.",
            "sexo": "Feminino", "endereco_profissional": "Rua X, Telefone: (27) 33489200",
            "texto_resumo": "Contato: ana@ifes.edu.br. Pesquisa em redes.",
            "campo_novo": "x",
        },
        "projetos_pesquisa": [{"nome": "P1", "integrantes": [
            {"nome": "Ana Souza", "papel": "Coordenador"}, {"nome": "Bruno Lima", "papel": "Integrante"}]}],
        "orientacoes": {"concluidas": {"mestrado": [{"titulo": "T", "orientando": "Carla Dias"}]},
                        "em_andamento": {}},
        "bancas": {"mestrado": [{"aluno": "Davi Reis", "titulo_trabalho": "X"}]},
        "secao_nova": {"a": 1},
    }


def _api_fixture(id_lattes: str = ID, nome: str = "Ana Souza") -> dict[str, object]:
    cvdoc = {
        "NUMERO-IDENTIFICADOR": id_lattes,
        "DATA-ATUALIZACAO": "25112026",
        "BOLSA": {"codCategoria": "2", "dscModalidade": "Produtividade em Pesquisa", "codModalidade": "PQ"},
        "DADOS-GERAIS": {
            "NOME-COMPLETO": nome,
            "NOME-EM-CITACOES-BIBLIOGRAFICAS": "SOUZA, A.; SOUZA, Ana",
            "RESUMO-CV": {
                "TEXTO-RESUMO-CV-RH": "Pesquisadora em sistemas distribuídos. Contato: ana@ifes.edu.br.",
            },
        },
    }
    has_content = {
        "presence": {
            "producoes": True,
            "orientacoes": True,
            "bancas": True,
            "eventos": True,
            "patentes": True,
            "formacao": True,
            "atuacoes": True,
            "areas-atuacao": True,
            "idiomas": True,
            "premios-titulos": True,
            "enderecos": True,
        }
    }
    producao = [
        {
            "tipoProducao": "Produção Bibliográfica",
            "subTipoproducao": "Artigos Completos publicados em periódicos",
            "producaoNomeTipo": "Completo",
            "tituloProducao": "Arquitetura Distribuída &amp;amp; Resiliente",
            "anoProducao": "2026",
            "coautores": [
                {"nomeCitacaoBibliografica": "SOUZA, A."},
                {"nomeCitacaoBibliografica": "LIMA, B."},
                {"nomeCitacaoBibliografica": "et.al"},
            ],
            "urlProducao": "10.1145/1234567",
            "tituloPeriodicoPublic": "Revista de Sistemas",
            "codIssn": "15516857",
            "numeroVolume": "12",
            "numeroFasciculo": "3",
            "numeroPaginaInicial": "10",
            "numeroPaginaFinal": "25",
            "complementos": {"homepage": "http://[doi:10.1145/1234567]", "issnIsbn": "15516857"},
        },
        {
            "tipoProducao": "Produção Bibliográfica",
            "subTipoproducao": "Trabalhos publicados em anais de congressos",
            "producaoNomeTipo": "Completo",
            "tituloProducao": "Monitoramento em Tempo Real",
            "anoProducao": "2025",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
            "nomeEvento": "SBRC 2025",
            "tituloDosAnaisOuProcedings": "Anais do SBRC 2025",
            "cidadeEditora": "Vitória",
            "complementos": {"issnIsbn": "9780000000001"},
        },
        {
            "tipoProducao": "Produção Bibliográfica",
            "subTipoproducao": "Livros e Capítulos",
            "producaoNomeTipo": "Capítulo de livro publicado",
            "tituloProducao": "Capítulo sobre Redes",
            "anoProducao": "2024",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
            "nomeEditora": "SBC",
            "numeroPaginaInicial": "1",
            "numeroPaginaFinal": "20",
            "complementos": {"issnIsbn": "9780000000002"},
        },
        {
            "tipoProducao": "Produção Técnica",
            "subTipoproducao": "Programas de Computador sem Registro",
            "producaoNomeTipo": "Programa de computador",
            "tituloProducao": "Ferramenta Aberta de Análise",
            "anoProducao": "2025",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
            "complementos": {},
        },
    ]
    orientacoes = [
        {
            "tipoOrientacao": "Concluída",
            "tipoProducao": "Dissertação de mestrado",
            "codTipoProducao": "Dissertação de mestrado",
            "tituloProducao": "Otimização de Consultas",
            "anoProducao": "2025",
            "nomeOrientado": "Carla Dias",
            "nomeInstituicaoTese": "Instituto Federal do Espírito Santo",
            "nomeInstituicaoFomentoTese": "Fundação de Amparo à Pesquisa do Espírito Santo",
            "curso": "Computação Aplicada",
        },
        {
            "tipoOrientacao": "Em andamento",
            "tipoProducao": "Iniciação Científica",
            "codTipoProducao": "INICIACAO_CIENTIFICA",
            "tituloProducao": "Painel Acadêmico",
            "anoProducao": "2026",
            "nomeOrientado": "Lucas Prado",
            "nomeInstituicaoTese": "Instituto Federal do Espírito Santo",
            "nomeInstituicaoFomentoTese": "",
            "curso": "Sistemas de Informação",
        },
    ]
    bancas = [
        {
            "tipoBanca": "Participação em bancas de trabalhos de conclusão",
            "tipoProducao": "Mestrado",
            "tituloProducao": "Avaliação de Modelos",
            "anoProducao": "2025",
            "nomeOrientado": "Davi Reis",
            "nomeInstituicaoTese": "Universidade Federal do Espírito Santo",
            "curso": "Informática",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
        }
    ]
    eventos = [
        {
            "tipoEvento": "Participação",
            "tipoProducao": "Congresso",
            "nomeEvento": "CSBC 2025",
            "tituloProducao": "Palestra de Abertura",
            "anoProducao": "2025",
        },
        {
            "tipoEvento": "Organização",
            "tipoProducao": "Simpósio",
            "nomeEvento": "",
            "tituloProducao": "Simpósio Capixaba de Dados",
            "anoProducao": "2026",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
        },
    ]
    patentes = [
        {
            "tituloProducao": "Sistema Analítico Adito",
            "tpoProducao": "Programa de computador",
            "anoProducao": "2025",
            "dataRegistro": "2025-05-10T03:00:00.000+00:00",
            "numeroRegistro": "BR512025000123-4",
            "institutoDeRegistro": "INPI",
            "pais": "Brasil",
            "coautores": [{"nomeCitacaoBibliografica": "SOUZA, A."}],
        }
    ]
    xml_formacao = """<?xml version="1.0" encoding="UTF-8"?>
<formacao>
  <FORMACAO-ACADEMICA-TITULACAO>
    <DOUTORADO ANO-DE-INICIO="2018" ANO-DE-CONCLUSAO="2022" ANO-DE-OBTENCAO-DO-TITULO="2022"
      CODIGO-INSTITUICAO="0392" NOME-INSTITUICAO="Universidade Federal do Espírito Santo"
      NOME-CURSO="Ciência da Computação" TITULO-DA-DISSERTACAO-TESE="Sistemas Resilientes"
      NOME-COMPLETO-DO-ORIENTADOR="Prof. Orientador" NOME-DO-CO-ORIENTADOR="Prof. Coorientador"
      NOME-AGENCIA="CAPES" />
  </FORMACAO-ACADEMICA-TITULACAO>
  <INFORMACOES-ADICIONAIS-INSTITUICOES>
    <INFORMACAO-ADICIONAL-INSTITUICAO CODIGO-INSTITUICAO="0392" SIGLA-INSTITUICAO="UFES" NOME-PAIS-INSTITUICAO="Brasil" />
  </INFORMACOES-ADICIONAIS-INSTITUICOES>
</formacao>"""
    xml_atuacoes = """<?xml version="1.0" encoding="UTF-8"?>
<ATUACOES-PROFISSIONAIS>
  <ATUACAO-PROFISSIONAL NOME-INSTITUICAO="Instituto Federal do Espírito Santo">
    <VINCULOS ANO-INICIO="2020" ANO-FIM="" TIPO-DE-VINCULO="SERVIDOR_PUBLICO"
      ENQUADRAMENTO-FUNCIONAL="Professor EBTT" CARGA-HORARIA-SEMANAL="40" FLAG-DEDICACAO-EXCLUSIVA="SIM" />
    <ATIVIDADES-DE-PESQUISA-E-DESENVOLVIMENTO>
      <PESQUISA-E-DESENVOLVIMENTO>
        <LINHA-DE-PESQUISA TITULO-DA-LINHA-DE-PESQUISA="Engenharia de Dados" OBJETIVOS-LINHA-DE-PESQUISA="Pipelines abertos" />
      </PESQUISA-E-DESENVOLVIMENTO>
    </ATIVIDADES-DE-PESQUISA-E-DESENVOLVIMENTO>
    <ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
      <PARTICIPACAO-EM-PROJETO>
        <PROJETO-DE-PESQUISA NOME-DO-PROJETO="Observatório Adito" ANO-INICIO="2024" ANO-FIM=""
          SITUACAO="EM_ANDAMENTO" NATUREZA="PESQUISA" DESCRICAO-DO-PROJETO="Análise de produção &amp;amp; dados">
          <EQUIPE-DO-PROJETO>
            <INTEGRANTES-DO-PROJETO NOME-COMPLETO="Ana Souza" FLAG-RESPONSAVEL="SIM" />
            <INTEGRANTES-DO-PROJETO NOME-COMPLETO="Bruno Lima" FLAG-RESPONSAVEL="NAO" />
          </EQUIPE-DO-PROJETO>
          <FINANCIADORES-DO-PROJETO>
            <FINANCIADOR-DO-PROJETO NOME-INSTITUICAO="FAPES" NATUREZA="AUXILIO_FINANCEIRO" />
          </FINANCIADORES-DO-PROJETO>
        </PROJETO-DE-PESQUISA>
        <PROJETO-DE-PESQUISA NOME-DO-PROJETO="Oficina Aberta" ANO-INICIO="2023" ANO-FIM="2024"
          SITUACAO="CONCLUIDO" NATUREZA="EXTENSAO" DESCRICAO-DO-PROJETO="Extensão tecnológica">
          <EQUIPE-DO-PROJETO>
            <INTEGRANTES-DO-PROJETO NOME-COMPLETO="Ana Souza" FLAG-RESPONSAVEL="SIM" />
          </EQUIPE-DO-PROJETO>
        </PROJETO-DE-PESQUISA>
      </PARTICIPACAO-EM-PROJETO>
    </ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
  </ATUACAO-PROFISSIONAL>
</ATUACOES-PROFISSIONAIS>"""
    xml_areas = """<?xml version="1.0" encoding="UTF-8"?>
<AREAS-DE-ATUACAO>
  <AREA-DE-ATUACAO NOME-GRANDE-AREA-DO-CONHECIMENTO="CIENCIAS_EXATAS_E_DA_TERRA"
    NOME-DA-AREA-DO-CONHECIMENTO="Ciência da Computação"
    NOME-DA-SUB-AREA-DO-CONHECIMENTO="Sistemas de Computação"
    NOME-DA-ESPECIALIDADE="Arquitetura de Sistemas" />
</AREAS-DE-ATUACAO>"""
    xml_idiomas = """<?xml version="1.0" encoding="UTF-8"?>
<IDIOMAS>
  <IDIOMA DESCRICAO-DO-IDIOMA="Inglês" PROFICIENCIA-DE-COMPREENSAO="BEM"
    PROFICIENCIA-DE-FALA="RAZOAVELMENTE" PROFICIENCIA-DE-LEITURA="BEM" PROFICIENCIA-DE-ESCRITA="BEM" />
</IDIOMAS>"""
    xml_premios = """<?xml version="1.0" encoding="UTF-8"?>
<PREMIOS-TITULOS>
  <PREMIO-TITULO ANO-DA-PREMIACAO="2025" NOME-DO-PREMIO-OU-TITULO="Melhor Artigo &amp;amp;quot;Destaque&amp;amp;quot;"
    NOME-DA-ENTIDADE-PROMOTORA="SBC" />
</PREMIOS-TITULOS>"""
    xml_enderecos = """<?xml version="1.0" encoding="UTF-8"?>
<ENDERECO>
  <ENDERECO-PROFISSIONAL NOME-INSTITUICAO-EMPRESA="Instituto Federal do Espírito Santo"
    NOME-UNIDADE="Campus Serra" LOGRADOURO-COMPLEMENTO="Rod. ES-010, Km 6,5" BAIRRO="Manguinhos"
    CEP="29173087" CIDADE="Serra" UF="ES" PAIS="Brasil" HOME-PAGE="https://serra.ifes.edu.br"
    E-MAIL="secreto@gmail.com" DDD="27" TELEFONE="33489200" FAX="33489207" RAMAL="123" />
</ENDERECO>"""
    return {
        "estrutura": {"cvid": id_lattes, "cvdoc": json.dumps(cvdoc, ensure_ascii=False)},
        "has-content": has_content,
        "producao": producao,
        "orientacoes": orientacoes,
        "bancas": bancas,
        "eventos": eventos,
        "patentes": patentes,
        "xml": {
            "formacao": xml_formacao,
            "atuacoes": xml_atuacoes,
            "areas-atuacao": xml_areas,
            "idiomas": xml_idiomas,
            "premios-titulos": xml_premios,
            "enderecos": xml_enderecos,
        },
    }


def _mock_transport(fixtures_por_id: dict[str, dict[str, object]], *, log_urls: list[str] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if log_urls is not None:
            log_urls.append(str(request.url))
        partes = [p for p in request.url.path.split("/") if p]
        # .../cv/<id>/<resto...>
        idx_cv = partes.index("cv")
        ident = partes[idx_cv + 1]
        resto = "/".join(partes[idx_cv + 2:])
        fix = fixtures_por_id.get(ident)
        if fix is None:
            return httpx.Response(404)
        if resto == "estrutura":
            return httpx.Response(200, json=fix["estrutura"])
        if resto == "secoes/has-content":
            return httpx.Response(200, json=fix["has-content"])
        if resto in ("producao", "orientacoes", "bancas", "eventos", "patentes"):
            val = fix.get(resto)
            if val is None:
                return httpx.Response(204)
            return httpx.Response(200, json=val)
        if resto == "secao.xml":
            sec = request.url.params.get("secao", "")
            xml_txt = (fix.get("xml") or {}).get(sec)
            if not xml_txt:
                return httpx.Response(204)
            return httpx.Response(200, text=xml_txt, headers={"Content-Type": "application/xml"})
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def test_filtro_tira_sexo_mantem_endereco_sem_telefone_e_tira_secao_nova():
    filtrado, descartados = filtrar_curriculo(_cv())
    info = filtrado["informacoes_pessoais"]
    assert "sexo" not in info and "campo_novo" not in info   # padrão falso do scriptLattes
    assert info["endereco_profissional"] == "Rua X,"
    assert sem_contato("Ifes, Serra, ES Telefone: (27) 33489200 Fax: (27) 33489207 URL da Homepage: http://x") \
        == "Ifes, Serra, ES URL da Homepage: http://x"
    assert "secao_nova" not in filtrado
    assert descartados == {"secao_nova", "informacoes_pessoais.campo_novo"}


def test_converter_mascara_email_e_recusa_curriculo_vazio(base, tmp_path):
    origem = tmp_path / "json"
    origem.mkdir()
    (origem / f"00_Ana-Souza_{ID}.json").write_text(json.dumps(_cv()), encoding="utf-8")
    vazio = _cv("[Nome-nao-identificado]")
    vazio["informacoes_pessoais"]["id_lattes"] = ID2
    (origem / f"01_x_{ID2}.json").write_text(json.dumps(vazio), encoding="utf-8")
    exe = Execucao("lattes", "conversao")
    converter_pasta(origem, exe)
    gravado = ler_json(base / "brutos" / "lattes" / f"{ID}.json")
    assert "@" not in json.dumps(gravado)
    assert not (base / "brutos" / "lattes" / f"{ID2}.json").exists()
    assert exe.contagens["curriculos"] == 1 and len(exe.falhas) == 1


def test_leitor_lattes(base, tmp_path):
    origem = tmp_path / "json"
    origem.mkdir()
    (origem / f"00_{ID}.json").write_text(json.dumps(_cv()), encoding="utf-8")
    converter_pasta(origem, Execucao("lattes", "conversao"))
    ocs = list(ler_lattes(base / "brutos" / "lattes"))
    papeis = {(o.nome, o.papel, o.id_fonte) for o in ocs}
    assert ("Ana Souza", "titular_curriculo", ID) in papeis
    assert ("Ana Souza", "coordenador_projeto", None) in papeis
    assert ("Bruno Lima", "integrante_projeto", None) in papeis
    assert ("Carla Dias", "orientado", None) in papeis
    assert ("Davi Reis", "candidato_banca", None) in papeis


def test_ler_lista(tmp_path):
    """Mantém retrocompatibilidade com CSV `nome,lattes_id`."""
    csv = tmp_path / "lattes.csv"
    csv.write_text("nome,lattes_id\nAna,1234567890123456\nBia,123\nAna,1234567890123456\n,1111111111111111\n",
                   encoding="utf-8")
    validos, invalidos = ler_lista(csv)
    assert validos == [("Ana", "1234567890123456")]
    assert len(invalidos) == 2


def test_ler_lista_formato_list_com_html_comentarios_e_deduplicacao(tmp_path):
    """Lê formato nativo `.list` (`lattes_id,nome` sem cabeçalho), normaliza HTML e deduplica."""
    from adito_etl.fontes.lattes.download import lista_padrao

    assert lista_padrao().name == "lattes.list"
    lista = tmp_path / "lattes.list"
    lista.write_text(
        '# "Lista exportada do Horizon (com aspa não fechada no comentário)\n'
        "\n"
        "0691840402264190,Abrahao Alexandre Alden Elesbon\n"
        "6602170181573151,Larissa Itami O&#039;Hara Salim\n"
        "0691840402264190,Duplicado Com Mesmo ID\n"
        "123,ID Curto\n"
        "1111111111111111,\n"
        "LinhaSemVirgula\n",
        encoding="utf-8",
    )
    validos, invalidos = ler_lista(lista)
    assert validos == [
        ("Abrahao Alexandre Alden Elesbon", "0691840402264190"),
        ("Larissa Itami O'Hara Salim", "6602170181573151"),
    ]
    assert len(invalidos) == 3


def test_ler_lista_csv_com_colunas_extras_cabecalho_invertido_e_virgula_no_nome(tmp_path):
    """Suporta CSV com colunas extras, cabeçalho `lattes_id,nome` e nome contendo vírgula entre aspas."""
    csv_extra = tmp_path / "extra.csv"
    csv_extra.write_text(
        'nome,lattes_id,campus\n'
        '"Silva, Ana",1234567890123456,Serra\n'
        'Bruno Lima,6543210987654321,Vitória\n',
        encoding="utf-8",
    )
    validos, invalidos = ler_lista(csv_extra)
    assert validos == [
        ("Silva, Ana", "1234567890123456"),
        ("Bruno Lima", "6543210987654321"),
    ]
    assert invalidos == []

    csv_inv = tmp_path / "invertido.csv"
    csv_inv.write_text(
        "lattes_id,nome\n"
        "1234567890123456,Ana Souza\n",
        encoding="utf-8",
    )
    validos_inv, invalidos_inv = ler_lista(csv_inv)
    assert validos_inv == [("Ana Souza", "1234567890123456")]
    assert invalidos_inv == []


def test_agencia_da_orientacao():
    from adito_etl.fontes.lattes.financiadores import agencia
    base = "Ana. Título. 2026. Dissertação (Mestrado em X) - "
    ifes = "Instituto Federal de Educação, Ciência e Tecnologia do Espírito Santo"
    assert agencia(base + ifes + ", Fundação de Amparo à Pesquisa do Espírito Santo. Orientador: Bia.") == \
        "Fundação de Amparo à Pesquisa do Espírito Santo"
    assert agencia(base + ifes + ", . Orientador: Bia.") is None
    assert agencia(base + ifes + ". Orientador: Bia.") is None
    assert agencia(base + "Instituto Federal de Educação, Ciência e Tecnologia do. Orientador: Bia.") is None
    assert agencia(base + "Universidade Federal do Espírito Santo. Orientador: Bia.") is None
    assert agencia(base + ifes + ", Coordenação de Aperfeiçoamento de Pessoal de Nível Superior. Bia.") == \
        "Coordenação de Aperfeiçoamento de Pessoal de Nível Superior"


def test_extracao_api_completa_mapeamento_pii_e_leitor(base, tmp_path):
    lista_path = tmp_path / "lattes.list"
    lista_path.write_text(f"{ID},Ana Souza\n", encoding="utf-8")

    transport = _mock_transport({ID: _api_fixture(ID, "Ana Souza")})
    exe = extrair_lattes(lista_path, workers=1, transport=transport, dormir=lambda _: None, log=lambda _: None)

    assert exe.contagens["curriculos"] == 1
    assert exe.contagens["orientacoes_com_financiador"] == 1
    assert exe.contagens["valores_mascarados"] >= 1
    assert not exe.falhas

    arq = base / "brutos" / "lattes" / f"{ID}.json"
    gravado = ler_json(arq)
    texto_bruto = json.dumps(gravado, ensure_ascii=False)
    # Garantias LGPD / anti-PII
    assert "@" not in texto_bruto
    assert "33489200" not in texto_bruto
    assert "33489207" not in texto_bruto
    assert "secreto" not in texto_bruto
    assert not list((base / "trabalho").glob("**/*.xml"))

    info = gravado["informacoes_pessoais"]
    assert info["id_lattes"] == ID
    assert info["nome_completo"] == "Ana Souza"
    assert info["bolsa_produtividade"] == "Produtividade em Pesquisa - Nível 2"
    assert info["atualizacao_cv"] == "25/11/2026"
    assert info["url"] == f"http://lattes.cnpq.br/{ID}"
    assert "Campus Serra" in info["endereco_profissional"]

    # Formação, atuação, projetos, linhas, áreas, idiomas e prêmios
    assert gravado["formacao_academica"][0]["tipo"] == "Doutorado em Ciência da Computação"
    assert "Orientador: Prof. Orientador." in gravado["formacao_academica"][0]["descricao"]
    assert "Coorientador: Prof. Coorientador." in gravado["formacao_academica"][0]["descricao"]
    assert gravado["atuacao_profissional"][0]["ano_fim"] == "Atual"
    assert len(gravado["projetos_pesquisa"]) == 1
    assert len(gravado["projetos_extensao"]) == 1
    assert gravado["projetos_pesquisa"][0]["descricao"] == "Análise de produção & dados"
    assert gravado["projetos_pesquisa"][0]["financiadores"][0]["nome"] == "FAPES"
    assert gravado["linhas_de_pesquisa"] == [{"nome": "Engenharia de Dados", "objetivo": "Pipelines abertos"}]
    assert gravado["areas_de_atuacao"][0]["grande_area"] == "Ciências Exatas e da Terra"
    assert gravado["idiomas"][0] == {"nome": "Inglês", "compreende": "Bem", "fala": "Razoavelmente", "le": "Bem", "escreve": "Bem"}
    assert gravado["premios_titulos"][0]["descricao"] == 'Melhor Artigo "Destaque", SBC.'

    # Produções, patentes, orientações, bancas e eventos
    art = gravado["producao_bibliografica"]["artigos_periodicos"][0]
    assert art["titulo"] == "Arquitetura Distribuída & Resiliente"
    assert art["doi"] == "10.1145/1234567"
    assert art["paginas"] == "10-25"
    assert art["autores"] == "SOUZA, A. ; LIMA, B."
    assert len(gravado["producao_bibliografica"]["trabalhos_completos_congressos"]) == 1
    assert len(gravado["producao_bibliografica"]["capitulos_livros"]) == 1
    assert len(gravado["producao_tecnica"]["softwares_sem_patente"]) == 1
    assert gravado["patentes_registros"]["programas_computador"][0]["codigo_registro"] == "BR512025000123-4"
    assert gravado["patentes_registros"]["programas_computador"][0]["data_registro"] == "2025-05-10"
    assert gravado["orientacoes"]["concluidas"]["mestrado"][0]["financiador"] == \
        "Fundação de Amparo à Pesquisa do Espírito Santo"
    assert len(gravado["orientacoes"]["em_andamento"]["iniciacao_cientifica"]) == 1
    assert gravado["bancas"]["mestrado"][0]["aluno"] == "Davi Reis"
    assert gravado["eventos"]["participacoes"][0]["evento"] == "CSBC 2025"
    assert gravado["eventos"]["organizacoes"][0]["evento"] == "Simpósio Capixaba de Dados"

    # Compatibilidade direta com cruzamento/leitores.py
    ocs = list(ler_lattes(base / "brutos" / "lattes"))
    papeis = {(o.nome, o.papel, o.id_fonte) for o in ocs}
    assert ("Ana Souza", "titular_curriculo", ID) in papeis
    assert ("Ana Souza", "coordenador_projeto", None) in papeis
    assert ("Bruno Lima", "integrante_projeto", None) in papeis
    assert ("Carla Dias", "orientado", None) in papeis
    assert ("Lucas Prado", "orientado", None) in papeis
    assert ("Davi Reis", "candidato_banca", None) in papeis


def test_has_content_false_pula_endpoints_e_204_vira_secao_vazia():
    fix = _api_fixture(ID, "Ana Souza")
    fix["has-content"] = {
        "presence": {
            "producoes": False,
            "orientacoes": False,
            "bancas": False,
            "eventos": False,
            "patentes": False,
            "formacao": True,
            "atuacoes": False,
            "areas-atuacao": False,
            "idiomas": False,
            "premios-titulos": False,
            "enderecos": False,
        }
    }
    fix["xml"] = {"formacao": ""}  # simula HTTP 204
    chamadas: list[str] = []
    with ClienteLattesAPI(transport=_mock_transport({ID: fix}, log_urls=chamadas), dormir=lambda _: None) as cli:
        payload = cli.buscar_curriculo(ID)
    assert not any(u.endswith("/producao") for u in chamadas)
    assert not any("secao=atuacoes" in u for u in chamadas)
    assert any("secao=formacao" in u for u in chamadas)
    cv, com_fin = mapear_curriculo(payload)
    assert com_fin == 0
    assert cv["formacao_academica"] == []
    assert cv["producao_bibliografica"]["artigos_periodicos"] == []


def test_recusa_curriculo_sem_nome_completo():
    fix = _api_fixture(ID, "")
    with ClienteLattesAPI(transport=_mock_transport({ID: fix}), dormir=lambda _: None) as cli:
        payload = cli.buscar_curriculo(ID)
    with pytest.raises(ValueError, match="nome_completo"):
        mapear_curriculo(payload)


def test_retry_backoff_em_429_e_503():
    fix = _api_fixture(ID, "Ana Souza")
    base_handler = _mock_transport({ID: fix}).handler
    tentativas_est = {"n": 0}
    esperas: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/estrutura"):
            tentativas_est["n"] += 1
            if tentativas_est["n"] == 1:
                return httpx.Response(429, headers={"Retry-After": "1.5"})
            if tentativas_est["n"] == 2:
                return httpx.Response(503)
        return base_handler(request)

    with ClienteLattesAPI(
        tentativas=3,
        espera_s=2.0,
        transport=httpx.MockTransport(handler),
        dormir=esperas.append,
    ) as cli:
        payload = cli.buscar_curriculo(ID)

    assert tentativas_est["n"] == 3
    assert esperas == [1.5, 4.0]
    assert payload.cvdoc["NUMERO-IDENTIFICADOR"] == ID


def test_falha_isolada_404_preserva_arquivo_anterior_e_nao_trava(base, tmp_path):
    destino = base / "brutos" / "lattes"
    destino.mkdir(parents=True, exist_ok=True)
    anterior = {"informacoes_pessoais": {"id_lattes": ID2, "nome_completo": "Arquivo Anterior"}}
    (destino / f"{ID2}.json").write_text(json.dumps(anterior), encoding="utf-8")

    csv_path = tmp_path / "lattes.csv"
    csv_path.write_text(f"nome,lattes_id\nAna Souza,{ID}\nAusente,{ID2}\n", encoding="utf-8")

    transport = _mock_transport({ID: _api_fixture(ID, "Ana Souza")})
    exe = extrair_lattes(csv_path, workers=2, transport=transport, dormir=lambda _: None, log=lambda _: None)

    assert exe.contagens["curriculos"] == 1
    assert len(exe.falhas) == 1
    assert exe.falhas[0]["unidade"] == f"lattes:{ID2}"
    assert (destino / f"{ID}.json").exists()
    # Arquivo anterior preservado intacto
    assert ler_json(destino / f"{ID2}.json") == anterior


def test_todos_falham_levanta_erro_fatal(base, tmp_path):
    csv_path = tmp_path / "lattes.csv"
    csv_path.write_text(f"nome,lattes_id\nAusente,{ID2}\n", encoding="utf-8")
    transport = _mock_transport({})
    with pytest.raises(RuntimeError, match="nenhum currículo baixado"):
        extrair_lattes(csv_path, workers=1, transport=transport, dormir=lambda _: None, log=lambda _: None)


def test_404_nao_retenta():
    chamadas = {"n": 0}

    def handler(_: httpx.Request) -> httpx.Response:
        chamadas["n"] += 1
        return httpx.Response(404)

    with ClienteLattesAPI(tentativas=3, transport=httpx.MockTransport(handler), dormir=lambda _: None) as cli:
        with pytest.raises(CurriculoIndisponivel):
            cli.buscar_curriculo(ID2)
    assert chamadas["n"] == 1


def test_retry_em_timeout_e_remote_protocol_error():
    fix = _api_fixture(ID, "Ana Souza")
    base_handler = _mock_transport({ID: fix}).handler
    tentativas = {"n": 0}
    esperas: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/estrutura"):
            tentativas["n"] += 1
            if tentativas["n"] == 1:
                raise httpx.ReadTimeout("timeout simulado", request=request)
            if tentativas["n"] == 2:
                raise httpx.RemoteProtocolError("conexão fechada", request=request)
        return base_handler(request)

    with ClienteLattesAPI(
        tentativas=3,
        espera_s=1.0,
        transport=httpx.MockTransport(handler),
        dormir=esperas.append,
    ) as cli:
        payload = cli.buscar_curriculo(ID)

    assert tentativas["n"] == 3
    assert esperas == [1.0, 2.0]
    assert payload.cvdoc["NUMERO-IDENTIFICADOR"] == ID


def test_config_via_env_vars(monkeypatch):
    monkeypatch.setenv("LATTES_API_URL", "https://mirror.exemplo/cv/")
    monkeypatch.setenv("LATTES_TIMEOUT_S", "12.5")
    monkeypatch.setenv("LATTES_TENTATIVAS", "4")
    monkeypatch.setenv("LATTES_ESPERA_S", "0.5")

    with ClienteLattesAPI(transport=httpx.MockTransport(lambda _: httpx.Response(404))) as cli:
        assert cli.base_url == "https://mirror.exemplo/cv"
        assert cli.timeout_s == 12.5
        assert cli.tentativas == 4
        assert cli.espera_s == 0.5


def test_max_cv_limita_e_max_cv_zero_nao_baixa_todos(base, tmp_path):
    csv_path = tmp_path / "lattes.csv"
    csv_path.write_text(f"nome,lattes_id\nAna Souza,{ID}\nBruno Lima,{ID2}\n", encoding="utf-8")
    transport = _mock_transport({
        ID: _api_fixture(ID, "Ana Souza"),
        ID2: _api_fixture(ID2, "Bruno Lima"),
    })

    exe = extrair_lattes(csv_path, workers=1, max_cv=1, transport=transport, dormir=lambda _: None, log=lambda _: None)
    assert exe.contagens["curriculos"] == 1
    assert (base / "brutos" / "lattes" / f"{ID}.json").exists()
    assert not (base / "brutos" / "lattes" / f"{ID2}.json").exists()

    with pytest.raises(RuntimeError, match="nenhum currículo válido"):
        extrair_lattes(csv_path, workers=1, max_cv=0, transport=transport, dormir=lambda _: None, log=lambda _: None)


def test_entidades_multiplo_escape_projeto_concluido_sem_fim_e_xml_malformado():
    fix = _api_fixture(ID, "Ana Souza")
    fix["producao"][0]["tituloProducao"] = "Apps &amp;amp;amp;amp; Systems"
    fix["xml"]["formacao"] = "<formacao><QUEBRADO"
    fix["xml"]["atuacoes"] = """<?xml version="1.0" encoding="UTF-8"?>
<ATUACOES-PROFISSIONAIS>
  <ATUACAO-PROFISSIONAL NOME-INSTITUICAO="Ifes">
    <ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
      <PARTICIPACAO-EM-PROJETO>
        <PROJETO-DE-PESQUISA NOME-DO-PROJETO="Projeto Antigo" ANO-INICIO="2018" ANO-FIM=""
          SITUACAO="CONCLUIDO" NATUREZA="PESQUISA" DESCRICAO-DO-PROJETO="Desc" />
      </PARTICIPACAO-EM-PROJETO>
    </ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
  </ATUACAO-PROFISSIONAL>
</ATUACOES-PROFISSIONAIS>"""

    with ClienteLattesAPI(transport=_mock_transport({ID: fix}), dormir=lambda _: None) as cli:
        payload = cli.buscar_curriculo(ID)

    cv, _ = mapear_curriculo(payload)
    assert cv["producao_bibliografica"]["artigos_periodicos"][0]["titulo"] == "Apps & Systems"
    assert cv["formacao_academica"] == []  # XML malformado não derruba o currículo
    assert cv["projetos_pesquisa"][0]["ano_conclusao"] == ""


def test_formacao_interrompida_e_bolsa_com_e_sem_descricao():
    fix = _api_fixture(ID, "Ana Souza")
    fix["xml"]["formacao"] = """<?xml version="1.0" encoding="UTF-8"?>
<formacao>
  <FORMACAO-ACADEMICA-TITULACAO>
    <GRADUACAO ANO-DE-INICIO="2010" ANO-DE-CONCLUSAO="2012" STATUS-DO-CURSO="INCOMPLETO"
      NOME-INSTITUICAO="Universidade Federal do Espírito Santo" NOME-CURSO="Física" />
    <MESTRADO ANO-DE-INICIO="2015" ANO-DE-CONCLUSAO="2016" STATUS-DO-CURSO="INCOMPLETO"
      NOME-INSTITUICAO="Universidade Federal do Espírito Santo" NOME-CURSO="Informática" />
    <GRADUACAO ANO-DE-INICIO="2012" ANO-DE-CONCLUSAO="2016" STATUS-DO-CURSO="CONCLUIDO"
      NOME-INSTITUICAO="Universidade Federal do Espírito Santo" NOME-CURSO="Ciência da Computação" />
  </FORMACAO-ACADEMICA-TITULACAO>
</formacao>"""

    # Caso 1: dscModalidade presente (preserva descrição completa + nível)
    with ClienteLattesAPI(transport=_mock_transport({ID: fix}), dormir=lambda _: None) as cli:
        cv, _ = mapear_curriculo(cli.buscar_curriculo(ID))

    assert [f["tipo"] for f in cv["formacao_academica"]] == [
        "Graduação interrompida em Física",
        "Mestrado interrompido em Informática",
        "Graduação em Ciência da Computação",
    ]
    assert cv["informacoes_pessoais"]["bolsa_produtividade"] == "Produtividade em Pesquisa - Nível 2"

    # Caso 2: sem dscModalidade, cai em codModalidade
    cvdoc_sem_desc = json.loads(fix["estrutura"]["cvdoc"])
    cvdoc_sem_desc["BOLSA"] = {"codCategoria": "C", "dscModalidade": "", "codModalidade": "DTI"}
    fix["estrutura"]["cvdoc"] = json.dumps(cvdoc_sem_desc, ensure_ascii=False)
    with ClienteLattesAPI(transport=_mock_transport({ID: fix}), dormir=lambda _: None) as cli:
        cv2, _ = mapear_curriculo(cli.buscar_curriculo(ID))
    assert cv2["informacoes_pessoais"]["bolsa_produtividade"] == "DTI - Nível C"

