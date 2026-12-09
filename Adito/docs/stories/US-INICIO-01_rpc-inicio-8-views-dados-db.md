# User Story: [US-INICIO-01] Camada RPC `inicio.*` somente-leitura sobre as 8 views do `dados.db` e testes de domínio

**Epic:** EPIC-22 — Aba Início: Painel Institucional de Pesquisa (Horizon) e Extensão (SRC) sem Token de API  
**GitHub Epic Issue:** -  
**GitHub US Issue:** -  
**Prioridade:** Alta (Vertical Slice 1)  
**Story Points:** 5  
**Sprint:** A definir  
**Status:** Review  
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário ou mantenedor do Adito  
**Eu quero** endpoints RPC locais somente-leitura (`inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao`, `inicio.lista`) operando exclusivamente sobre as 8 views fato do `dados.db`  
**Para que** a nova aba `Início` carregue indicadores, gráficos, buscas paginadas e exportações de Pesquisa (Horizon) e Extensão (SRC) em `< 300 ms`, sem exigir token de IA e em total paridade com as regras de negócio e segurança do Adito.

### Contexto Adicional

Origem: [inicio-pesquisa-extensao.md](../discovery/inicio-pesquisa-extensao.md) e [inicio-pesquisa-extensao.md](../requirements/inicio-pesquisa-extensao.md) (`FR04`, `FR06`–`FR08`, `FR11`, `BR01`–`BR08`, `NFR01`, `NFR04`, `NFR06`). Os métodos legados `dashboard.kpis`, `dashboard.top_projects` e `dashboard.charts` permanecem intactos em `rpc/dashboard.py` para manter compatibilidade com `scripts/teste_contrato.py` e `scripts/bench_backend.py`. **Refinamentos aprovados em revisão:** escopo fixado exclusivamente ao `Campus Serra` (`CAMPUS_INICIO = "Serra"`), teto anual `MAX_ANO_INICIO = 2026`, validação estrita de 16 dígitos numéricos no link Lattes e contagem deduplicada de `membros_ativos` na lista de grupos.

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Critério 1 (Módulo RPC `inicio.*` registrado):** Criar `Adito/app/backend/nucleo/rpc/inicio.py` e registrá-lo em `rpc/registry.py` com 5 métodos validados via `rpc/params.py`: `inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao` e `inicio.lista`.
- [x] **Critério 2 (Segurança e anti-sigilo/PII — BR01, NFR04):** Todas as queries executam via `connect_dados()` (`mode=ro`), consultam **exclusivamente** as 8 views `vfact_*_resolved`, aplicam defesa em profundidade `COALESCE(flag_sigilo, 0) = 0`, utilizam 100% placeholders `?` e allowlists internas, e nunca selecionam `flag_sigilo`, CPF, e-mail, telefone ou endereço.
- [x] **Critério 3 (Regra de `campus` e teto anual — BR02):** Escopo fixo `Campus Serra` (`CAMPUS_INICIO = "Serra"`) e teto `<= 2026` (`MAX_ANO_INICIO = 2026`). Em `vfact_extensao_acao_resolved`, `vfact_extensao_participacao_resolved` e `vfact_extensao_equipe_execucao_resolved` aplica delimitação exata `('; ' || COALESCE(campus, '') || '; ') LIKE '%; Serra; %'`; nas outras 5 views aplica `campus LIKE 'Serra'` (garantindo que `Serra` nunca capture `Centro-Serrano`).
- [x] **Critério 4 (Métricas corretas de Pesquisa e Produção — FR06, FR07, BR03, BR04, BR06, BR08):** `inicio.pesquisa` e `inicio.visao_geral` retornam obras únicas via `COUNT(DISTINCT id_producao)`, autores distintos via `COUNT(DISTINCT id_pessoa_autor)`, grupos certificados consistentes entre as duas abas via `situacao_grupo LIKE 'CERTIFICADO%'` (sem filtro anual, `<= 2026`), projetos completos vs. inferidos, investimento estimado em bolsas via `SUM(investimento_total_estimado)`, série histórica `>= 2015` em *Todos os anos* (respeitando anos `< 2015` quando filtrados explicitamente) e avisos claros para `ano`, `grande_area`, `natureza_projeto` e `programa_fomento`.
- [x] **Critério 5 (Métricas corretas de Extensão e Comunidade — FR08, BR04, BR05, BR06):** `inicio.extensao` retorna ações por tipo e grandes áreas, público atendido (participações, pessoas distintas, certificados, carga horária), extensionistas distintos (união deduplicada de coordenadores + equipe de execução, sem público atendido), fomento externo, pendências de relatório (`flag_relatorio_aprovado = 0`) e ações sem participação (`NOT EXISTS` em `vfact_extensao_participacao_resolved`).
- [x] **Critério 6 (Busca paginada preservando agregados e exportação — FR11, A02, A03):** `inicio.lista` atende as 10 entidades com busca case/acento-insensível preservando agregados (`producoes`, `grupos` e `extensionistas` filtram IDs antes do `GROUP BY` e formatam listas com `, `), paginação, modo `export: true` com teto `5.000`, colunas de ano como `"text"` e `link_lattes` validado para 16 dígitos numéricos.
- [x] **Critério 7 (Compatibilidade e testes — NFR01, NFR06):** `dashboard.kpis`/`top_projects`/`charts` continuam intactos; nova suíte `Adito/app/backend/nucleo/core/test_inicio_rpc.py` (executada em `make test-core`) valida todos os 5 métodos, filtros, exclusão de sigilo, não vazamento de `Centro-Serrano`, anos `< 2015` e `> 2026`, preservação de agregados na busca e paginação/exportação.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Comportamento observável interno de produto (RPC STDIO local sem API pública externa nem contrato OpenAPI/AsyncAPI compartilhado externamente), coberto pelos Requirements (`FR04`, `FR06`–`FR08`, `FR11`, `BR01`–`BR08`, `NFR01`, `NFR04`, `NFR06`) e testes unitários/contrato locais.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US não exige Spec governada em YAML; a modelagem das 8 views já está documentada em `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md` e as regras semânticas em `Adito/app/contexts/pesquisa-extensao-ifes/rules.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US não exige Contract governado formal; o contrato interno RPC STDIO é validado por `rpc/params.py` e pela suíte unitária `core/test_inicio_rpc.py`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A (`rpc/errors.py` existente)
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/backend/nucleo/rpc/inicio.py`, `Adito/app/backend/nucleo/rpc/registry.py`, `Adito/app/backend/nucleo/core/test_inicio_rpc.py`, `Makefile` (`test-core`).
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** módulo RPC Python (`Adito/app/backend/nucleo/rpc/inicio.py`), registro de handlers RPC, `Makefile` (incluir `core.test_inicio_rpc` em `test-core`).
- **APIs necessarias:** `inicio.filtros`, `inicio.visao_geral`, `inicio.pesquisa`, `inicio.extensao`, `inicio.lista`.
- **Database changes:** Nenhuma (usa `dados.db` somente leitura via `connect_dados()`).
- **Referencias do modelo de dados:** `Adito/scripts/sql/04_fatos_views.sql` (8 views fato).
- **Erros observaveis esperados:** erro de validação (`bad_request`) para entidade inválida ou parâmetros fora da faixa permitida (`rpc/params.py`).

