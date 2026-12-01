"""Mapeia o `PayloadLattes` (JSON + XML da API do CNPq) para o contrato `brutos/lattes/<id>.json`.

Todas as funções são puras (sem rede nem disco) e mantêm compatibilidade total com:
- `adito_etl.fontes.lattes.colunas` (`SECOES` e `INFORMACOES_PESSOAIS`)
- `adito_etl.cruzamento.leitores.ler_lattes`
- `scripts/popular_banco.py` (tabelas Lattes e views analíticas)

Restrições LGPD:
- Em `<ENDERECO-PROFISSIONAL>`, campos de contato (`E-MAIL`, `DDD`, `TELEFONE`,
  `FAX`, `RAMAL`, `CAIXA-POSTAL`) são explicitamente ignorados.
- `download.py` ainda passa o resultado por `filtrar_curriculo` (`sem_contato` +
  `_sem_chaves_pessoais`) e `pii.sanitizar`.
"""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from typing import Any

from .api_cnpq import PayloadLattes
from .converter import LATTES_ID, sem_contato

_DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\]\"'<>]+)", re.IGNORECASE)

_GRANDES_AREAS: dict[str, str] = {
    "CIENCIAS_EXATAS_E_DA_TERRA": "Ciências Exatas e da Terra",
    "CIENCIAS_BIOLOGICAS": "Ciências Biológicas",
    "ENGENHARIAS": "Engenharias",
    "CIENCIAS_DA_SAUDE": "Ciências da Saúde",
    "CIENCIAS_AGRARIAS": "Ciências Agrárias",
    "CIENCIAS_SOCIAIS_APLICADAS": "Ciências Sociais Aplicadas",
    "CIENCIAS_HUMANAS": "Ciências Humanas",
    "LINGUISTICA_LETRAS_E_ARTES": "Linguística, Letras e Artes",
    "OUTROS": "Outros",
}

_PROFICIENCIA: dict[str, str] = {
    "BEM": "Bem",
    "RAZOAVELMENTE": "Razoavelmente",
    "POUCO": "Pouco",
}

_FORMACAO_TAGS: dict[str, str] = {
    "POS-DOUTORADO": "Pós-Doutorado",
    "LIVRE-DOCENCIA": "Livre-Docência",
    "DOUTORADO": "Doutorado",
    "MESTRADO": "Mestrado",
    "MESTRADO-PROFISSIONALIZANTE": "Mestrado profissional",
    "ESPECIALIZACAO": "Especialização",
    "RESIDENCIA-MEDICA": "Residência Médica",
    "APERFEICOAMENTO": "Aperfeiçoamento",
    "GRADUACAO": "Graduação",
    "CURSO-TECNICO-PROFISSIONALIZANTE": "Curso técnico/profissionalizante",
    "ENSINO-MEDIO-SEGUNDO-GRAU": "Ensino Médio (2º grau)",
    "ENSINO-FUNDAMENTAL-PRIMEIRO-GRAU": "Ensino Fundamental (1º grau)",
}

_FORMACAO_FEMININO: frozenset[str] = frozenset({
    "GRADUACAO",
    "ESPECIALIZACAO",
    "RESIDENCIA-MEDICA",
    "LIVRE-DOCENCIA",
})

_VINCULOS: dict[str, str] = {
    "SERVIDOR_PUBLICO": "Servidor Público",
    "CELETISTA": "Celetista",
    "PROFESSOR_VISITANTE": "Professor Visitante",
    "COLABORADOR": "Colaborador",
    "BOLSISTA": "Bolsista",
    "LIVRE": "Livre",
    "OUTRO": "Outro",
}


def _limpar(valor: Any) -> str:
    """Normaliza strings da API/XML decodificando entidades HTML (inclusive duplas)."""
    if valor is None:
        return ""
    s = str(valor).strip()
    if not s:
        return ""
    for _ in range(6):
        dec = html.unescape(s)
        if dec == s:
            break
        s = dec
    return re.sub(r"[ \t]+", " ", s).strip()


def _ano_int(valor: Any) -> int | None:
    s = _limpar(valor)
    if s.isdigit() and len(s) == 4:
        return int(s)
    return None


def _ano_str(valor: Any) -> str:
    s = _limpar(valor)
    return s if (s.isdigit() and len(s) == 4) else ""


def _data_ddmmyyyy(valor: Any) -> str:
    s = _limpar(valor)
    if len(s) == 8 and s.isdigit():
        return f"{s[:2]}/{s[2:4]}/{s[4:]}"
    return s


def _parse_xml(texto: str) -> ET.Element | None:
    if not texto or not texto.strip():
        return None
    try:
        return ET.fromstring(texto)
    except ET.ParseError:
        return None


