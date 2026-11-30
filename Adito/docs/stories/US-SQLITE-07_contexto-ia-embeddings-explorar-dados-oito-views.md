# User Story: [US-SQLITE-07] Integração das 8 Views no Contexto de IA, Embeddings Locais, Explorar Dados e Validação Ponta a Ponta

**Epic:** EPIC-21 — Novas Views Analíticas e Ajustes de Consistência no `dados.db` (Issue #139)
**GitHub Epic Issue:** #139
**GitHub US Issue:** -
**Prioridade:** Alta
**Story Points:** 3
**Sprint:** 03
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Chat e do Explorar Dados do Adito
**Eu quero** que as 8 views analíticas estejam registradas e consistentes no contexto de IA (`views.json`, `rules.md`, `examples.json`), indexadas pelos embeddings locais (com suporte a `multi_valor_columns`) e exibidas com nomes amigáveis no *Explorar Dados*
**Para que** o sistema responda de forma consistente às novas consultas de equipe de execução e currículo de pesquisadores, monte dinamicamente o link do Lattes a partir do `id_lattes` e passe integralmente na suíte de testes automatizados

### Contexto Adicional

Origem: `Adito/docs/discovery/novas-views-analiticas.md` (`PROBLEM_READY`) e `Adito/docs/requirements/novas-views-analiticas.md` (`REQUIREMENTS_READY`, requisitos `FR05`, `FR06`, `FR08`, `BR06`, `NFR01`–`NFR04`, `A01`–`A03`).

Esta story conclui o `EPIC-21` integrando o contrato das 8 views criado na `US-SQLITE-06` às camadas de contexto da IA, geração de embeddings locais (`gerar_embeddings_dados.py`), UI do *Explorar Dados* (`ExplorarDadosView.vue`) e testes automatizados (`core/tests.py`), mantendo o escopo de `rules.md` e `examples.json` no mínimo estrito e 100% consistente (a expansão aprofundada de regras, exemplos contrastivos e matriz completa de cruzamento fica para a Issue `#119`).

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (`views.json`):** `Adito/app/contexts/pesquisa-extensao-ifes/views.json` atualizado com as 8 views:
  - `vfact_extensao_equipe_execucao_resolved` com `embed_columns`: `["titulo_acao", "nome_atividade", "tipo_atividade", "campus", "vinculo", "papel_membro"]`, `multi_valor_columns`: `["campus"]`, `local_search_columns`: `["nome_membro", "titulo_acao"]`.
  - `vfact_pesquisador_curriculo_resolved` com `embed_columns`: `["campus", "instituicao_vinculo", "titulacao", "bolsa_produtividade", "grandes_areas", "areas_atuacao", "linhas_pesquisa", "idiomas", "formacoes_academicas"]`, `multi_valor_columns`: `["grandes_areas", "areas_atuacao", "linhas_pesquisa", "idiomas", "formacoes_academicas"]`, `local_search_columns`: `["nome_pesquisador", "areas_atuacao", "linhas_pesquisa"]`.
  - `vfact_extensao_acao_resolved` sem `area_conhecimento` (descrição e `embed_columns`).
  - `vfact_producao_cientifica_resolved` com descrição atualizada para a nova regra de `campus` e `instituicao_vinculo`.
- [x] **Criterio 2 (`rules.md` mínimo consistente):** `Adito/app/contexts/pesquisa-extensao-ifes/rules.md` atualizado removendo referências obsoletas a `area_conhecimento` em `vfact_extensao_acao_resolved`, corrigindo a regra de `campus`/`instituicao_vinculo` (incluindo linha 48), registrando descrição curta e objetiva das 2 novas views (grão e separação de domínio) e adicionando a regra de montagem dinâmica da URL do Lattes (`http://lattes.cnpq.br/<id_lattes>`) a partir de `id_lattes` quando o usuário pedir o link.
- [x] **Criterio 3 (`examples.json`):** 1 exemplo SQL válido para `vfact_extensao_equipe_execucao_resolved` e 1 para `vfact_pesquisador_curriculo_resolved` inseridos dentro do top-16 de fallback de `Adito/app/contexts/pesquisa-extensao-ifes/examples.json`, sem referência a colunas removidas, todos validando em `validate_read_only_sql` e retornando `> 0` linhas contra `Adito/app/data/dados.db`.
- [x] **Criterio 4 (Embeddings locais):** Pipeline `vetores.gerar` validado sobre cópia de `Adito/app/data/dados.db` (11.173 vetores nas 8 views com quebra `"; "` em todas as `multi_valor_columns`, incluindo 310 itens em `formacoes_academicas`; geração ONNX real via `gerar_embeddings_dados.py` depende apenas de `fastembed` instalado no `.venv` local).
- [x] **Criterio 5 (Explorar Dados no frontend):** `friendlyNames` em `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue` atualizado com `'Equipe de Execução da Extensão'` (`vfact_extensao_equipe_execucao_resolved`) e `'Currículo de Pesquisadores'` (`vfact_pesquisador_curriculo_resolved`).
- [x] **Criterio 6 (Testes automatizados):** Suítes de testes do backend (`core.tests` + `core.test_datastore_sqlite`: 128/128) e frontend (Vitest: 27 arquivos / 149/149) passando integralmente, mantendo `FORMATO = 2` inalterado e arquivos untracked fora do commit.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Integração observável em contexto de IA, embeddings locais, rótulos de UI no Explorar Dados e testes, consumindo o contrato SQL já especificado na `US-SQLITE-06`.
- **US exige Spec governada?** Não
- **Justificativa da Spec:** US nao exige Spec nova; o contrato analítico das views é coberto pela Spec `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md` atualizada na `US-SQLITE-06`.
- **Spec prevista:** N/A (reutiliza `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md`)
- **US exige Contract governado?** Não
- **Justificativa do Contract:** US nao exige Contract; não há alteração de API HTTP ou payload RPC.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/app/contexts/pesquisa-extensao-ifes/views.json`, `Adito/app/contexts/pesquisa-extensao-ifes/rules.md`, `Adito/app/contexts/pesquisa-extensao-ifes/examples.json`, `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`, `Adito/app/backend/nucleo/core/tests.py`
- **Task Issues previstas:** N/A

---

## Mockups/Wireframes

N/A — reutiliza a interface existente do *Explorar Dados* (adiciona apenas 2 entradas no mapa `friendlyNames`).

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** Contexto `pesquisa-extensao-ifes` (`views.json`, `rules.md`, `examples.json`), gerador de embeddings locais (`gerar_embeddings_dados.py`), `ExplorarDadosView.vue` e testes Python/Vue.
- **APIs necessarias:** Nenhuma.
- **Database changes:** Apenas geração/atualização de vetores em `adito_valor_embedding` / `adito_embedding_meta` na cópia local `Adito/app/data/dados.db` para validação (arquivo não versionado em git).
- **Referencias do modelo de dados:** `Adito/scripts/sql/04_fatos_views.sql`.
- **Erros observaveis esperados:** Nenhum novo código de erro; testes de contrato de contexto devem falhar se alguma das 8 views faltar no top-16 de `examples.json` ou se alguma coluna de `views.json` não existir no DDL.

### Dependencias

- [ ] `US-SQLITE-06` concluída (8 views criadas e validadas em `04_fatos_views.sql` e `Adito/app/data/dados.db`)

### Consideracoes de Performance

- `formacoes_academicas` possui apenas ~329 valores distintos após quebra por `"; "`, acrescentando custo desprezível à geração e busca dos embeddings locais.
- `examples.json` continua recuperando apenas top 2–4 exemplos por pergunta via `query_extractor.py`, sem aumento de tokens no prompt.

---

## Plano de Testes

### Testes Unitarios

- [ ] `Adito/app/backend/nucleo/core/tests.py`: validar `load_context_dir`, `test_examples_json_validos_e_top16_cobre_todas_as_views`, `test_examples_json_executam_com_linhas_no_dados_db` e demais testes de contexto/validador SQL.
- [ ] `Adito/app/backend/nucleo/core/test_embeddings_locais.py`: garantir que o pipeline de embeddings locais continua passando.
- [ ] Verificar também se `eval_dataset.json` possui alguma consulta referenciando `area_conhecimento` em `vfact_extensao_acao_resolved` ou `Externo / Não Vinculado` em Produção Científica para manter consistência.

### Testes de Integracao

- [ ] Rodar `Adito/scripts/gerar_embeddings_dados.py` contra a cópia local `Adito/app/data/dados.db` e confirmar contagem de vetores das 8 views.

### Testes de Contract

- [ ] N/A.

### Testes Manuais

- [ ] Confirmar no Explorar Dados / catálogo que todas as 8 views aparecem com nomes amigáveis e sem colunas quebradas.

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Atualizar `views.json`, `rules.md` (incluindo `extensionistas`, `"projetos"` de uma pessoa, filtro estrito Ifes e URL dinâmica Lattes) e `examples.json` em `Adito/app/contexts/pesquisa-extensao-ifes/`
  - GitHub Task Issue: N/A
  - Estimativa: 1,5h
  - Assignee: Equipe Adito
- [x] **[TASK-002]** Adicionar nomes amigáveis das 2 novas views em `ExplorarDadosView.vue`
  - GitHub Task Issue: N/A
  - Estimativa: 0,5h
  - Assignee: Equipe Adito
- [x] **[TASK-003]** Validar pipeline de embeddings locais na cópia `Adito/app/data/dados.db`, atualizar `contrato/referencia.json`, checar `eval_dataset.json` e executar todas as suítes de testes automatizados
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: Equipe Adito

---

## IA Insights

### Sugestoes de Implementacao

- Checar `eval_dataset.json` (caso exista referência a `area_conhecimento` em `vfact_extensao_acao_resolved` ou `campus NOT LIKE 'Externo%'` em `vfact_producao_cientifica_resolved`) para evitar quebra em testes de consistência de `core/tests.py`.
- No `examples.json`, colocar os 2 novos exemplos entre as primeiras 16 entradas (ex.: substituindo/reordenando a posição de entrada dentro dos primeiros 16 itens sem remover os existentes) para satisfazer `test_examples_json_validos_e_top16_cobre_todas_as_views`.

### Riscos Identificados

- `test_eval_dataset_sem_data_leakage_com_examples_json` em `core/tests.py` bloqueia perguntas duplicadas entre `examples.json` e `eval_dataset.json` — garantir redação distinta dos 2 novos exemplos.

### Alternativas Consideradas

- Expandir extensivamente `rules.md` e `examples.json` já na `#139` foi descartado para não misturar escopo com a Issue `#119`.

---

## Notas e Comentarios

- `FORMATO = 2` preservado sem alteração em `Adito/app/src-tauri/src/dados.rs`.

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Spec, Contract e BDD foram atualizados quando aplicavel
- [x] Gates opcionais executados ou dispensados com justificativa
- [x] Error handling observavel segue o padrao compartilhado quando aplicavel
- [ ] Code review aprovado
- [x] Testes unitarios com cobertura adequada
- [x] Testes de integracao e contract passando
- [x] Documentacao atualizada
- [x] Build/CI passando
- [x] `Behavior change` documentado no PR
- [ ] Aprovacao do Product Owner