### Dependencias

- [x] `dados.db` com 8 views fato e filtro de sigilo (`04_fatos_views.sql`, pós-PR #156).

### Consideracoes de Performance

- Agregações executadas direto em SQLite; `inicio.lista` usa `COUNT(*)` + `LIMIT ? OFFSET ?`; exportação limitada a `5.000` linhas; alvo `< 300 ms` (p95 local).

---

## Plano de Testes

### Testes Unitarios

- [x] `inicio.filtros` retorna escopo `["Serra"]`, anos `<= 2026` e domínios válidos do Campus Serra.
- [x] `inicio.visao_geral` retorna KPIs das 4 bases, `grupos_certificados` consistente com `inicio.pesquisa` e evolução anual coerente (inclusive para anos `< 2015`).
- [x] Filtro `campus="Serra"` não captura `'Centro-Serrano'` e captura corretamente strings multivalor em `extensao_acao`, `extensao_participacao` e `extensao_equipe_execucao`.
- [x] `inicio.pesquisa` conta obras únicas via `COUNT(DISTINCT id_producao)`, separa projetos completos vs. inferidos, emite avisos de escopo para `natureza_projeto`/`programa_fomento` e nunca expõe projetos sigilosos nem `flag_sigilo`.
- [x] `inicio.extensao` calcula corretamente público atendido, extensionistas distintos deduplicados, fomento externo, pendências (`flag_relatorio_aprovado = 0`) e ações sem participação.
- [x] `inicio.lista` testa paginação, busca textual sem acento/caixa preservando agregados (`producoes`, `grupos`, `extensionistas`), geração de `link_lattes` (16 dígitos numéricos), colunas de ano como `"text"`, rejeição de entidade inválida e teto `export=True` (`truncated`).

### Testes de Integracao

- [x] Execução contra `dados.db` real (`InicioRpcRealDatabaseTests`) confirmando latência rápida e `core.test_inicio_rpc` 7/7 verde.

### Testes de Contract

- [x] N/A (coberto por `rpc/params.py` e `core/test_inicio_rpc.py`; `dashboard.*` legado preservado).

### Testes Manuais

- [x] Conferência cruzada dos números principais (`Campus Serra`) contra queries equivalentes no `dados.db`.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Criar helpers SQL parametrizados de filtro (`campus`, `ano`, exclusão de sigilo/sentinelas) e `inicio.filtros` + `inicio.visao_geral` em `rpc/inicio.py` (2h)
- [x] **[TASK-002]** Implementar `inicio.pesquisa` e `inicio.extensao` com KPIs e séries de gráficos alinhados ao `rules.md` (3h)
- [x] **[TASK-003]** Implementar `inicio.lista` (10 entidades paginadas, busca textual preservando agregados e modo `export` com teto 5.000) e registrar o módulo em `rpc/registry.py` (3h)
- [x] **[TASK-004]** Criar `core/test_inicio_rpc.py`, adicionar em `make test-core` e validar contra banco sintético e `dados.db` real (2h)

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Testes unitarios com cobertura adequada (`core.test_inicio_rpc` 7/7 verde)
- [x] `Behavior change` documentado no PR