def _formatar_bolsa(bolsa: Any) -> str:
    if not isinstance(bolsa, dict):
        return ""
    cat = _limpar(bolsa.get("codCategoria"))
    mod = _limpar(bolsa.get("codModalidade"))
    desc = _limpar(bolsa.get("dscModalidade"))
    rotulo = desc or mod
    if cat:
        return f"{rotulo} - Nível {cat}" if rotulo else f"Nível {cat}"
    return rotulo


def _extrair_resumo(dados_gerais: dict[str, Any]) -> str:
    resumo = dados_gerais.get("RESUMO-CV")
    if isinstance(resumo, dict):
        return _limpar(resumo.get("TEXTO-RESUMO-CV-RH") or resumo.get("TEXTO-RESUMO-CV-RH-EN"))
    return _limpar(resumo)


def _formatar_endereco(xml_enderecos: str) -> str:
    """Monta endereço profissional ignorando estritamente campos de contato (LGPD)."""
    root = _parse_xml(xml_enderecos)
    if root is None:
        return ""
    ep = root.find(".//ENDERECO-PROFISSIONAL")
    if ep is None:
        return ""
    a = ep.attrib
    partes: list[str] = []
    inst = _limpar(a.get("NOME-INSTITUICAO-EMPRESA"))
    orgao = _limpar(a.get("NOME-ORGAO"))
    unidade = _limpar(a.get("NOME-UNIDADE"))
    cabecalho = ", ".join(p for p in (inst, orgao, unidade) if p)
    if cabecalho:
        partes.append(cabecalho + ".")
    logradouro = _limpar(a.get("LOGRADOURO-COMPLEMENTO"))
    bairro = _limpar(a.get("BAIRRO"))
    if logradouro:
        partes.append(logradouro)
    if bairro:
        partes.append(bairro)
    cep = _limpar(a.get("CEP"))
    cidade = _limpar(a.get("CIDADE"))
    uf = _limpar(a.get("UF"))
    pais = _limpar(a.get("PAIS"))
    local_cidade = f"{cidade}, {uf}" if (cidade and uf) else (cidade or uf)
    local = " - ".join(p for p in (cep, local_cidade, pais) if p)
    if local:
        partes.append(local)
    homepage = _limpar(a.get("HOME-PAGE"))
    if homepage:
        partes.append(f"URL da Homepage: {homepage}")
    return sem_contato(" ".join(partes))


def _mapear_informacoes_pessoais(payload: PayloadLattes) -> dict[str, Any]:
    doc = payload.cvdoc
    dg = doc.get("DADOS-GERAIS") if isinstance(doc.get("DADOS-GERAIS"), dict) else {}
    ident = _limpar(doc.get("NUMERO-IDENTIFICADOR")) or payload.id_lattes
    if not LATTES_ID.fullmatch(ident):
        raise ValueError(f"currículo sem id Lattes válido de 16 dígitos: {ident!r}")
    nome = _limpar(dg.get("NOME-COMPLETO"))
    if not nome:
        raise ValueError(f"currículo {ident} sem nome_completo em DADOS-GERAIS")

    return {
        "id_lattes": ident,
        "nome_completo": nome,
        "nome_citacoes": _limpar(dg.get("NOME-EM-CITACOES-BIBLIOGRAFICAS")),
        "rotulo": "",
        "periodo": "",
        "bolsa_produtividade": _formatar_bolsa(doc.get("BOLSA")),
        "endereco_profissional": _formatar_endereco(payload.xmls.get("enderecos", "")),
        "atualizacao_cv": _data_ddmmyyyy(doc.get("DATA-ATUALIZACAO")),
        "url": f"http://lattes.cnpq.br/{ident}",
        "texto_resumo": _extrair_resumo(dg),
    }


