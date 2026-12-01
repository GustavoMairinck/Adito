# User Story: [US-SQLITE-06] Criação das Views de Equipe de Execução e Currículo de Pesquisador, Ajustes em Views Existentes e Validação no ETL

**Epic:** EPIC-21 — Novas Views Analíticas e Ajustes de Consistência no `dados.db` (Issue #139)
**GitHub Epic Issue:** #139
**GitHub US Issue:** -
**Prioridade:** Alta
**Story Points:** 5
**Sprint:** 03
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** analista de dados e mantenedor do banco do Adito
**Eu quero** criar as views `vfact_extensao_equipe_execucao_resolved` (16 colunas) e `vfact_pesquisador_curriculo_resolved` (14 colunas), corrigir `campus` e `instituicao_vinculo` em `vfact_producao_cientifica_resolved`, remover a coluna duplicada `area_conhecimento` de `vfact_extensao_acao_resolved` e atualizar a validação do ETL (`popular_banco.py`)
**Para que** a camada analítica do `dados.db` exponha 8 views consistentes, sem *fan-out*, aderentes aos padrões do PR `#140` e prontas tanto para a base completa atual quanto para futuras execuções completas do ETL (com e sem Lattes)

### Contexto Adicional

Origem: `Adito/docs/discovery/novas-views-analiticas.md` (`PROBLEM_READY`) e `Adito/docs/requirements/novas-views-analiticas.md` (`REQUIREMENTS_READY`, requisitos `FR01`–`FR04`, `FR07`, `BR01`–`BR05`, `NFR01`, `NFR03`, `NFR04`).

Hoje o banco 3FN já contém 2.461 vínculos de equipe de execução em atividades de extensão (96,5% ausentes de `vfact_extensao_participacao_resolved`) e 126 currículos Lattes baixados (`url_lattes IS NOT NULL`), mas essas informações não são expostas por nenhuma view. Além disso, `vfact_producao_cientifica_resolved` classifica erroneamente 33 pesquisadores vinculados ao Ifes raiz (1.204 autorias) como `'Externo / Não Vinculado'` na coluna `campus` e repete o nome do campus em `instituicao_vinculo`, enquanto `vfact_extensao_acao_resolved` duplica `grande_area` em `area_conhecimento`.

### Pontos de Esclarecimento

Nenhum ponto pendente. Todas as decisões de grão, colunas, filtros e regras de ausência foram fechadas no Discovery e nos Requirements.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (`vfact_extensao_equipe_execucao_resolved`):** View criada em `Adito/scripts/sql/04_fatos_views.sql` com grão `1 linha = 1 vínculo de pessoa na equipe de execução de uma atividade de extensão` (`id_membro_equipe`), retornando exatamente **2.461 linhas** (zero *fan-out*) e exatamente **16 colunas**: `id_membro_equipe`, `id_acao`, `titulo_acao`, `id_atividade`, `nome_atividade`, `tipo_atividade`, `tipo_acao`, `campus` (multivalor `; `), `grande_area`, `id_pessoa_membro`, `nome_membro`, `vinculo`, `papel_membro`, `data_inicio`, `data_fim`, `ano_inicio`.
- [x] **Criterio 2 (`vfact_pesquisador_curriculo_resolved`):** View criada em `Adito/scripts/sql/04_fatos_views.sql` com grão `1 linha = 1 pesquisador com CV Lattes baixado` (`url_lattes IS NOT NULL`), retornando **126 linhas** na base completa com Lattes (e **0 linhas sem erro** em base sem Lattes), exatamente **14 colunas**: `id_pessoa_pesquisador`, `nome_pesquisador`, `id_lattes`, `campus`, `instituicao_vinculo`, `titulacao`, `flag_bolsista_produtividade`, `bolsa_produtividade`, `data_atualizacao_cv`, `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas`.
- [x] **Criterio 3 (Regra de `formacoes_academicas`):** Em `vfact_pesquisador_curriculo_resolved`, `formacoes_academicas` concatena formações distintas por `"; "` no formato `Tipo: Curso (Instituição)` quando a instituição é válida ou `Tipo: Curso` quando a instituição começa com `(Carga Horária:` ou está vazia; exclui `GRADUACAO_INTERROMPIDA`, `MESTRADO_INTERROMPIDO`, `ENSINO_MEDIO_2O_GRAU` e registros sem curso; retorna `'Não Informado'` quando não há formações elegíveis. Zero ocorrências de `(Carga Horária:` no resultado final.
- [x] **Criterio 4 (Regra unificada de `campus` e `instituicao_vinculo`):** Aplicada igualmente em `vfact_pesquisador_curriculo_resolved` e `vfact_producao_cientifica_resolved` via join com `organizacao` pai (`org_pai`): `instituicao_vinculo` sobe para o pai (`COALESCE(org_pai.nome, org_vinc.nome, 'Não Informado')`, exibindo `'Instituto Federal do Espírito Santo'` para campi do Ifes); `campus` exibe o nome real do campus quando `id_organizacao_pai IS NOT NULL`, `'Não Informado'` quando vinculado ao Ifes raiz (incluindo variante institucional do Ifes sem campus) ou sem vínculo, e `'Externo / Não Vinculado'` exclusivamente para instituições externas. Zero autorias do Ifes raiz classificadas como `'Externo / Não Vinculado'`.
- [x] **Criterio 5 (Remoção de `area_conhecimento` em Ações de Extensão):** `vfact_extensao_acao_resolved` removida a coluna duplicada `area_conhecimento` (totalizando **20 colunas**, e **171 colunas líquidas** no conjunto das 8 views).
- [x] **Criterio 6 (ETL, Spec e Testes SQLite):** `Adito/scripts/popular_banco.py` (`validar_sanidade_banco`) atualizado para validar as 8 views (com tolerância a 0 linhas nas views Lattes quando sem dados Lattes); `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md` atualizado para refletir as 8 views e ajustes; `test_datastore_sqlite.py` atualizado e passando sem modificar `~/Downloads/dados.db` nem `FORMATO = 2`.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 2
- **Justificativa do nivel:** Altera o schema analítico compartilhado do `dados.db` (2 novas views + ajustes em 2 views existentes) consumido pelo backend, embeddings locais, Chat e Explorar Dados.
- **US exige Spec governada?** Sim
- **Justificativa da Spec:** A spec `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md` documenta o contrato canônico de todas as views `vfact_*_resolved` e precisa refletir as 8 views e as regras de `campus`/`instituicao_vinculo` e `formacoes_academicas`.
- **Spec prevista:** `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md`
- **US exige Contract governado?** Não
- **Justificativa do Contract:** Não cria nem altera endpoints HTTP, eventos, webhooks ou payloads IPC; trata exclusivamente da camada SQLite interna e validação do ETL.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/scripts/sql/04_fatos_views.sql`, `Adito/scripts/popular_banco.py`, `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md`, `Adito/app/backend/nucleo/core/test_datastore_sqlite.py`
- **Task Issues previstas:** N/A

---

## Mockups/Wireframes

N/A (mudança estritamente na camada de dados SQLite e ETL).

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `04_fatos_views.sql`, `popular_banco.py`, `especificacao_resolucoes_fatos_v2.md`, `test_datastore_sqlite.py`.
- **APIs necessarias:** Nenhuma.
- **Database changes:** Apenas views dinâmicas SQLite em `04_fatos_views.sql` (zero alteração em tabelas físicas `01`/`02`/`03_*.sql` e zero alteração em `FORMATO = 2`).
- **Referencias do modelo de dados:** `Adito/scripts/sql/02_tabelas.sql` e `Adito/scripts/sql/03_relacionamentos_e_juncoes.sql`.
- **Erros observaveis esperados:** `validar_sanidade_banco` deve acusar erro se alguma das 8 views estiver ausente ou com *fan-out*/inconsistência em bases populadas.

### Dependencias

- [x] Discovery aprovado (`Adito/docs/discovery/novas-views-analiticas.md` — `PROBLEM_READY`)
- [x] Requirements aprovados (`Adito/docs/requirements/novas-views-analiticas.md` — `REQUIREMENTS_READY`)
- [ ] Cópia de validação do `~/Downloads/dados.db` (somente leitura) em `Adito/app/data/dados.db` para validar as 8 views com dados reais do Lattes

### Consideracoes de Performance

- Todas as agregações 1:N / N:N (`acao_campus`, `area_atuacao`, `pesquisador_linha_pesquisa`, `proficiencia_idioma`, `formacao_academica`) são pré-agregadas em subqueries com `DISTINCT` antes do `LEFT JOIN`, garantindo zero *fan-out* e execução em poucos milissegundos sobre 2.461 e 126 linhas.

---

## Plano de Testes

### Testes Unitarios

- [ ] `test_datastore_sqlite.py`: validar existência, colunas exatas e execução das 8 views (incluindo `vfact_extensao_equipe_execucao_resolved`, `vfact_pesquisador_curriculo_resolved`, `vfact_producao_cientifica_resolved` sem Ifes raiz como externo e `vfact_extensao_acao_resolved` sem `area_conhecimento`).
- [ ] Validar regra de `formacoes_academicas` (exclusão de interrompidas/Ensino Médio/sem curso e omissão de `(Carga Horária: ...)`).

### Testes de Integracao

- [ ] Aplicar `04_fatos_views.sql` em cópia local `Adito/app/data/dados.db` (a partir de `~/Downloads/dados.db` preservado intocado) e verificar contagens exatas: 2.461 linhas em `vfact_extensao_equipe_execucao_resolved`, 126 linhas em `vfact_pesquisador_curriculo_resolved`, 0 linhas Ifes raiz como `'Externo / Não Vinculado'` em `vfact_producao_cientifica_resolved`.
- [ ] Executar `validar_sanidade_banco` em `popular_banco.py` na base com Lattes e em base de teste sem Lattes (confirmando tolerância a 0 linhas nas views Lattes).

### Testes de Contract

- [ ] N/A (sem Contract HTTP governado).

### Testes Manuais

- [ ] Conferir amostras reais de `formacoes_academicas`, `campus` e `instituicao_vinculo` para os 4 perfis de vínculo (Campus Serra, Ifes raiz, UFES, sem vínculo).

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Implementar `vfact_extensao_equipe_execucao_resolved` (16 cols), `vfact_pesquisador_curriculo_resolved` (14 cols, filtro por `id_lattes`, `POS_DOUTORADO` sem curso preservado e `ORDER BY` determinístico), ajuste estrito ao Ifes em `campus`/`instituicao_vinculo` de `vfact_producao_cientifica_resolved` e remoção de `area_conhecimento` em `vfact_extensao_acao_resolved` no `04_fatos_views.sql`
  - GitHub Task Issue: N/A
  - Estimativa: 2h
  - Assignee: Equipe Adito
- [x] **[TASK-002]** Atualizar `validar_sanidade_banco` em `Adito/scripts/popular_banco.py`, testes do ETL (`test_ddl_sqlite.py`, `test_popular_banco_sqlite.py`) e `Makefile` para as 8 views (com e sem Lattes)
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: Equipe Adito
- [x] **[TASK-003]** Atualizar `Adito/docs/specs/especificacao_resolucoes_fatos_v2.md`, `Adito/scripts/README.md`, `datastore.py` e `test_datastore_sqlite.py` (com tolerância `NFR04` a base sem Lattes), validando sobre cópia local `Adito/app/data/dados.db`
  - GitHub Task Issue: N/A
  - Estimativa: 1,5h
  - Assignee: Equipe Adito

---

## IA Insights

### Sugestoes de Implementacao

- Na regra de `campus` das views Lattes, verificar tanto `org_vinc.nome = 'Instituto Federal do Espírito Santo'` quanto `LOWER(org_vinc.nome) LIKE 'instituto federal%'` (ou `id_organizacao_pai IS NULL AND LOWER(org_vinc.nome) LIKE '%instituto federal%'`) para cobrir também o 1 pesquisador cadastrado como `'Instituto Federal de Educação Ciência e Tecnologia'`.
- Em `formacoes_academicas`, aplicar `TRIM(COALESCE(o.nome, '')) NOT LIKE '(Carga Hor%'` para omitir o ruído de carga horária preservando instituições reais.

### Riscos Identificados

- Executar `make db` sem cuidado sobrescreveria `Adito/app/data/dados.db` com uma carga sem Lattes; sempre aplicar `04_fatos_views.sql` diretamente na cópia do `~/Downloads/dados.db` para validação completa com Lattes.

### Alternativas Consideradas

- Corrigir ruído `(Carga Horária: ...)` apenas no ETL foi descartado como solução única porque `scriptLattes` está temporariamente indisponível; tratar defensivamente na view protege tanto o `dados.db` atual quanto futuras cargas.

---

## Notas e Comentarios

- `FORMATO = 2` em `Adito/app/src-tauri/src/dados.rs` permanece inalterado.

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
