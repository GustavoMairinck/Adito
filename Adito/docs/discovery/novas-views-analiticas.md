# Discovery — Novas Views Analíticas e Ajustes de Consistência (`dados.db`) — Issue #139 (`EPIC-21`)

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (usuário + código + análise quantitativa do `dados.db` completo)
**Issue / Epico alvo:** Issue `#139` / `EPIC-21`
**Branch:** `feat/139-novas-views-analiticas` (base `upstream/development` `0509d40`)

---

## Intent

Expandir a camada analítica do `dados.db` de **6 para 8 views** — cobrindo duas lacunas de alto valor cujos dados já existem no banco 3FN (**equipe de execução de atividades de extensão** e **currículo consolidado de pesquisadores Lattes**) — e corrigir duas inconsistências detectadas em views existentes (`campus`/`instituicao_vinculo` em Produção Científica e duplicidade de `area_conhecimento` em Ações de Extensão), elevando a cobertura do modelo 3FN de 51 para 58 de 82 tabelas (70,7%) com impacto mínimo no orçamento de tokens do LLM.

## Problem

1. **Trabalho de execução na Extensão invisível:** 2.461 vínculos de pessoas que efetivamente executam atividades de extensão (alunos bolsistas/voluntários/em atividade curricular, servidores colaboradores/adjuntos/instrutores, convidados externos) existem no banco 3FN, mas 96,5% deles não aparecem em `vfact_extensao_participacao_resolved` e não podem ser consultados pelo Chat nem pelo Explorador.
2. **Perfil/currículo do pesquisador inacessível:** os 126 pesquisadores com currículo Lattes baixado têm titulação, formações acadêmicas, áreas de atuação, linhas de pesquisa, idiomas, bolsa de produtividade e data de atualização do CV armazenados no banco, mas hoje só é possível consultar *o que foi publicado* (`vfact_producao_cientifica_resolved`), sem responder *quem é o pesquisador*.
3. **Inconsistências semânticas em 2 views existentes:**
   - Em `vfact_producao_cientifica_resolved`, 33 pesquisadores vinculados ao Ifes raiz sem campus específico (1.204 autorias) são classificados incorretamente como `campus = 'Externo / Não Vinculado'`, enquanto 86 pesquisadores vinculados a um campus têm o nome do campus repetido em `instituicao_vinculo` (sem mencionar `'Instituto Federal do Espírito Santo'`).
   - Em `vfact_extensao_acao_resolved`, `area_conhecimento` repete 100% dos valores de `grande_area` nas 97 ações preenchidas do SRC (divergindo apenas por trema em `Lingüística`), gerando ruído redundante no DDL e nos embeddings.

## Users / Stakeholders relevantes

- **Gestores e analistas de Pesquisa e Extensão do Ifes:** precisam responder perguntas sobre engajamento real em extensão (bolsistas, voluntários, curricularização, servidores além do coordenador geral) e localizar especialistas (titulação, formação, áreas, linhas, idiomas, bolsistas PQ, CVs desatualizados).
- **Usuários finais do Adito (Chat e Explorar Dados):** fazem perguntas em linguagem natural e navegam pelas views com nomes amigáveis no Explorador.
- **Equipe técnica do Adito (Issue `#119` e evolução do ETL):** consome o contrato de views (`04_fatos_views.sql`, `views.json`, `rules.md`, `examples.json`, `popular_banco.py`) para expandir regras/exemplos e reativar a extração Lattes futuramente.

## Current Situation

- O `dados.db` expõe **6 views analíticas** (142 colunas totais, ~834 tokens de DDL) em `Adito/scripts/sql/04_fatos_views.sql`, com embeddings locais (`embed_columns` + `multi_valor_columns` com split por `"; "`) configurados em `Adito/app/contexts/pesquisa-extensao-ifes/views.json` e `FORMATO = 2` em `Adito/app/src-tauri/src/dados.rs`.
- O Explorar Dados (`ExplorarDadosView.vue`) mapeia nomes amigáveis das 6 views atuais em `friendlyNames`.
- O `popular_banco.py` recria as views a partir de `04_fatos_views.sql` e executa `validar_sanidade_banco`.
- O `scriptLattes` está temporariamente indisponível por mudança de URLs do CNPq, mas será corrigido futuramente — portanto o ETL e a validação devem estar preparados para cargas futuras completas.

## Desired Outcome