def _mapear_formacao(xml_formacao: str) -> list[dict[str, Any]]:
    root = _parse_xml(xml_formacao)
    if root is None:
        return []

    inst_extra: dict[str, tuple[str, str]] = {}
    for info in root.findall(".//INFORMACAO-ADICIONAL-INSTITUICAO"):
        cod = _limpar(info.attrib.get("CODIGO-INSTITUICAO"))
        if cod:
            inst_extra[cod] = (
                _limpar(info.attrib.get("SIGLA-INSTITUICAO")),
                _limpar(info.attrib.get("NOME-PAIS-INSTITUICAO")),
            )

    bloco = root.find(".//FORMACAO-ACADEMICA-TITULACAO")
    if bloco is None:
        bloco = root

    itens: list[dict[str, Any]] = []
    for elem in list(bloco):
        nivel = _FORMACAO_TAGS.get(elem.tag)
        if not nivel:
            continue
        a = elem.attrib
        status = _limpar(a.get("STATUS-DO-CURSO")).upper()
        if status == "INCOMPLETO":
            sufixo = "interrompida" if elem.tag in _FORMACAO_FEMININO else "interrompido"
            nivel = f"{nivel} {sufixo}"
        curso = _limpar(a.get("NOME-CURSO"))
        tipo = f"{nivel} em {curso}" if curso else nivel
        inst_nome = _limpar(a.get("NOME-INSTITUICAO"))
        cod_inst = _limpar(a.get("CODIGO-INSTITUICAO"))
        sigla, pais = inst_extra.get(cod_inst, ("", ""))
        nome_instituicao = ", ".join(p for p in (inst_nome, sigla, pais) if p)

        titulo = _limpar(
            a.get("TITULO-DA-DISSERTACAO-TESE")
            or a.get("TITULO-DO-TRABALHO-DE-CONCLUSAO-DE-CURSO")
            or a.get("TITULO-DO-TRABALHO")
            or a.get("TITULO-DA-MONOGRAFIA")
        )
        ano_obt = _limpar(a.get("ANO-DE-OBTENCAO-DO-TITULO"))
        orientador = _limpar(a.get("NOME-COMPLETO-DO-ORIENTADOR") or a.get("NOME-DO-ORIENTADOR"))
        coorientador = _limpar(a.get("NOME-DO-CO-ORIENTADOR"))
        agencia = _limpar(a.get("NOME-AGENCIA"))

        partes_desc: list[str] = []
        if titulo:
            if ano_obt:
                partes_desc.append(f"Título: {titulo}, Ano de obtenção: {ano_obt}.")
            else:
                partes_desc.append(f"Título: {titulo}.")
        if orientador:
            partes_desc.append(f"Orientador: {orientador}.")
        if coorientador:
            partes_desc.append(f"Coorientador: {coorientador}.")
        if agencia:
            partes_desc.append(f"Bolsista do(a): {agencia}.")

        itens.append({
            "tipo": tipo,
            "nome_instituicao": nome_instituicao,
            "ano_inicio": _ano_str(a.get("ANO-DE-INICIO")),
            "ano_conclusao": _ano_str(a.get("ANO-DE-CONCLUSAO")),
            "descricao": " ".join(partes_desc),
        })
    return itens


