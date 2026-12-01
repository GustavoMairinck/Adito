"""Configurações do núcleo: carga dos contextos, status do sistema e auditoria de SQL."""
import asyncio
import json
import os
import threading
import time

from analytics_index.modelo_local import estado as estado_modelo
from analytics_index.valores import indice_valores
from core import db
from core.contexts import (
    IndexacaoCancelada,
    checar_cancelamento,
    context_folders,
    index_contexto,
    load_context_dir,
    validate_contexto,
)
from core.datastore import REPO_APP_DIR, app_db_path, connect_dados, dados_db_path, data_dir
from core.db import api_dt, to_db_id
from core.records import Contexto, QueryExecution, User
from core.rich_logging import log_error, log_info, log_success

from .core_methods import llm_configured
from .errors import ApiError, bad_request, forbidden
from .registry import rpc
from .session import current

SEM_PERMISSAO = "You do not have permission to perform this action."
_bootstrap_lock = threading.Lock()


def _staff():
    user, tenant = current()
    if not user.is_staff:
        raise forbidden(SEM_PERMISSAO)
    return user, tenant


@rpc("admin.query_executions")
def query_executions(params):
    """Execuções de SQL gerado pela IA, para auditoria. `is_valid` filtra; `limit` até 200 (padrão 50)."""
    _, tenant = _staff()
    if tenant is None:
        raise bad_request({"message": "Usuário sem tenant."})
    where, values = "tenant_id = ?", [to_db_id(tenant.id)]
    is_valid = params.get("is_valid")
    if is_valid is not None:
        where += " AND is_valid = ?"
        values.append(int(str(is_valid).lower() == "true"))
    try:
        limit = min(int(params.get("limit", 50)), 200)
    except (TypeError, ValueError):
        limit = 50
    rows = QueryExecution.select(where, values, order="created_at DESC, rowid DESC", limit=limit)
    usernames = {u.id: u.username for u in User.select()}
    return [
        {
            "id": q.id,
            "user": usernames.get(q.user_id),
            "question_original": q.question_original,
            "generated_sql": q.generated_sql,
            "is_valid": q.is_valid,
            "error_message": q.error_message,
            "execution_time_ms": q.execution_time_ms,
            "created_at": api_dt(q.created_at),
            "tenant": q.tenant_id,
            "contexto": q.contexto_id,
            "message": q.message_id,
        }
        for q in rows
    ]


def _service(name: str, url: str, check) -> dict:
    t0 = time.monotonic()
    try:
        check()
        return {"name": name, "status": "online", "latency_ms": round((time.monotonic() - t0) * 1000), "url": url}
    except Exception as exc:
        return {"name": name, "status": "offline", "latency_ms": None, "url": url, "error": str(exc)[:120]}


def _check_dados():
    with connect_dados() as conn:
        conn.execute("SELECT 1")


def _app_version() -> str:
    env_version = (os.environ.get("APP_VERSION") or "").strip()
    if env_version:
        return env_version
    try:
        conf = json.loads((REPO_APP_DIR / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))
        version = str(conf.get("version") or "").strip()
        if version:
            return version
    except Exception:
        pass
    return "desconhecida"


def busca_semantica() -> dict:
    """Modelo local e vetores do dados.db, exibidos na aba Sistema de Configurações."""
    indice = indice_valores()
    modelo = estado_modelo()
    return {
        "modelo": modelo["modelo"],
        "modelo_pronto": modelo["pronto"],
        "modelo_erro": modelo["erro"],
        "valores_disponiveis": indice.disponivel,
        "valores": len(indice),
        "motivo": indice.motivo,
    }


@rpc("admin.system_status")
def system_status(params):
    """Estado dos bancos locais, versão do sistema e busca semântica local."""
    services = [
        _service("app.db", str(app_db_path()), lambda: db.execute("SELECT 1")),
        _service("dados.db", str(dados_db_path()), _check_dados),
    ]
    return {
        "services": services,
        "systemStats": {
            "version": _app_version(),
        },
        "embeddings": busca_semantica(),
    }


