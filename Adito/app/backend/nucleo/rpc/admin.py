"""Administração: carga dos contextos, status, auditoria de SQL e treino do RAG."""
import logging
import os
import time

from analytics_index.modelo_local import estado as estado_modelo
from analytics_index.valores import indice_valores
from core import db
from core.contexts import (
    ORIGEM_MANUAL,
    context_folders,
    index_contexto,
    load_context_dir,
    _slug_da_pasta as slug_da_pasta,
    validate_contexto,
)
from core.datastore import REPO_APP_DIR, app_db_path, connect_dados, dados_db_path, data_dir
from core.db import api_dt, to_db_id
from core.records import Contexto, KnowledgeItem, QueryExecution, User
from core.rich_logging import log_error, log_success

from .core_methods import llm_configured
from .errors import bad_request, forbidden, not_found
from .params import Choice, Str, Uuid, validate
from .registry import rpc
from .session import current

logger = logging.getLogger(__name__)
SEM_PERMISSAO = "You do not have permission to perform this action."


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


@rpc("admin.system_status")
def system_status(params):
    """Estado dos bancos locais e do RAG."""
    services = [
        _service("app.db", str(app_db_path()), lambda: db.execute("SELECT 1")),
        _service("dados.db", str(dados_db_path()), _check_dados),
    ]

    uptime_seconds = 0.0
    try:
        with open("/proc/uptime", encoding="utf-8") as f:
            uptime_seconds = float(f.readline().split()[0])
    except Exception:
        pass
    days = int(uptime_seconds // 86400)
    hours = int((uptime_seconds % 86400) // 3600)
    minutes = int((uptime_seconds % 3600) // 60)
    uptime_str = f"{days}d {hours}h {minutes}m" if days > 0 else f"{hours}h {minutes}m"

    counts = {"ddl": 0, "doc": 0, "query_example": 0}
    vector_count, last_training = 0, None
    try:
        for item_type, total in db.execute(
            "SELECT item_type, COUNT(*) FROM knowledge_knowledgeitem GROUP BY item_type"
        ):
            counts[item_type] = total
        vector_count = len(indice_valores())
        # Texto como está no app.db (o front só exibe).
        last_training = db.execute("SELECT MAX(created_at) FROM knowledge_knowledgeitem").fetchone()[0]
    except Exception as exc:
        logger.warning("Erro ao buscar stats do knowledge: %s", exc)

    return {
        "services": services,
        "systemStats": {
            "version": os.environ.get("APP_VERSION", "0.1.0"),
            "uptime": uptime_str,
            "vectorRows": vector_count,
            "trainedDdl": counts["ddl"],
            "trainedDoc": counts["doc"],
            "trainedExamples": counts["query_example"],
            "lastTraining": last_training,
        },
        "embeddings": busca_semantica(),
    }


def busca_semantica() -> dict:
    """Modelo local e vetores do dados.db, como o painel admin mostra."""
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


@rpc("admin.bootstrap")
def bootstrap(params):
    """Recarrega e valida os contextos e refaz a Base de conhecimento (sem API: nada de embeddings aqui)."""
    user, tenant = current()
    if not user.is_staff:
        raise forbidden("Apenas administradores podem preparar os dados.")

    # As mesmas pastas da abertura do app: as do app mais as da pasta de dados. Antes, se a pasta
    # de dados tivesse algum contexto, só ela era lida e os contextos do app ficavam de fora.
    folders = context_folders()
    if not folders:
        raise bad_request({"detail": (
            f"Nenhum contexto encontrado em {REPO_APP_DIR / 'contexts'} nem em {data_dir() / 'contexts'}."
        )})

    loaded = []
    for folder in folders:
        try:
            contexto, examples, errors = load_context_dir(folder, tenant)
        except Exception as exc:
            log_error("data_bootstrap", f"Falha ao carregar {folder.name}: {exc}")
            loaded.append({"pasta": folder.name, "ativo": False, "erros": [str(exc)]})
            continue
        item = {"pasta": folder.name, "slug": contexto.slug, "nome": contexto.name, "ativo": contexto.is_active, "erros": errors}
        if contexto.is_active and not errors:
            try:
                summary = index_contexto(contexto, examples)
                item.update(indexado=True, rag_itens=summary["knowledge_items"], valores=_valores_do_contexto(contexto))
            except Exception as exc:
                log_error("data_bootstrap", f"Falha ao indexar {contexto.slug}: {exc}")
                item.update(indexado=False, erros=[f"Indexação falhou: {exc}"])
        else:
            item["indexado"] = False
        loaded.append(item)

    log_success("data_bootstrap", f"{sum(c['ativo'] for c in loaded)}/{len(loaded)} contexto(s) válidos")
    if any(c["ativo"] for c in loaded):
        _completar_vetores_locais()
    return {"status": "success", "chave_configurada": llm_configured(), "contextos": loaded}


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


# ── Base de conhecimento (RAG) ──────────────────────────────────────────────
# Cada contexto gera, pelo `index_contexto`, um item DDL (as views), um doc (o rules.md) e um
# exemplo SQL por item do examples.json. O admin pode pôr itens à mão (`metadata.source` =
# ORIGEM_MANUAL), que o reindex do contexto mantém. Item sem contexto vale para todos.

TYPE_TO_ITEM_TYPE = {"ddl": "ddl", "sql": "query_example", "documentation": "doc"}
TRAINING = {
    "type": Choice(required=True, choices=("ddl", "sql", "documentation")),
    "question": Str(),
    "content": Str(required=True, allow_blank=False),
    "contexto": Uuid(allow_null=True),
}
TRAINING_ID = {"id": Uuid(required=True)}
RETRAIN = {"contexto": Uuid(allow_null=True)}


def _contexto_do_tenant(tenant, contexto_id) -> Contexto:
    ctx = Contexto.first("tenant_id = ? AND id = ?", [to_db_id(tenant.id), to_db_id(contexto_id)])
    if ctx is None:
        raise bad_request({"contexto": ["Contexto não encontrado."]})
    return ctx


def _nome_gerado(item: KnowledgeItem, ctx: Contexto | None) -> str:
    """Nome dos itens que o reindex gera, que não guardam um no metadata."""
    sufixo = f" — {ctx.name}" if ctx else ""
    if item.item_type == "ddl":
        return f"Esquema das views{sufixo}"
    if item.item_type == "doc":
        return f"Regras do contexto{sufixo}"
    return item.content[:60]


def training_json(item: KnowledgeItem, ctx: Contexto | None = None) -> dict:
    meta = item.metadata or {}
    public_type = {"query_example": "sql", "doc": "documentation"}.get(item.item_type, item.item_type)
    if item.item_type == "query_example":
        content = meta.get("sql") or item.content.removeprefix("Q: ").split("\nSQL: ", 1)[-1]
    else:
        content = item.content
    manual = meta.get("source") == ORIGEM_MANUAL or item.contexto_id is None
    return {
        "id": item.id,
        "type": public_type,
        "name": meta.get("name") or meta.get("question") or (item.content[:60] if manual else _nome_gerado(item, ctx)),
        "question": meta.get("question", ""),
        "content": content,
        "metadata": meta,
        # Sem contexto, o item entra na busca de todos os contextos.
        "contexto": item.contexto_id,
        "contexto_slug": ctx.slug if ctx else None,
        "contexto_nome": ctx.name if ctx else None,
        "origem": "manual" if manual else "contexto",
        "created_at": api_dt(item.created_at),
        "updated_at": api_dt(item.updated_at),
    }


@rpc("admin.trainings.list")
def trainings_list(params):
    """Itens do RAG do tenant (todos os contextos), do mais novo para o mais antigo."""
    _, tenant = _staff()
    if tenant is None:
        return []
    tid = to_db_id(tenant.id)
    contextos = {c.id: c for c in Contexto.select("tenant_id = ?", [tid])}
    items = KnowledgeItem.select("tenant_id = ?", [tid], order="created_at DESC, rowid DESC")
    return [training_json(item, contextos.get(item.contexto_id)) for item in items]


@rpc("admin.trainings.create")
def trainings_create(params):
    _, tenant = _staff()
    if tenant is None:
        raise bad_request({"message": "Usuário sem tenant."})
    data = validate(TRAINING, params)
    if data["type"] == "sql" and not data.get("question"):
        raise bad_request({"question": ["Pergunta é obrigatória para training SQL."]})
    ctx = _contexto_do_tenant(tenant, data["contexto"]) if data.get("contexto") else None
    item_type = TYPE_TO_ITEM_TYPE[data["type"]]
    question = data.get("question", "")
    raw_content = data["content"]
    content = f"Q: {question}\nSQL: {raw_content}" if item_type == "query_example" else raw_content
    metadata = {
        "name": question[:60] if item_type == "query_example" else raw_content[:60],
        "source": ORIGEM_MANUAL,
    }
    if item_type == "query_example":
        metadata.update({"question": question, "sql": raw_content})

    item = KnowledgeItem(
        tenant_id=tenant.id, contexto_id=ctx.id if ctx else None,
        item_type=item_type, content=content, metadata=metadata,
    )
    return training_json(item.insert(), ctx)


@rpc("admin.trainings.delete")
def trainings_delete(params):
    """Apaga um item do RAG. Um item gerado pelos arquivos volta no próximo reindex do contexto."""
    _, tenant = _staff()
    data = validate(TRAINING_ID, params)
    if tenant is None:
        raise not_found("KnowledgeItem")
    args = [to_db_id(data["id"]), to_db_id(tenant.id)]
    if not KnowledgeItem.count("id = ? AND tenant_id = ?", args):
        raise not_found("KnowledgeItem")
    db.execute("DELETE FROM knowledge_knowledgeitem WHERE id = ? AND tenant_id = ?", args)
    return {"id": data["id"], "deleted": True}


@rpc("admin.trainings.retrain")
def trainings_retrain(params):
    """Refaz a Base de conhecimento a partir dos arquivos de um contexto (ou de todos os ativos), mantendo os manuais."""
    _, tenant = _staff()
    if tenant is None:
        raise bad_request({"message": "Usuário sem tenant."})
    data = validate(RETRAIN, params)
    tid = to_db_id(tenant.id)
    if data.get("contexto"):
        alvos = [_contexto_do_tenant(tenant, data["contexto"])]
    else:
        alvos = Contexto.select("tenant_id = ? AND is_active = 1", [tid], order="name")
    pastas = {}
    for folder in context_folders():
        pastas.setdefault(slug_da_pasta(folder), folder)

    out = []
    for ctx in alvos:
        item = {"contexto": ctx.id, "slug": ctx.slug, "nome": ctx.name, "indexado": False, "erros": []}
        folder = pastas.get(ctx.slug)
        if folder is None:
            item["erros"] = [f"Pasta do contexto '{ctx.slug}' não encontrada."]
            out.append(item)
            continue
        try:
            ctx, examples, errors = load_context_dir(folder, tenant)
            if not ctx.is_active or errors:
                item["erros"] = errors or ["Contexto inativo."]
            else:
                summary = index_contexto(ctx, examples)
                item.update(indexado=True, rag_itens=summary["knowledge_items"])
        except Exception as exc:
            log_error("trainings_retrain", f"Falha ao reindexar {ctx.slug}: {exc}")
            item["erros"] = [f"Indexação falhou: {exc}"]
        item["manuais_mantidos"] = KnowledgeItem.count(
            "contexto_id = ? AND COALESCE(json_extract(metadata, '$.source'), '') = ?",
            [to_db_id(ctx.id), ORIGEM_MANUAL],
        )
        out.append(item)
    log_success("trainings_retrain", f"{sum(c['indexado'] for c in out)}/{len(out)} contexto(s) reindexados")
    return {"contextos": out}