def _mapear_atuacoes_projetos_linhas(
    xml_atuacoes: str,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    root = _parse_xml(xml_atuacoes)
    if root is None:
        return [], [], [], [], []

    atuacoes: list[dict[str, Any]] = []
    proj_pesquisa: list[dict[str, Any]] = []
    proj_extensao: list[dict[str, Any]] = []
    proj_desenv: list[dict[str, Any]] = []
    linhas: list[dict[str, Any]] = []
    linhas_vistas: set[str] = set()

    for atu in root.findall(".//ATUACAO-PROFISSIONAL"):
        inst_nome = _limpar(atu.attrib.get("NOME-INSTITUICAO"))

        atividades: list[str] = []
        for elem in atu.findall(".//DIRECAO-E-ADMINISTRACAO"):
            cargo = _limpar(elem.attrib.get("CARGO-OU-FUNCAO"))
            if cargo:
                atividades.append(cargo)
        for elem in atu.findall(".//ENSINO"):
            curso = _limpar(elem.attrib.get("NOME-CURSO"))
            if curso:
                atividades.append(f"Ensino: {curso}")
        for elem in atu.findall(".//CONSELHO-COMISSAO-E-CONSULTORIA"):
            esp = _limpar(elem.attrib.get("ESPECIFICACAO"))
            if esp:
                atividades.append(esp)
        for elem in atu.findall(".//OUTRA-ATIVIDADE-TECNICO-CIENTIFICA"):
            atv = _limpar(elem.attrib.get("ATIVIDADE-REALIZADA"))
            if atv:
                atividades.append(atv)

        vinculos = atu.findall("./VINCULOS")
        if vinculos:
            for idx, vinc in enumerate(vinculos):
                va = vinc.attrib
                ano_ini = _ano_str(va.get("ANO-INICIO"))
                ano_fim_raw = _ano_str(va.get("ANO-FIM"))
                ano_fim = ano_fim_raw or ("Atual" if ano_ini else "")
                tipo_v = _limpar(va.get("OUTRO-VINCULO-INFORMADO")) or _VINCULOS.get(
                    _limpar(va.get("TIPO-DE-VINCULO")).upper(),
                    _limpar(va.get("TIPO-DE-VINCULO")),
                )
                enq = _limpar(va.get("OUTRO-ENQUADRAMENTO-FUNCIONAL-INFORMADO")) or _limpar(
                    va.get("ENQUADRAMENTO-FUNCIONAL")
                )
                ch = _limpar(va.get("CARGA-HORARIA-SEMANAL"))
                de = _limpar(va.get("FLAG-DEDICACAO-EXCLUSIVA")).upper() == "SIM"
                partes_reg: list[str] = []
                if ch:
                    partes_reg.append(f"Carga horária: {ch}")
                if de:
                    partes_reg.append("Dedicação exclusiva")
                regime = ", ".join(partes_reg)

                atuacoes.append({
                    "instituicao": inst_nome,
                    "instituicao_nome": inst_nome,
                    "periodo": f"{ano_ini} - {ano_fim}".strip(" -") if (ano_ini or ano_fim) else None,
                    "ano_inicio": ano_ini or None,
                    "ano_fim": ano_fim or None,
                    "vinculo": tipo_v or None,
                    "enquadramento": enq or None,
                    "regime": regime or None,
                    "atividades": atividades if idx == 0 else [],
                })
        elif inst_nome and atividades:
            atuacoes.append({
                "instituicao": inst_nome,
                "instituicao_nome": inst_nome,
                "periodo": None,
                "ano_inicio": None,
                "ano_fim": None,
                "vinculo": None,
                "enquadramento": None,
                "regime": None,
                "atividades": atividades,
            })

        for lp in atu.findall(".//LINHA-DE-PESQUISA"):
            titulo_lp = _limpar(lp.attrib.get("TITULO-DA-LINHA-DE-PESQUISA"))
            if not titulo_lp:
                continue
            chave_lp = titulo_lp.casefold()
            if chave_lp in linhas_vistas:
                continue
            linhas_vistas.add(chave_lp)
            linhas.append({
                "nome": titulo_lp,
                "objetivo": _limpar(lp.attrib.get("OBJETIVOS-LINHA-DE-PESQUISA")),
            })

        for proj in atu.findall(".//PROJETO-DE-PESQUISA"):
            pa = proj.attrib
            nome_p = _limpar(pa.get("NOME-DO-PROJETO"))
            if not nome_p:
                continue
            ano_ini = _ano_str(pa.get("ANO-INICIO"))
            ano_fim_raw = _ano_str(pa.get("ANO-FIM"))
            situacao = _limpar(pa.get("SITUACAO")).upper()
            ano_conc = ano_fim_raw or ("" if situacao == "CONCLUIDO" else "Atual")

            integrantes: list[dict[str, str]] = []
            for mem in proj.findall(".//INTEGRANTES-DO-PROJETO"):
                nome_m = _limpar(mem.attrib.get("NOME-COMPLETO"))
                if not nome_m:
                    continue
                papel = "Coordenador" if _limpar(mem.attrib.get("FLAG-RESPONSAVEL")).upper() == "SIM" else "Integrante"
                integrantes.append({"nome": nome_m, "papel": papel})

            financiadores: list[dict[str, str]] = []
            for fin in proj.findall(".//FINANCIADOR-DO-PROJETO"):
                nome_f = _limpar(fin.attrib.get("NOME-INSTITUICAO"))
                if not nome_f:
                    continue
                financiadores.append({
                    "nome": nome_f,
                    "tipo_apoio": _limpar(fin.attrib.get("NATUREZA")),
                })

            natureza = _limpar(pa.get("NATUREZA")).upper()
            item_proj = {
                "nome": nome_p,
                "ano_inicio": ano_ini,
                "ano_conclusao": ano_conc,
                "descricao": _limpar(pa.get("DESCRICAO-DO-PROJETO")),
                "tipo": natureza.capitalize() if natureza else "Pesquisa",
                "integrantes": integrantes,
                "financiadores": financiadores,
            }
            if natureza == "EXTENSAO":
                proj_extensao.append(item_proj)
            elif natureza == "DESENVOLVIMENTO":
                proj_desenv.append(item_proj)
            else:
                proj_pesquisa.append(item_proj)

    return atuacoes, proj_pesquisa, proj_extensao, proj_desenv, linhas


def _mapear_areas(xml_areas: str) -> list[dict[str, Any]]:
    root = _parse_xml(xml_areas)
    if root is None:
        return []
    saida: list[dict[str, Any]] = []
    for elem in root.findall(".//AREA-DE-ATUACAO"):
        a = elem.attrib
        ga_raw = _limpar(a.get("NOME-GRANDE-AREA-DO-CONHECIMENTO"))
        ga = _GRANDES_AREAS.get(ga_raw.upper(), ga_raw.replace("_", " ").title() if ga_raw else "")
        saida.append({
            "grande_area": ga,
            "area": _limpar(a.get("NOME-DA-AREA-DO-CONHECIMENTO")),
            "subarea": _limpar(a.get("NOME-DA-SUB-AREA-DO-CONHECIMENTO")),
            "especialidade": _limpar(a.get("NOME-DA-ESPECIALIDADE")),
        })
    return saida


def _mapear_idiomas(xml_idiomas: str) -> list[dict[str, Any]]:
    root = _parse_xml(xml_idiomas)
    if root is None:
        return []
    saida: list[dict[str, Any]] = []
    for elem in root.findall(".//IDIOMA"):
        a = elem.attrib
        nome = _limpar(a.get("DESCRICAO-DO-IDIOMA"))
        if not nome:
            continue
        def _nivel(chave: str) -> str:
            bruto = _limpar(a.get(chave))
            return _PROFICIENCIA.get(bruto.upper(), bruto)

        saida.append({
            "nome": nome,
            "compreende": _nivel("PROFICIENCIA-DE-COMPREENSAO"),
            "fala": _nivel("PROFICIENCIA-DE-FALA"),
            "le": _nivel("PROFICIENCIA-DE-LEITURA"),
            "escreve": _nivel("PROFICIENCIA-DE-ESCRITA"),
        })
    return saida


def _mapear_premios(xml_premios: str) -> list[dict[str, Any]]:
    root = _parse_xml(xml_premios)
    if root is None:
        return []
    saida: list[dict[str, Any]] = []
    for elem in root.findall(".//PREMIO-TITULO"):
        a = elem.attrib
        nome = _limpar(a.get("NOME-DO-PREMIO-OU-TITULO"))
        entidade = _limpar(a.get("NOME-DA-ENTIDADE-PROMOTORA"))
        if not nome:
            continue
        descricao = f"{nome}, {entidade}." if entidade else nome
        saida.append({
            "descricao": descricao,
            "ano": _ano_int(a.get("ANO-DA-PREMIACAO")),
        })
    return saida


def _coautores_str(coautores: Any) -> str:
    if not isinstance(coautores, list):
        return ""
    nomes: list[str] = []
    for c in coautores:
        if not isinstance(c, dict):
            continue
        nome = _limpar(c.get("nomeCitacaoBibliografica"))
        if nome and nome.lower() not in ("et.al", "et al", "et al."):
            if not nomes or nomes[-1] != nome:
                nomes.append(nome)
    return " ; ".join(nomes)


def _extrair_doi(item: dict[str, Any]) -> str:
    comp = item.get("complementos") if isinstance(item.get("complementos"), dict) else {}
    for candidato in (item.get("urlProducao"), comp.get("homepage")):
        s = _limpar(candidato)
        if not s:
            continue
        m = _DOI_RE.search(s)
        if m:
            return m.group(1).rstrip(".,;]")
    return ""


def _paginas(ini: Any, fim: Any) -> str:
    p_ini = _limpar(ini)
    p_fim = _limpar(fim)
    if p_ini and p_fim:
        return f"{p_ini}-{p_fim}"
    return p_ini or p_fim


def _mapear_producoes(
    itens: list[dict[str, Any]],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    bib: dict[str, list[dict[str, Any]]] = {
        "artigos_periodicos": [],
        "artigos_aceitos": [],
        "trabalhos_completos_congressos": [],
        "resumos_expandidos": [],
        "resumos_congressos": [],
        "apresentacoes_trabalhos": [],
        "textos_jornais": [],
        "livros_publicados": [],
        "capitulos_livros": [],
        "outras_producoes": [],
    }
    tec: dict[str, list[dict[str, Any]]] = {
        "softwares_com_patente": [],
        "softwares_sem_patente": [],
        "produtos_tecnologicos": [],
        "processos_tecnicas": [],
        "trabalhos_tecnicos": [],
        "outras_producoes_tecnicas": [],
        "entrevistas": [],
    }
    art: list[dict[str, Any]] = []

    for item in itens:
        titulo = _limpar(item.get("tituloProducao"))
        if not titulo:
            continue
        tipo = _limpar(item.get("tipoProducao")).lower()
        sub = _limpar(item.get("subTipoproducao")).lower()
        nome_tipo = _limpar(item.get("producaoNomeTipo"))
        nome_tipo_l = nome_tipo.lower()
        comp = item.get("complementos") if isinstance(item.get("complementos"), dict) else {}

        ano_val = _ano_int(item.get("anoProducao"))
        autores = _coautores_str(item.get("coautores"))
        doi = _extrair_doi(item)
        issn_isbn = _limpar(item.get("codIssn") or comp.get("issnIsbn"))
        volume = _limpar(item.get("numeroVolume"))
        numero = _limpar(item.get("numeroFasciculo"))
        pags = _paginas(item.get("numeroPaginaInicial"), item.get("numeroPaginaFinal"))
        revista = _limpar(item.get("tituloPeriodicoPublic") or item.get("nmePeriodico"))
        editora = _limpar(item.get("nomeEditora"))
        cidade = _limpar(item.get("cidadeEditora"))
        nome_ev = _limpar(item.get("nomeEvento"))
        anais = _limpar(item.get("tituloDosAnaisOuProcedings"))
        evento = f"{nome_ev}. {anais}" if (nome_ev and anais and nome_ev.casefold() != anais.casefold()) else (nome_ev or anais)

        if "bibliogr" in tipo:
            if "artigos completos" in sub:
                bib["artigos_periodicos"].append({
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "revista": revista,
                    "issn": issn_isbn,
                    "doi": doi,
                    "volume": volume,
                    "numero": numero,
                    "paginas": pags,
                })
            elif "artigos aceitos" in sub:
                bib["artigos_aceitos"].append({
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "revista": revista,
                    "issn": issn_isbn,
                    "doi": doi,
                })
            elif "anais de congressos" in sub or "congresso" in sub:
                registro = {
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "evento": evento,
                    "cidade": cidade,
                    "isbn": issn_isbn,
                    "doi": doi,
                    "volume": volume,
                    "paginas": pags,
                }
                if "expandido" in nome_tipo_l:
                    bib["resumos_expandidos"].append(registro)
                elif "resumo" in nome_tipo_l:
                    bib["resumos_congressos"].append(registro)
                else:
                    bib["trabalhos_completos_congressos"].append(registro)
            elif "apresenta" in sub:
                bib["apresentacoes_trabalhos"].append({
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "evento": evento,
                    "tipo": nome_tipo,
                })
            elif "jornais" in sub or "jornal" in sub:
                bib["textos_jornais"].append({
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "jornal": revista,
                    "issn": issn_isbn,
                    "paginas": pags,
                })
            elif "livros" in sub or "capítulos" in sub or "capitulos" in sub:
                if "capítulo" in nome_tipo_l or "capitulo" in nome_tipo_l:
                    bib["capitulos_livros"].append({
                        "titulo": titulo,
                        "ano": ano_val,
                        "autores": autores,
                        "editora": editora,
                        "cidade": cidade,
                        "isbn": issn_isbn,
                        "volume": volume,
                        "paginas": pags,
                    })
                else:
                    bib["livros_publicados"].append({
                        "titulo": titulo,
                        "ano": ano_val,
                        "autores": autores,
                        "editora": editora,
                        "cidade": cidade,
                        "isbn": issn_isbn,
                        "paginas": pags,
                    })
            else:
                bib["outras_producoes"].append({
                    "titulo": titulo,
                    "ano": ano_val,
                    "autores": autores,
                    "tipo": nome_tipo or _limpar(item.get("subTipoproducao")),
                })
        elif "artístic" in tipo or "artistic" in tipo or "cultural" in tipo:
            art.append({
                "titulo": titulo,
                "ano": ano_val,
                "autores": autores,
                "tipo": nome_tipo or _limpar(item.get("subTipoproducao")),
            })
        else:
            # Produção Técnica
            base_tec = {
                "titulo": titulo,
                "ano": ano_val,
                "autores": autores,
                "tipo": nome_tipo or _limpar(item.get("subTipoproducao")),
            }
            if "computador" in sub and "com registro" in sub:
                tec["softwares_com_patente"].append(base_tec)
            elif "computador" in sub or "software" in sub:
                tec["softwares_sem_patente"].append(base_tec)
            elif "trabalhos técnicos" in sub or "trabalhos tecnicos" in sub:
                tec["trabalhos_tecnicos"].append(base_tec)
            elif "produtos tecnológicos" in sub or "produtos tecnologicos" in sub:
                tec["produtos_tecnologicos"].append(base_tec)
            elif "processos" in sub or "técnicas" in sub or "tecnicas" in sub:
                tec["processos_tecnicas"].append(base_tec)
            elif "entrevistas" in sub:
                tec["entrevistas"].append(base_tec)
            else:
                tec["outras_producoes_tecnicas"].append(base_tec)

    return bib, tec, art


def _mapear_patentes(itens: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    saida: dict[str, list[dict[str, Any]]] = {
        "patentes": [],
        "programas_computador": [],
        "desenhos_industriais": [],
    }
    for item in itens:
        titulo = _limpar(item.get("tituloProducao"))
        if not titulo:
            continue
        modalidade = _limpar(item.get("tpoProducao"))
        mod_l = modalidade.lower()
        data_reg = _limpar(item.get("dataRegistro"))
        if len(data_reg) >= 10 and data_reg[4] == "-" and data_reg[7] == "-":
            data_reg = data_reg[:10]
        registro = {
            "titulo": titulo,
            "ano": _ano_int(item.get("anoProducao")),
            "modalidade": modalidade,
            "pais": _limpar(item.get("pais") or (item.get("complementos") or {}).get("pais") or "Brasil"),
            "data_registro": data_reg,
            "codigo_registro": _limpar(item.get("numeroRegistro")),
            "instituicao_depositante": _limpar(item.get("instituicaoDepositante") or item.get("institutoDeRegistro")),
            "autores": _coautores_str(item.get("coautores")),
        }
        if "programa" in mod_l or "software" in mod_l:
            saida["programas_computador"].append(registro)
        elif "desenho" in mod_l:
            saida["desenhos_industriais"].append(registro)
        else:
            saida["patentes"].append(registro)
    return saida


def _modalidade_orientacao(tipo_producao: str, cod_tipo: str) -> str:
    txt = f"{tipo_producao} {cod_tipo}".lower()
    if "pós-doutorado" in txt or "pos-doutorado" in txt or "pos_doutorado" in txt:
        return "pos_doutorado"
    if "doutorado" in txt:
        return "doutorado"
    if "mestrado" in txt:
        return "mestrado"
    if "especializa" in txt or "aperfeiçoamento" in txt or "aperfeicoamento" in txt:
        return "especializacao"
    if "iniciação científica" in txt or "iniciacao cientifica" in txt or "iniciacao_cientifica" in txt:
        return "iniciacao_cientifica"
    if "conclusão de curso" in txt or "conclusao_de_curso" in txt or "graduação" in txt or "graduacao" in txt:
        return "tcc"
    return "outros"


def _mapear_orientacoes(itens: list[dict[str, Any]]) -> tuple[dict[str, dict[str, list[dict[str, Any]]]], int]:
    chaves = ("pos_doutorado", "doutorado", "mestrado", "especializacao", "tcc", "iniciacao_cientifica", "outros")
    saida: dict[str, dict[str, list[dict[str, Any]]]] = {
        "em_andamento": {k: [] for k in chaves},
        "concluidas": {k: [] for k in chaves},
    }
    com_financiador = 0
    for item in itens:
        situacao = "em_andamento" if "andamento" in _limpar(item.get("tipoOrientacao")).lower() else "concluidas"
        tipo_prod = _limpar(item.get("tipoProducao"))
        mod = _modalidade_orientacao(tipo_prod, _limpar(item.get("codTipoProducao")))
        ano_val = _ano_int(item.get("anoProducao"))
        financiador = _limpar(item.get("nomeInstituicaoFomentoTese"))

        registro: dict[str, Any] = {
            "titulo": _limpar(item.get("tituloProducao")),
            "ano_inicio": ano_val,
            "orientando": _limpar(item.get("nomeOrientado")),
            "tipo_trabalho": tipo_prod,
            "instituicao": _limpar(item.get("nomeInstituicaoTese")),
            "curso": _limpar(item.get("curso")),
        }
        if situacao == "concluidas":
            registro["ano_conclusao"] = ano_val
        if financiador:
            registro["financiador"] = financiador
            com_financiador += 1

        saida[situacao][mod].append(registro)
    return saida, com_financiador


def _modalidade_banca(tipo_producao: str) -> str:
    txt = tipo_producao.lower()
    if "qualifica" in txt and "doutor" in txt:
        return "qualificacao_doutorado"
    if "qualifica" in txt and "mestr" in txt:
        return "qualificacao_mestrado"
    if "doutor" in txt:
        return "doutorado"
    if "mestr" in txt:
        return "mestrado"
    if "gradua" in txt:
        return "graduacao"
    return "outras"


def _mapear_bancas(itens: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    saida: dict[str, list[dict[str, Any]]] = {
        "mestrado": [],
        "doutorado": [],
        "qualificacao_doutorado": [],
        "qualificacao_mestrado": [],
        "graduacao": [],
        "outras": [],
    }
    for item in itens:
        tipo_prod = _limpar(item.get("tipoProducao"))
        mod = _modalidade_banca(tipo_prod)
        aluno = _limpar(item.get("nomeOrientado"))
        titulo = _limpar(item.get("tituloProducao"))
        universidade = _limpar(item.get("nomeInstituicaoTese"))
        curso = _limpar(item.get("curso"))
        ano_val = _ano_int(item.get("anoProducao"))
        membros = _coautores_str(item.get("coautores"))

        partes_desc = [p for p in (membros, f"Participação em banca de {aluno}" if aluno else "", titulo, str(ano_val or ""), universidade) if p]
        saida[mod].append({
            "aluno": aluno,
            "titulo_trabalho": titulo,
            "ano": ano_val,
            "curso": curso,
            "universidade": universidade,
            "descricao": ". ".join(partes_desc),
            "tipo": _limpar(item.get("tipoBanca")) or tipo_prod,
        })
    return saida


def _mapear_eventos(itens: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    participacoes: list[dict[str, Any]] = []
    organizacoes: list[dict[str, Any]] = []

    for item in itens:
        tipo_ev_raw = _limpar(item.get("tipoEvento")).lower()
        natureza = _limpar(item.get("tipoProducao"))
        nome_ev = _limpar(item.get("nomeEvento"))
        titulo = _limpar(item.get("tituloProducao"))
        ano_val = _ano_int(item.get("anoProducao"))

        if "organiza" in tipo_ev_raw:
            evento = titulo or nome_ev
            if not evento:
                continue
            organizacoes.append({
                "evento": evento,
                "apresentacao": "",
                "ano": ano_val,
                "natureza": natureza,
                "tipo_evento": natureza,
                "autores": _coautores_str(item.get("coautores")),
                "tipo": "Organização de evento",
            })
        else:
            evento = nome_ev or titulo
            if not evento:
                continue
            apresentacao = titulo if (nome_ev and titulo != nome_ev) else ""
            participacoes.append({
                "evento": evento,
                "apresentacao": apresentacao,
                "ano": ano_val,
                "tipo_evento": natureza,
                "tipo": "Participação em evento",
            })

    return {"participacoes": participacoes, "organizacoes": organizacoes}


def mapear_curriculo(payload: PayloadLattes) -> tuple[dict[str, Any], int]:
    """Converte `PayloadLattes` para o contrato `brutos/lattes/<id>.json`.

    Devolve `(curriculo_dict, total_orientacoes_com_financiador)`.
    """
    info = _mapear_informacoes_pessoais(payload)
    formacao = _mapear_formacao(payload.xmls.get("formacao", ""))
    atuacao, proj_pesq, proj_ext, proj_desenv, linhas = _mapear_atuacoes_projetos_linhas(
        payload.xmls.get("atuacoes", "")
    )
    areas = _mapear_areas(payload.xmls.get("areas-atuacao", ""))
    idiomas = _mapear_idiomas(payload.xmls.get("idiomas", ""))
    premios = _mapear_premios(payload.xmls.get("premios-titulos", ""))
    bib, tec, art = _mapear_producoes(payload.producao)
    patentes = _mapear_patentes(payload.patentes)
    orientacoes, com_fin = _mapear_orientacoes(payload.orientacoes)
    bancas = _mapear_bancas(payload.bancas)
    eventos = _mapear_eventos(payload.eventos)

    total_ori_conc = sum(len(v) for v in orientacoes["concluidas"].values())
    total_ori_and = sum(len(v) for v in orientacoes["em_andamento"].values())

    cv: dict[str, Any] = {
        "informacoes_pessoais": info,
        "formacao_academica": formacao,
        "atuacao_profissional": atuacao,
        "projetos_pesquisa": proj_pesq,
        "projetos_extensao": proj_ext,
        "projetos_desenvolvimento": proj_desenv,
        "areas_de_atuacao": areas,
        "idiomas": idiomas,
        "premios_titulos": premios,
        "linhas_de_pesquisa": linhas,
        "producao_bibliografica": bib,
        "producao_tecnica": tec,
        "patentes_registros": patentes,
        "producao_artistica": art,
        "orientacoes": orientacoes,
        "eventos": eventos,
        "bancas": bancas,
        "estatisticas": {
            "total_artigos_periodicos": len(bib["artigos_periodicos"]),
            "total_livros": len(bib["livros_publicados"]),
            "total_capitulos": len(bib["capitulos_livros"]),
            "total_trabalhos_congressos": len(bib["trabalhos_completos_congressos"]),
            "total_projetos_pesquisa": len(proj_pesq),
            "total_projetos_extensao": len(proj_ext),
            "total_projetos_desenvolvimento": len(proj_desenv),
            "total_orientacoes_concluidas": total_ori_conc,
            "total_orientacoes_andamento": total_ori_and,
        },
    }
    return cv, com_fin
