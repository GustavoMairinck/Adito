"""Cliente HTTP para a API pública do portal Lattes (busca-cv-lattes-api.cnpq.br).

Acessa exclusivamente os endpoints públicos de leitura por ID Lattes de 16
dígitos (sem busca textual e sem reCAPTCHA):
- `GET /{id16}/estrutura` -> metadados gerais, resumo, bolsa e data de atualização
- `GET /{id16}/secoes/has-content` -> presença por seção (evita chamadas desnecessárias)
- `GET /{id16}/{producao,orientacoes,bancas,eventos,patentes}` -> listas JSON
- `GET /{id16}/secao.xml?secao=<slug>` -> XML canônico de formação, atuações/projetos,
  áreas de atuação, idiomas, prêmios/títulos e endereço profissional

Erros transitórios (timeout, erro de rede, HTTP 429 e 5xx) são retentados com
backoff exponencial respeitando `Retry-After`. Erros definitivos (como 404 ou
payload vazio) levantam `CurriculoIndisponivel` sem retentar.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import httpx

DEFAULT_API_URL = "https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv"
DEFAULT_TIMEOUT_S = 30.0
DEFAULT_TENTATIVAS = 3
DEFAULT_ESPERA_S = 2.0
USER_AGENT = "adito-etl/0.1 (extrator-lattes; httpx)"

STATUS_RETENTAVEIS = frozenset({429, 500, 502, 503, 504})

# Mapeia (chave em has-content -> endpoint JSON)
ENDPOINTS_JSON: tuple[tuple[str, str], ...] = (
    ("producoes", "producao"),
    ("orientacoes", "orientacoes"),
    ("bancas", "bancas"),
    ("eventos", "eventos"),
    ("patentes", "patentes"),
)

# Slugs consultados em /secao.xml?secao=<slug> (chave idêntica em has-content)
SECOES_XML: tuple[str, ...] = (
    "formacao",
    "atuacoes",
    "areas-atuacao",
    "idiomas",
    "premios-titulos",
    "enderecos",
)


class CurriculoIndisponivel(RuntimeError):
    """Currículo ausente (404/204) ou payload estrutural inválido na API do CNPq."""


@dataclass
class PayloadLattes:
    """Conjunto de respostas JSON e XML coletadas para um único ID Lattes."""

    id_lattes: str
    cvdoc: dict[str, Any]
    producao: list[dict[str, Any]] = field(default_factory=list)
    orientacoes: list[dict[str, Any]] = field(default_factory=list)
    bancas: list[dict[str, Any]] = field(default_factory=list)
    eventos: list[dict[str, Any]] = field(default_factory=list)
    patentes: list[dict[str, Any]] = field(default_factory=list)
    xmls: dict[str, str] = field(default_factory=dict)


def _float_env(nome: str, padrao: float) -> float:
    bruto = os.getenv(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        return float(bruto)
    except ValueError:
        return padrao


def _int_env(nome: str, padrao: int) -> int:
    bruto = os.getenv(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        return max(1, int(bruto))
    except ValueError:
        return padrao


def _atraso_retry(resp: httpx.Response | None, tentativa: int, espera_base: float) -> float:
    """Calcula espera antes da próxima tentativa respeitando `Retry-After` numérico."""
    if resp is not None:
        header = resp.headers.get("Retry-After")
        if header:
            try:
                valor = float(header.strip())
                if valor >= 0:
                    return min(valor, 60.0)
            except ValueError:
                pass
    return espera_base * (2 ** (tentativa - 1))


class ClienteLattesAPI:
    """Cliente síncrono em `httpx` para baixar um currículo completo da API do CNPq."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        timeout_s: float | None = None,
        tentativas: int | None = None,
        espera_s: float | None = None,
        transport: httpx.BaseTransport | None = None,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = (base_url or os.getenv("LATTES_API_URL") or DEFAULT_API_URL).rstrip("/")
        self.timeout_s = timeout_s if timeout_s is not None else _float_env("LATTES_TIMEOUT_S", DEFAULT_TIMEOUT_S)
        self.tentativas = max(1, tentativas if tentativas is not None else _int_env("LATTES_TENTATIVAS", DEFAULT_TENTATIVAS))
        self.espera_s = espera_s if espera_s is not None else _float_env("LATTES_ESPERA_S", DEFAULT_ESPERA_S)
        self._dormir = dormir
        self._client = httpx.Client(
            timeout=self.timeout_s,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            follow_redirects=True,
            transport=transport,
        )

    def __enter__(self) -> ClienteLattesAPI:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _get(
        self,
        url: str,
        *,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        ultimo_erro: Exception | None = None
        for tentativa in range(1, self.tentativas + 1):
            try:
                resp = self._client.get(url, params=params, headers=headers)
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as exc:
                ultimo_erro = exc
                if tentativa >= self.tentativas:
                    raise
                self._dormir(_atraso_retry(None, tentativa, self.espera_s))
                continue

            if resp.status_code in STATUS_RETENTAVEIS:
                if tentativa >= self.tentativas:
                    resp.raise_for_status()
                self._dormir(_atraso_retry(resp, tentativa, self.espera_s))
                continue

            return resp
        assert ultimo_erro is not None
        raise ultimo_erro

    def _get_json_opcional(self, url: str) -> Any:
        resp = self._get(url)
        if resp.status_code in (204, 404) or not resp.content.strip():
            return None
        resp.raise_for_status()
        return resp.json()

    def _get_xml_opcional(self, url: str, secao: str) -> str:
        resp = self._get(url, params={"secao": secao}, headers={"Accept": "application/xml"})
        if resp.status_code in (204, 404) or not resp.text.strip():
            return ""
        resp.raise_for_status()
        return resp.text

    def buscar_curriculo(self, id_lattes: str) -> PayloadLattes:
        """Coleta estrutura, seções JSON e XML canônico de um currículo pelo ID de 16 dígitos."""
        base = f"{self.base_url}/{id_lattes}"

        resp_est = self._get(f"{base}/estrutura")
        if resp_est.status_code in (204, 404) or not resp_est.content.strip():
            raise CurriculoIndisponivel(f"currículo {id_lattes} indisponível (HTTP {resp_est.status_code})")
        resp_est.raise_for_status()

        try:
            est = resp_est.json()
            cvdoc_bruto = est.get("cvdoc") if isinstance(est, dict) else None
            if isinstance(cvdoc_bruto, str):
                cvdoc = json.loads(cvdoc_bruto)
            elif isinstance(cvdoc_bruto, dict):
                cvdoc = cvdoc_bruto
            else:
                raise ValueError("campo cvdoc ausente ou inválido")
        except Exception as exc:
            raise CurriculoIndisponivel(f"payload /estrutura inválido para {id_lattes}: {exc}") from exc

        if not isinstance(cvdoc, dict):
            raise CurriculoIndisponivel(f"cvdoc não é um objeto JSON para {id_lattes}")

        presence: dict[str, bool] | None = None
        try:
            hc = self._get_json_opcional(f"{base}/secoes/has-content")
            if isinstance(hc, dict) and isinstance(hc.get("presence"), dict):
                presence = {str(k): bool(v) for k, v in hc["presence"].items()}
        except httpx.HTTPError:
            # Se /secoes/has-content falhar, consulta as demais seções normalmente.
            presence = None

        def tem(chave: str) -> bool:
            return True if presence is None else presence.get(chave, True)

        payload = PayloadLattes(id_lattes=id_lattes, cvdoc=cvdoc)

        for chave_hc, endpoint in ENDPOINTS_JSON:
            if not tem(chave_hc):
                continue
            dados = self._get_json_opcional(f"{base}/{endpoint}")
            if isinstance(dados, list):
                setattr(payload, endpoint, [item for item in dados if isinstance(item, dict)])

        for secao in SECOES_XML:
            if not tem(secao):
                continue
            xml_txt = self._get_xml_opcional(f"{base}/secao.xml", secao)
            if xml_txt:
                payload.xmls[secao] = xml_txt

        return payload
