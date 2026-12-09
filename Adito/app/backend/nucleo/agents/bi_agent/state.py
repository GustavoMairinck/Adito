from typing import Any, TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    user_input: str
    tenant_id: str
    contexto_id: str
    allowed_views: list[str]
    messages: Annotated[Sequence[BaseMessage], operator.add]
    system_prompt: str
    full_system_prompt: str
    extra_system_prompt: str
    retrieved_schema: str
    exemplos_modo: str
    selected_views: list[str]
    context_expanded: bool
    # pergunta como o usuário escreveu (user_input é a instrução resolvida pelo orquestrador)
    pergunta_original: str
    # SQL da resposta anterior da conversa (vazio na primeira pergunta)
    sql_anterior: str
    # valores reais do banco achados na pergunta (nodes/value_resolver.py)
    valores_reais: list[dict[str, Any]]
    # papéis de pessoa detectados via semantic_dictionary.json (nodes/value_resolver.py)
    papeis_reais: list[dict[str, Any]]
    # pessoas resolvidas localmente via local_search_columns → id_pessoa (nodes/value_resolver.py)
    pessoas_reais: list[dict[str, Any]]
    # SQL generation
    generated_sql: str
    field_formats: dict[str, str]
    validation_result: dict
    correction_attempts: int
    heuristics_checked: bool
    final_response: str

BiAgentState = AgentState