- **8 views analíticas limpas e consistentes** (171 colunas líquidas no total, +29 colunas), seguindo integralmente os padrões do PR `#140` (`id_pessoa_<papel>`, flags `0/1`, política única de `'Não Informado'` / rótulos semânticos / `NULL` real, zero *fan-out*).
- **2 novas views prontas para consulta, busca semântica local e exploração:**
  - `vfact_extensao_equipe_execucao_resolved` (16 colunas, 2.461 linhas)
  - `vfact_pesquisador_curriculo_resolved` (14 colunas, 126 linhas)
- **2 correções aplicadas com coerência:** `campus`/`instituicao_vinculo` unificados entre `vfact_producao_cientifica_resolved` e `vfact_pesquisador_curriculo_resolved`, e remoção de `area_conhecimento` redundante em `vfact_extensao_acao_resolved`.
- **Contexto mínimo consistente (`views.json`, `rules.md`, `examples.json`), ETL (`popular_banco.py`), Explorar Dados (`ExplorarDadosView.vue`) e testes automatizados** 100% atualizados e validados sobre cópia local do `dados.db` completo com Lattes + embeddings locais regerados.

## Success Criteria

- As 8 views são criadas sem erro a partir de `Adito/scripts/sql/04_fatos_views.sql` e validam com zero *fan-out* e zero violação de integridade:
  - `vfact_extensao_equipe_execucao_resolved`: 2.461 linhas, 16 colunas;
  - `vfact_pesquisador_curriculo_resolved`: 126 linhas (no `dados.db` completo com Lattes), 14 colunas, `formacoes_academicas` sem ruído `(Carga Horária: ...)` e sem registros interrompidos/Ensino Médio;
  - `vfact_producao_cientifica_resolved`: 0 autorias de pesquisadores vinculados ao Ifes raiz classificadas como `'Externo / Não Vinculado'`, e `instituicao_vinculo = 'Instituto Federal do Espírito Santo'` para todos os pesquisadores vinculados a campi do Ifes;
  - `vfact_extensao_acao_resolved`: 20 colunas (sem `area_conhecimento`).
- `views.json`, `rules.md` e `examples.json` estão 100% consistentes com as 8 views (incluindo `multi_valor_columns`, regra de montagem dinâmica da URL do Lattes a partir de `id_lattes`, e cobertura das 8 views no top-16 de `examples.json`).
- `gerar_embeddings_dados.py` gera vetores locais sem erro na cópia de validação (`Adito/app/data/dados.db`), incluindo quebra por `"; "` em `formacoes_academicas` e demais `multi_valor_columns`.
- `popular_banco.py` (`validar_sanidade_banco`) e a suíte de testes automatizados (`test_datastore_sqlite.py`, `tests.py`, etc.) passam integralmente.
- `ExplorarDadosView.vue` exibe nomes amigáveis para as 8 views.

## Scope

### IN
- Criação de `vfact_extensao_equipe_execucao_resolved` (16 colunas) e `vfact_pesquisador_curriculo_resolved` (14 colunas) em `Adito/scripts/sql/04_fatos_views.sql`.
- Correção de `campus` e `instituicao_vinculo` em `vfact_producao_cientifica_resolved` e remoção de `area_conhecimento` em `vfact_extensao_acao_resolved`.
- Atualização de `Adito/app/contexts/pesquisa-extensao-ifes/views.json` (novas views, `embed_columns`, `multi_valor_columns`, `local_search_columns`, remoção de `area_conhecimento` em Ação de Extensão e descrição corrigida de Produção).
- Atualização mínima estrita e 100% consistente de `Adito/app/contexts/pesquisa-extensao-ifes/rules.md` e `examples.json` (incluindo regra da URL dinâmica do Lattes via `id_lattes`, regra atualizada de `campus`/`instituicao_vinculo`, remoção de `area_conhecimento` em Ação de Extensão e 1 exemplo válido por nova view no top-16).
- Atualização de `Adito/scripts/popular_banco.py` (`validar_sanidade_banco` e compatibilidade para futuras cargas completas incluindo Lattes).
- Adição dos nomes amigáveis das 2 novas views em `friendlyNames` de `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`.
- Atualização e execução dos testes automatizados e geração/validação de embeddings locais na cópia `Adito/app/data/dados.db`.