def _bootstrap_sync(params, cancel_event: threading.Event):
    user, tenant = current()
    if not user.is_staff:
        raise forbidden("Apenas administradores podem preparar os dados.")

    if not _bootstrap_lock.acquire(blocking=False):
        raise ApiError(409, {
            "detail": (
                "Já existe uma carga ou encerramento de indexação em andamento. "
                "Aguarde alguns instantes e tente novamente."
            )
        })
    try:
        # As mesmas pastas da abertura do app: as do app mais as da pasta de dados. Antes, se a pasta
        # de dados tivesse algum contexto, só ela era lida e os contextos do app ficavam de fora.
        folders = context_folders()
        if not folders:
            raise bad_request({"detail": (
                f"Nenhum contexto encontrado em {REPO_APP_DIR / 'contexts'} nem em {data_dir() / 'contexts'}."
            )})

        loaded = []
        for folder in folders:
            checar_cancelamento(cancel_event)
            try:
                contexto, examples, errors = load_context_dir(folder, tenant)
            except IndexacaoCancelada:
                raise
            except Exception as exc:
                log_error("data_bootstrap", f"Falha ao carregar {folder.name}: {exc}")
                loaded.append({"pasta": folder.name, "ativo": False, "erros": [str(exc)]})
                continue
            item = {"pasta": folder.name, "slug": contexto.slug, "nome": contexto.name, "ativo": contexto.is_active, "erros": errors}
            if contexto.is_active and not errors:
                checar_cancelamento(cancel_event)
                try:
                    summary = index_contexto(contexto, examples, cancel_event=cancel_event)
                    item.update(indexado=True, rag_itens=summary["knowledge_items"], valores=_valores_do_contexto(contexto))
                except IndexacaoCancelada:
                    raise
                except Exception as exc:
                    log_error("data_bootstrap", f"Falha ao indexar {contexto.slug}: {exc}")
                    item.update(indexado=False, erros=[f"Indexação falhou: {exc}"])
            else:
                item["indexado"] = False
            loaded.append(item)

        checar_cancelamento(cancel_event)
        log_success("data_bootstrap", f"{sum(c['ativo'] for c in loaded)}/{len(loaded)} contexto(s) válidos")
        if any(c["ativo"] for c in loaded):
            _completar_vetores_locais()
        return {"status": "success", "chave_configurada": llm_configured(), "contextos": loaded}
    finally:
        _bootstrap_lock.release()


@rpc("admin.bootstrap")
async def bootstrap(params):
    """Recarrega e valida os contextos e refaz a Base de conhecimento local (cancelável via $cancel)."""
    cancel_event = threading.Event()
    try:
        return await asyncio.to_thread(_bootstrap_sync, params, cancel_event)
    except asyncio.CancelledError:
        cancel_event.set()
        log_info("data_bootstrap", "Carga e indexação de contextos cancelada pelo usuário.")
        raise
    except IndexacaoCancelada:
        cancel_event.set()
        log_info("data_bootstrap", "Carga e indexação de contextos cancelada pelo usuário.")
        raise asyncio.CancelledError()


def _completar_vetores_locais() -> None:
    """Contexto ativado agora: embeda em segundo plano os valores dele que o dados.db não trouxe."""
    from analytics_index.modelo_local import get_embedder_local
    from analytics_index.vetores import atualizar_em_segundo_plano

    atualizar_em_segundo_plano(get_embedder_local())


def _valores_do_contexto(ctx: Contexto) -> int:
    """Valores com vetor pronto (vindos no dados.db) nas views do contexto."""
    indice = indice_valores()
    if not indice.disponivel or not len(indice):
        return 0
    return int(sum(1 for view in indice.views if view in set(ctx.view_names())))


@rpc("admin.contextos")
def contextos(params):
    """Situação de cada contexto no app.db: ativo, tabelas, RAG, valores indexados e erros atuais."""
    user, tenant = _staff()
    if tenant is None:
        return []
    tid = to_db_id(tenant.id)
    out = []
    for ctx in Contexto.select("tenant_id = ?", [tid], order="name"):
        cid = to_db_id(ctx.id)
        try:
            erros = validate_contexto(ctx)
        except FileNotFoundError:
            erros = ["dados.db não encontrado."]
        except Exception as exc:  # o painel mostra o problema em vez de quebrar
            erros = [str(exc)]
        out.append({
            "id": ctx.id,
            "slug": ctx.slug,
            "nome": ctx.name,
            "descricao": ctx.description,
            "ativo": ctx.is_active,
            "tabelas": [view["name"] for view in ctx.views],
            "rag_itens": db.execute("SELECT COUNT(*) FROM knowledge_knowledgeitem WHERE contexto_id = ?", [cid]).fetchone()[0],
            "valores": _valores_do_contexto(ctx),
            "atualizado_em": api_dt(ctx.updated_at),
            "erros": erros,
        })
    return out
