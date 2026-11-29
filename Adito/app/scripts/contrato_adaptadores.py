"""Adaptador do teste de contrato: chama o núcleo local direto pelo despacho de métodos."""
from __future__ import annotations

import json


class _MotorFalso:
    """Faz o papel do fastembed: o mesmo texto sempre dá o mesmo vetor."""

    def __init__(self, dim: int):
        self.dim = dim

    def embed(self, textos):
        import hashlib

        import numpy as np

        for texto in textos:
            semente = int.from_bytes(hashlib.sha256(texto.encode()).digest()[:8], "little")
            yield np.random.default_rng(semente).standard_normal(self.dim).astype(np.float32)


class Rpc:
    """Núcleo local (rpc/), chamado direto pelo despacho, sem o processo e o stdin/stdout."""

    def __init__(self):
        from analytics_index import modelo_local
        from rpc.server import startup

        startup()
        # Embedder local falso (determinístico, 384 dimensões): o teste não baixa nem carrega o modelo.
        modelo_local._embedder = modelo_local.EmbedderLocal(criar=lambda modelo: _MotorFalso(modelo.dim))

    async def call(self, method, params):
        from rpc.errors import ApiError
        from rpc.jsonio import dumps
        from rpc.registry import dispatch

        try:
            result = await dispatch(method, dict(params))
        except ApiError as exc:
            return exc.status, json.loads(dumps(exc.data))
        return 200, json.loads(dumps(result))

    async def stream(self, method, params, get_graph):
        import rpc.chat
        from rpc.errors import ApiError
        from rpc.jsonio import dumps
        from rpc.registry import dispatch

        rpc.chat.get_graph = get_graph
        events = []

        async def emit(event, data):
            events.append({"event": event, "data": json.loads(dumps(data))})

        try:
            await dispatch(method, dict(params), emit)
        except ApiError as exc:
            return exc.status, [{"event": "http", "data": exc.data}]
        return 200, events


def adaptador(nome: str):
    # A referência foi gravada com o servidor Django (adaptador "atual"), antes de ele ser removido.
    if nome == "rpc":
        return Rpc()
    raise SystemExit(f"Implementação desconhecida: {nome}")