### OUT
- Unir equipe de execução dentro de `vfact_extensao_participacao_resolved` (distorceria certificação e público atendido).
- Unir currículo dentro de `vfact_producao_cientifica_resolved` ou remover Produção Científica (grãos incompatíveis e perda das 6.171 obras).
- Criar views para Equipe de Projetos de Pesquisa, Atividades de Extensão isolada, `orientacao_lattes`, `projeto_lattes`, `banca_examinadora`, `participacao_evento`, `equipamento_software` ou `website`.
- Expor `texto_resumo`, `url_lattes` fixa, `nome_citacoes`, `ano_atualizacao_cv`, `instituicoes_atuacao_atual`, `subareas_atuacao`, contadores históricos Lattes (orientações, bancas, eventos, prêmios), `area_conhecimento` (em extensão), `flag_coordenador` ou `duracao_dias`.
- Alterar `FORMATO = 2` em `Adito/app/src-tauri/src/dados.rs` ou publicar novo pacote `.enc` em Release.
- Alterar `~/Downloads/dados.db` (somente leitura) ou commitar arquivos untracked (`diagnostico_embeddings.md`, `diagnostico_rules_examples.md`).
- Corrigir o extrator externo do `scriptLattes`.

### LATER
- **Issue `#119`:** expansão aprofundada de `rules.md`, diferenciação avançada de cenários (ex.: equipe × participação em perguntas genéricas), matriz completa de cruzamento entre as 8 views e ampliação da bateria de `examples.json` + avaliação de acurácia com LLM judge.
- **Evolução futura de UI:** renderizar `id_lattes` como link clicável dinâmico no Explorador/Chat a partir de uma constante centralizada de URL base.
- **Correção futura do ETL Lattes:** reativar extração após mudança de URLs do CNPq (e eventualmente limpar na origem `(Carga Horária: ...)` e `"Unidade <Campus>"`).

## Constraints / Feasibility

- **Proteção do banco com Lattes:** `~/Downloads/dados.db` é somente leitura e nunca pode ser modificado; validações com dados Lattes e embeddings locais devem ocorrer em cópia (`Adito/app/data/dados.db`), evitando sobrescrever com `make db` sem Lattes.
- **Compatibilidade de distribuição:** `FORMATO = 2` ainda não foi publicado em Release, então as mudanças saem no mesmo formato sem quebrar o modo desenvolvimento local (`dados_do_repositorio()`).
- **Orçamento de contexto da IA:** manter as 2 novas views enxutas (+29 colunas líquidas no total) para não sobrecarregar o DDL nem diluir a atenção do `flash-lite`.
- **Governança:** seguir `AGENTS.md` (branch `feat/139-novas-views-analiticas`, sem `Co-authored-by:` para IA, épico `EPIC-21`).

## Assumptions

- `[ASSUMPTION]` O pacote `dados.db` em `FORMATO = 2` ainda não foi publicado em Release para usuários finais, permitindo incorporar a Issue `#139` sem subir `FORMATO` para `3`.
- `[ASSUMPTION]` Quando o extrator do `scriptLattes` for restaurado, `popular_banco.py` executará `04_fatos_views.sql` e `validar_sanidade_banco` automaticamente sobre o banco populado; em cargas sem Lattes, `vfact_pesquisador_curriculo_resolved` gera 0 linhas de forma esperada (mesmo comportamento já aceito para `vfact_producao_cientifica_resolved`).
- `[ASSUMPTION]` A coluna `formacoes_academicas` inclui apenas registros com `curso` preenchido (além de excluir `ENSINO_MEDIO_2O_GRAU`, `GRADUACAO_INTERROMPIDA` e `MESTRADO_INTERROMPIDO`), usando `'Não Informado'` quando o pesquisador não possuir nenhuma formação elegível.

## Risks

- **Roteamento ambíguo em perguntas genéricas de Extensão** (*"quem participou da ação X?"*): mitigado na `#139` pela separação semântica dos nomes (`participacao` × `equipe_execucao`) + menção objetiva no `rules.md`, e aprofundado na `#119` com exemplos contrastivos.
- **Quebra de testes existentes que assumem 6 views ou `area_conhecimento` em `vfact_extensao_acao_resolved` ou `'Externo / Não Vinculado'` para Ifes raiz:** mitigado atualizando testes e executando toda a suíte na própria `#139`.
- **Diferença de comportamento entre carga com Lattes vs. sem Lattes na validação de sanidade:** mitigado tratando `vfact_pesquisador_curriculo_resolved` com a mesma tolerância a 0 linhas sem Lattes já aplicada a `vfact_producao_cientifica_resolved` em `popular_banco.py`.

## Open Questions

- Nenhuma pergunta bloqueante em aberto (todas as decisões de escopo, colunas, filtros, embeddings, `FORMATO = 2` e divisão `#139` × `#119` foram fechadas previamente).

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Epico renumerado para `EPIC-21` (evitando conflito com `EPIC-20` em andamento na equipe).

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
