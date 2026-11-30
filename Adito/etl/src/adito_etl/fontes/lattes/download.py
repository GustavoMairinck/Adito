"""Download dos currículos Lattes via API pública do CNPq (`httpx`) e gravação em JSON filtrado.

Substitui o antigo fluxo baseado em `scriptLattes`/Playwright (quebrado após a
migração do portal Lattes para a SPA `busca-cv-lattes.cnpq.br` em 27/11/2026):
- lê a lista de pesquisadores em `etl/entradas/lattes.csv` (`nome,lattes_id`, fora do git);
- consulta a API pública oficial (`api_cnpq.ClienteLattesAPI`) por ID de 16 dígitos
  com retry/backoff exponencial e concorrência controlada (`--workers`);
- mapeia JSON + XML para o contrato de `brutos/lattes/<id16>.json` (`mapeador.mapear_curriculo`),
  filtra por `colunas.py` (`converter.filtrar_curriculo`), sanitiza PII (`pii.sanitizar`) e
  grava de forma atômica (`comum.gravar_json`) sem gravar XMLs/payloads brutos em disco;
- falhas em currículos individuais ficam registradas em `exe.falha(...)` sem travar os demais
  e sem apagar eventual arquivo anterior em `brutos/lattes/<id16>.json`.
"""

from __future__ import annotations

import csv
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import httpx

from ... import pii
from ...comum import Execucao, base_dir, brutos_dir, gravar_json
from .api_cnpq import ClienteLattesAPI
from .converter import LATTES_ID, filtrar_curriculo
from .mapeador import mapear_curriculo

Log = Callable[[str], None]


def lista_padrao() -> Path:
    return base_dir() / "entradas" / "lattes.csv"


def ler_lista(path: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Lê `nome,lattes_id`. Devolve (válidos sem repetição, linhas inválidas)."""
    validos: list[tuple[str, str]] = []
    invalidos: list[str] = []
    vistos: set[str] = set()
    with path.open(encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            nome = (linha.get("nome") or "").strip()
            ident = (linha.get("lattes_id") or "").strip()
            if not LATTES_ID.fullmatch(ident) or not nome:
                invalidos.append(f"{nome or '?'},{ident or '?'}")
                continue
            if ident not in vistos:
                vistos.add(ident)
                validos.append((nome, ident))
    return validos, invalidos


def _processar_curriculo(
    ident: str,
    cliente: ClienteLattesAPI,
    destino: Path,
) -> tuple[set[str], int, int]:
    """Baixa, mapeia, filtra, sanitiza e grava um currículo de forma atômica."""
    payload = cliente.buscar_curriculo(ident)
    cv, com_fin = mapear_curriculo(payload)
    filtrado, descartados = filtrar_curriculo(cv)
    filtrado, mascarados = pii.sanitizar(filtrado)
    gravar_json(destino / f"{ident}.json", filtrado)
    return descartados, mascarados, com_fin


def extrair_lattes(
    lista: Path | None = None,
    *,
    workers: int = 3,
    max_cv: int | None = None,
    log: Log = print,
    transport: httpx.BaseTransport | None = None,
    dormir: Callable[[float], None] = time.sleep,
) -> Execucao:
    """Baixa os currículos da lista via API pública do CNPq e grava JSON filtrado em `brutos/lattes/`."""
    exe = Execucao("lattes", "download")
    destino = brutos_dir("lattes")
    try:
        validos, invalidos = ler_lista(lista or lista_padrao())
        for linha in invalidos:
            exe.aviso(f"linha ignorada (id Lattes sem 16 dígitos ou sem nome): {linha}")
        if max_cv is not None:
            validos = validos[:max_cv]
        exe.conta("curriculos_listados", len(validos))
        if not validos:
            raise RuntimeError("nenhum currículo válido na lista")

        ids = [ident for _, ident in validos]
        total = len(ids)
        avisados: set[str] = set()
        gravados = 0

        with ClienteLattesAPI(transport=transport, dormir=dormir) as cliente:
            max_workers = max(1, min(workers, total))
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futuros = {pool.submit(_processar_curriculo, ident, cliente, destino): ident for ident in ids}
                for n, fut in enumerate(as_completed(futuros), 1):
                    ident = futuros[fut]
                    try:
                        descartados, mascarados, com_fin = fut.result()
                    except Exception as e:
                        exe.falha(f"lattes:{ident}", e)
                        log(f"Lattes: falha em {ident}: {e}")
                    else:
                        gravados += 1
                        exe.conta("curriculos")
                        if mascarados:
                            exe.conta("valores_mascarados", mascarados)
                        if com_fin:
                            exe.conta("orientacoes_com_financiador", com_fin)
                        for d in sorted(descartados - avisados):
                            exe.aviso(f"campo descartado (fora da lista de permitidas): {d}")
                        avisados |= descartados
                    if n % 10 == 0 or n == total:
                        log(f"Lattes: {n}/{total} currículos processados ({gravados} gravados)")

        if gravados == 0:
            raise RuntimeError("nenhum currículo baixado")
    except Exception as e:
        exe.falha("download", e)
        raise
    finally:
        exe.finalizar()
    return exe
