# User Story: [US-BI-04] Busca local de pessoas (`local_search_columns` → `id_pessoa` unificado) com detecção de homônimos

**Epic:** EPIC-22 — Acurácia de SQL, Arquitetura Semântica por Fato e Qualidade de Respostas do Adito  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta *(Etapa 3 / Vertical Slice 4)*  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Backlog  
**Behavior Change Esperado:** YES  

---

## Historia

**Como** usuária do Adito  
**Eu quero** que nomes de pessoas citados na pergunta sejam resolvidos localmente no SQLite para o `id_pessoa` unificado (com tolerância a acentos, sobrenomes parciais e erros de grafia) e que homônimos sejam explicitamente detectados  
**Para que** consultas sobre qualquer pessoa retornem 100% do histórico real sem falhar por variação de grafia e sem misturar silenciosamente pessoas diferentes com nomes parecidos.

### Contexto Adicional

- **Contexto real verificado no `dados.db`:** hoje `local_search_columns` existe em `views.json`, mas não é consumido pelo `value_resolver.py`. Sem isso, perguntas como `"Tozato"` (em vez de `"Tozatto"`) falham e `"Paulo Sérgio"` mistura `id_pessoa = 7672` (*Paulo Sergio dos Santos Junior*) com `id_pessoa = 7673` (*Paulo Sergio Pereira*).
- **Sinergia com a Etapa 2B (`US-BI-03`):** como `value_resolver` já roda **antes** do `context_selector`, resolver o `id_pessoa` e as views exatas onde essa pessoa tem registros também alimenta diretamente a seleção de views.
- **Rastreabilidade:** `FR08`, `BR05`, `NFR01`, `NFR03`–`NFR05`.
- **Discovery / Requirements:** `Adito/docs/discovery/acuracia-sql-rules-por-fato.md` · `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (Busca local sobre `local_search_columns`):** `value_resolver.py` consome `local_search_columns` de `views.json` executando busca 100% local (0 tokens de API) sobre o `dados.db` em modo somente leitura, com normalização sem acento/caixa, correspondência por tokens de sobrenome/nome e tolerância a erro de grafia (ex.: `"Tozato"` → `Gabriel Tozatto Zago`; `"Giraldeli"` → pessoa canônica única).
- [ ] **Criterio 2 (Resolução de `id_pessoa` único):** quando houver 1 único `id_pessoa` com alta confiança, o `value_resolver` injeta no estado/prompt o `id_pessoa`, o nome canônico e a lista exata de views/colunas `id_pessoa_*` onde essa pessoa possui registros, orientando o `sql_generator` a filtrar por `id_pessoa_* = <id>` (sem expor colunas `id_*` no `SELECT` final).
- [ ] **Criterio 3 (Detecção explícita de homônimos / ambiguidade):** quando houver 2 ou mais `id_pessoa` candidatos compatíveis (ex.: `"Paulo Sérgio"` → `7672` *Paulo Sergio dos Santos Junior* e `7673` *Paulo Sergio Pereira*), o `value_resolver` sinaliza explicitamente todos os candidatos (nomes completos, respectivos `id_pessoa` e views em que aparecem) para que o SQL e a resposta **nunca** somem nem misturem silenciosamente as duas pessoas (agrupando por pessoa ou esclarecendo os candidatos).
- [ ] **Criterio 4 (Integração com `context_selector` e segurança LGPD):** as views descobertas pela busca de pessoa alimentam o `context_selector` (Etapa 2B), preservando integralmente `mode=ro`, `ReadPolicy`, bloqueio de PII (`cpf`/`email`) e ocultação de `id_*` na projeção de saída (`NFR03`).
- [ ] **Criterio 5 (Sem falsos positivos em palavras comuns):** termos genéricos do domínio (cargos, campi, tipos de ação, áreas de conhecimento, palavras de `PALAVRAS_VAZIAS`) não disparam falsas resoluções de pessoas.
- [ ] **Criterio 6 (Testes e checkpoint manual):** testes automatizados cobrem pessoa única, erro de grafia, sobrenome isolado (`"giraldeli"`), nome composto específico (`"Paulo Sérgio Junior"` → `7672`) e homônimos (`"Paulo Sérgio"` → `7672` + `7673`), `make test-core` e `make test-mcp` passam 100%, seguido de parada obrigatória para validação manual no `make desktop` antes do commit da Etapa 3.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Melhora o nó local `value_resolver` do `bi_agent` usando metadados já existentes (`local_search_columns`) e o banco `dados.db` em modo somente leitura, sem alterar contratos HTTP/RPC nem schema de banco.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Comportamento especificado em `FR08` e `BR05` de `Adito/docs/requirements/acuracia-sql-rules-por-fato.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Sem alteração de contratos RPC/API externos.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/backend/nucleo/agents/bi_agent/nodes/value_resolver.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/context_selector.py`, `Adito/app/backend/nucleo/agents/bi_agent/nodes/sql_generator.py`, `Adito/app/backend/nucleo/agents/bi_agent/state.py`, `Adito/app/contexts/pesquisa-extensao-ifes/views.json` (se precisar ajustar mapeamento `coluna_nome → coluna_id_pessoa`), testes em `Adito/app/backend/nucleo/agents/bi_agent/`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura
- **Mapeamento determinístico `nome → id_pessoa`:** construir índice em memória (cacheado por fingerprint do `dados.db`, recarregado automaticamente no `dadosReloadSeq` / troca de banco) a partir das views declaradas em `local_search_columns`, associando cada `id_pessoa` ao nome canônico normalizado, variantes e conjunto de `(view, coluna_id_pessoa)` onde possui registros.
- **Fuzzy matching leve e sem novas dependências:** usar `difflib` / distância de edição leve sobre tokens normalizados (sem adicionar pacotes externos, respeitando Regra Global 6).
- **Respeito à privacidade e regras de saída:** o `id_pessoa` entra apenas em `WHERE`/`JOIN`/`GROUP BY`/`COUNT(DISTINCT ...)`, nunca no `SELECT` visível ao usuário final.

### Dependencias
- [ ] `US-BI-03` concluída e validada manualmente no `make desktop` (para que o resultado do `value_resolver` já alimente o `context_selector`).

### Consideracoes de Performance
- O índice de pessoas em memória cobre alguns milhares de registros no `dados.db` (~milissegundos para construir e < 10 ms por consulta), com custo zero de tokens de API.

---

## Plano de Testes

### Testes Unitarios
- [ ] Resolução exata e por sobrenome (`"giraldeli"` → `id_pessoa` único + views onde atua).
- [ ] Resolução com erro de grafia (`"Tozato"` → `Gabriel Tozatto Zago`).
- [ ] Desambiguação por sobrenome adicional (`"Paulo Sérgio Junior"` → `id_pessoa = 7672`).
- [ ] Detecção de homônimos (`"Paulo Sérgio"` → retorna ambos `7672` e `7673` marcados como ambíguos/homônimos, com suas views).
- [ ] Ausência de falsos positivos em perguntas sem nomes próprios (ex.: `"quantos projetos tem no campus serra?"`, `"quantos bolsistas tem no campus?"`).
- [ ] `make test-core` e `make test-mcp`.

### Testes Manuais
- [ ] Testar no `make desktop`: `"Me mostre tudo que o Paulo Sérgio já fez"`, `"Quantos projetos e orientações o professor Paulo Sérgio Junior já teve no IFES?"`, `"qual a área de atuação do giraldeli?"` e uma consulta com erro leve de grafia em nome de pesquisador.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Construir índice local cacheado de pessoas (`id_pessoa`, nome normalizado, views/colunas `id_pessoa_*`) a partir de `local_search_columns` no `dados.db` (somente leitura)
- [ ] **[TASK-002]** Implementar detecção de nomes próprios, matching normalizado + tolerância a typo e diferenciação entre `id_pessoa` único vs homônimos em `value_resolver.py`
- [ ] **[TASK-003]** Injetar evidências de pessoa (`id_pessoa` único ou lista de homônimos + views) no `context_selector` e no prompt do `sql_generator` (sem expor `id_*` no `SELECT`)
- [ ] **[TASK-004]** Criar suíte de testes automatizados (único, typo, sobrenome, homônimos, sem falso positivo), rodar `make test-core` e `make test-mcp` + checkpoint manual com a usuária

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao (sem novas dependencias externas)
- [ ] Decisao sobre Spec e Contract registrada
- [ ] Testes unitarios e de integracao passando (`make test-core`, `make test-mcp`)
- [ ] Validacao manual aprovada pela usuaria no `make desktop`
- [ ] Commit isolado da Etapa 3 na branch `feat/acuracia-sql-rules-por-fato`
