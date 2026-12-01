# Requirements — Novas Views Analíticas e Ajustes de Consistência (`dados.db`) — Issue #139 (`EPIC-21`)

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/novas-views-analiticas.md` (`PROBLEM_READY`)
**Classificacao de Processo:** NORMAL PROCESS
**Issue / Epico alvo:** Issue `#139` / `EPIC-21`

---

## Intent Summary

Expandir a camada analítica do `dados.db` de 6 para 8 views — cobrindo equipe de execução de atividades de extensão e currículo consolidado de pesquisadores Lattes — e corrigir inconsistências semânticas em Produção Científica e Ações de Extensão, mantendo o contrato de dados, ETL, embeddings locais, contexto de IA, Explorar Dados e testes automatizados 100% alinhados e prontos tanto para a cópia local atual quanto para futuras cargas completas com Lattes.

---

## Functional Requirements

- **FR01** — Criar a view `vfact_extensao_equipe_execucao_resolved` em `Adito/scripts/sql/04_fatos_views.sql` com grão `1 linha = 1 vínculo de pessoa na equipe de execução de uma atividade de extensão` (`id_membro_equipe`) e exatamente **16 colunas**: `id_membro_equipe`, `id_acao`, `titulo_acao`, `id_atividade`, `nome_atividade`, `tipo_atividade`, `tipo_acao`, `campus`, `grande_area`, `id_pessoa_membro`, `nome_membro`, `vinculo`, `papel_membro`, `data_inicio`, `data_fim`, `ano_inicio`.
- **FR02** — Criar a view `vfact_pesquisador_curriculo_resolved` em `Adito/scripts/sql/04_fatos_views.sql` com grão `1 linha = 1 pesquisador com CV Lattes baixado` (`url_lattes IS NOT NULL`) e exatamente **14 colunas**: `id_pessoa_pesquisador`, `nome_pesquisador`, `id_lattes`, `campus`, `instituicao_vinculo`, `titulacao`, `flag_bolsista_produtividade`, `bolsa_produtividade`, `data_atualizacao_cv`, `grandes_areas`, `areas_atuacao`, `linhas_pesquisa`, `idiomas`, `formacoes_academicas`.
- **FR03** — Atualizar `vfact_producao_cientifica_resolved` em `Adito/scripts/sql/04_fatos_views.sql` para aplicar a mesma regra corrigida de `campus` e `instituicao_vinculo` (via join com `organizacao` pai), eliminando a classificação indevida de pesquisadores vinculados ao Ifes raiz como `'Externo / Não Vinculado'` e expondo `'Instituto Federal do Espírito Santo'` em `instituicao_vinculo` para todos os pesquisadores do Ifes.
- **FR04** — Remover a coluna redundante `area_conhecimento` de `vfact_extensao_acao_resolved` em `Adito/scripts/sql/04_fatos_views.sql` (ficando com 20 colunas, alinhada às demais views de Extensão) e remover referências obsoletas a essa coluna no contexto e nos testes.
- **FR05** — Atualizar `Adito/app/contexts/pesquisa-extensao-ifes/views.json` com as 2 novas views e ajustes nas 2 views alteradas:
  - `vfact_extensao_equipe_execucao_resolved`: `embed_columns` = `["titulo_acao", "nome_atividade", "tipo_atividade", "campus", "vinculo", "papel_membro"]`; `multi_valor_columns` = `["campus"]`; `local_search_columns` = `["nome_membro", "titulo_acao"]`.
  - `vfact_pesquisador_curriculo_resolved`: `embed_columns` = `["campus", "instituicao_vinculo", "titulacao", "bolsa_produtividade", "grandes_areas", "areas_atuacao", "linhas_pesquisa", "idiomas", "formacoes_academicas"]`; `multi_valor_columns` = `["grandes_areas", "areas_atuacao", "linhas_pesquisa", "idiomas", "formacoes_academicas"]`; `local_search_columns` = `["nome_pesquisador", "areas_atuacao", "linhas_pesquisa"]`.
  - `vfact_extensao_acao_resolved`: remover `area_conhecimento` da descrição e de `embed_columns`.
  - `vfact_producao_cientifica_resolved`: atualizar descrição de `campus` e `instituicao_vinculo`.
- **FR06** — Atualizar `Adito/app/contexts/pesquisa-extensao-ifes/rules.md` e `examples.json` com o mínimo estrito e 100% consistente com as 8 views:
  - Em `rules.md`: atualizar a regra de `campus`/`instituicao_vinculo` (incluindo linha 48), remover menção a `area_conhecimento` em `vfact_extensao_acao_resolved`, adicionar menção curta e objetiva às 2 novas views (grão, separação equipe × participação e currículo × produção) e adicionar regra para montar dinamicamente a URL do Lattes (`http://lattes.cnpq.br/<id_lattes>`) a partir de `id_lattes` quando o usuário pedir o link.
  - Em `examples.json`: adicionar 1 exemplo SQL válido para cada nova view posicionado dentro do top-16 de fallback, validado contra `dados.db` com retorno `> 0` linhas.
- **FR07** — Atualizar `Adito/scripts/popular_banco.py` (`validar_sanidade_banco` e demais checagens de views) para criar e validar as 8 views analíticas em futuras execuções completas do ETL (incluindo quando o extrator do Lattes voltar a operar).
- **FR08** — Adicionar os nomes amigáveis das 2 novas views no mapa `friendlyNames` de `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue` (`'Equipe de Execução da Extensão'` e `'Currículo de Pesquisadores'`).

---

## Business / Domain Rules

- **BR01** — **Padrão canônico de nomenclatura e ausência (PR `#140`):** usar prefixo `vfact_<dominio>_resolved`, chave universal `id_pessoa_<papel>`, flags `0/1` com prefixo `flag_*`, `'Não Informado'` para textos categóricos ausentes sem rótulo próprio, rótulos semânticos específicos (`'Sem Bolsa de Produtividade'`, `'Sem Linha de Pesquisa Informada'`), e `NULL` real apenas em datas, anos/meses e IDs.
- **BR02** — **Zero *fan-out* e honestidade de chaves:** toda relação 1:N ou N:N (`acao_campus`, `area_atuacao`, `pesquisador_linha_pesquisa`, `proficiencia_idioma`, `formacao_academica`) deve ser pré-agregada via `GROUP_CONCAT(..., '; ')` sobre subqueries distintas antes do `LEFT JOIN`, sem uso de `MIN(id_*)`.
- **BR03** — **Regra unificada de `campus` e `instituicao_vinculo` (Lattes):** aplicada igualmente em `vfact_pesquisador_curriculo_resolved` e `vfact_producao_cientifica_resolved`:
  - `instituicao_vinculo`: `COALESCE(org_pai.nome, org_vinc.nome, 'Não Informado')` (quando a organização vinculada for um campus filho do Ifes, sobe para `'Instituto Federal do Espírito Santo'`).
  - `campus`: se `org_vinc.id_organizacao_pai IS NOT NULL` → `org_vinc.nome`; senão, se `org_vinc.id IS NULL` ou a organização vinculada for a raiz do Ifes (`'Instituto Federal do Espírito Santo'` / variante institucional do Ifes sem campus) → `'Não Informado'`; senão (instituição externa como UFES/outro órgão) → `'Externo / Não Vinculado'`.
- **BR04** — **Formatação e filtragem de `formacoes_academicas`:**
  - Excluir formações interrompidas (`GRADUACAO_INTERROMPIDA`, `MESTRADO_INTERROMPIDO`), `ENSINO_MEDIO_2O_GRAU` e registros sem `curso` preenchido (`NULL` ou vazio).
  - Para cada formação elegível, formatar como `Tipo: Curso (Instituição)` quando `instituicao` estiver preenchida e **não** começar com `(Carga Horária:`; caso contrário, formatar apenas como `Tipo: Curso`.
  - Concatenar valores distintos por `"; "` e retornar `'Não Informado'` quando o pesquisador não tiver formações elegíveis.
- **BR05** — **Separação de domínios:** `vfact_extensao_equipe_execucao_resolved` permanece separada de `vfact_extensao_participacao_resolved` (evitando distorcer taxa de certificação e público atendido); `vfact_pesquisador_curriculo_resolved` permanece separada e complementar à `vfact_producao_cientifica_resolved`.
- **BR06** — **Identificador Lattes desacoplado de URL fixa:** o banco expõe somente `id_lattes` (16 dígitos); a composição de `http://lattes.cnpq.br/<id_lattes>` fica isolada no `rules.md`, evitando links quebrados no `dados.db` caso o CNPq altere o domínio.

---

## Non-Functional Requirements

- **NFR01** — **Orçamento de contexto da IA:** o conjunto final de 8 views deve totalizar 171 colunas líquidas (+29 colunas vs. atual), sem campos de texto longo livre (`texto_resumo`), mantendo baixo custo de DDL (~+180 tokens) e `rules.md` enxuto.
- **NFR02** — **Compatibilidade de distribuição e modo desenvolvimento:** `FORMATO = 2` em `Adito/app/src-tauri/src/dados.rs` não deve ser alterado, garantindo uso imediato da cópia local `Adito/app/data/dados.db` em modo dev sem exigir chave nem download do Releases.
- **NFR03** — **Segurança do banco de referência e higiene do git:** `~/Downloads/dados.db` deve permanecer estritamente somente leitura; validações de views, embeddings locais (`gerar_embeddings_dados.py`) e testes rodam sobre cópia em `Adito/app/data/dados.db`; arquivos untracked (`diagnostico_embeddings.md`, `diagnostico_rules_examples.md`) permanecem fora dos commits.
- **NFR04** — **Resiliência a bases com e sem Lattes:** views, `validar_sanidade_banco` (`popular_banco.py`) e testes automatizados devem passar tanto em `dados.db` completo com Lattes (126 linhas em currículo) quanto em carga parcial sem Lattes (0 linhas em currículo, igual ao comportamento já aceito para Produção Científica).

---

## User Scenarios

### Main flow
1. O ETL (`popular_banco.py`) ou o script `04_fatos_views.sql` cria as 8 views no `dados.db` e `validar_sanidade_banco` confirma a integridade de todas.
2. `gerar_embeddings_dados.py` lê `views.json`, gera vetores locais para as `embed_columns` das 8 views quebrando `multi_valor_columns` (inclusive `formacoes_academicas` e `campus`) por `"; "` e grava no `dados.db`.
3. O usuário consulta no Chat ou navega no *Explorar Dados* (com nomes amigáveis das 8 views) perguntas sobre bolsistas/voluntários/servidores na execução de extensão ou sobre titulação, formações, áreas, linhas, idiomas e bolsa PQ de pesquisadores.

### Alternative / Error / Edge cases
- **Pesquisador vinculado ao Ifes raiz com grafia variante** (ex.: `'Instituto Federal de Educação Ciência e Tecnologia'`, 1 caso no `dados.db`): deve ser tratado como Ifes sem campus (`campus = 'Não Informado'`), não como `'Externo / Não Vinculado'`.
- **Especialização com ruído `(Carga Horária: 360h)` na instituição** (86 de 515 formações): o trecho `(Instituição)` é omitido, exibindo `ESPECIALIZACAO: Redes de Computadores` sem o ruído.
- **Pesquisador sem nenhuma formação elegível ou sem linhas/idiomas:** retorna `'Não Informado'` / `'Sem Linha de Pesquisa Informada'`, mantendo exatamente 1 linha por pesquisador (126 linhas, zero *fan-out*).
- **Carga local sem dados Lattes:** `vfact_pesquisador_curriculo_resolved` e `vfact_producao_cientifica_resolved` retornam 0 linhas sem erro em `04_fatos_views.sql` nem em `validar_sanidade_banco`.
- **Usuário pede link do Lattes no Chat:** a IA lê `id_lattes` e aplica a regra do `rules.md` para responder com `http://lattes.cnpq.br/<id_lattes>`.

---

## Business / Domain Context

- O Adito unifica 4 fontes institucionais do Ifes: SRC (Extensão), SigPesq (Projetos e Bolsas), Lattes (Produção e Currículo) e CNPq DGP (Grupos de Pesquisa), integradas por `pessoa.id` (`id_pessoa_*`).
- A Issue `#139` (`EPIC-21`) prepara o contrato das 8 views que servirá de base para a Issue `#119` (matriz completa de cruzamento, expansão de regras e ampliação do `examples.json`).

## Technical Context & Constraints

- **Arquivos impactados:**
  - `Adito/scripts/sql/04_fatos_views.sql`
  - `Adito/scripts/popular_banco.py`
  - `Adito/app/contexts/pesquisa-extensao-ifes/{views.json,rules.md,examples.json}`
  - `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`
  - `Adito/app/backend/nucleo/core/{test_datastore_sqlite.py,tests.py}` (e demais testes que referenciem as 6 views ou `area_conhecimento` em Ação de Extensão)
- **Não impactados:** `Adito/app/src-tauri/src/dados.rs` (`FORMATO = 2`), Dashboard fixo (usa apenas `vfact_orientacao_bolsa_resolved`), tabelas 3FN (`01`/`02`/`03_*.sql`).

## Quality Attributes

- **Consistência de dados:** zero *fan-out* verificado por contagem exata contra chaves primárias; política única de valores ausentes.
- **Testabilidade:** cobertura automatizada garantindo DDL válido, `views.json` consistente, `examples.json` válido com todas as 8 views no top-16 executando com `> 0` linhas, e embeddings locais com split `"; "` validados.
- **Manutenibilidade:** regras de URL e limpeza de apresentação desacopladas do schema físico 3FN.

## Assumptions

- **A01** — `FORMATO = 2` ainda não foi publicado em GitHub Releases para usuários finais.
- **A02** — Os testes de `examples.json` executam contra a cópia local `Adito/app/data/dados.db` (populada com Lattes a partir de `~/Downloads/dados.db` + views atualizadas + embeddings locais regerados).
- **A03** — A expansão detalhada de exemplos contrastivos (equipe × participação) e a matriz completa de cruzamento ficam para a Issue `#119`.

## Out of Scope

- Fusão de `equipe_execucao` com `participacao` ou de `curriculo` com `producao_cientifica`.
- Criação de views descartadas (equipe de projetos de pesquisa, atividades isoladas, `orientacao_lattes`, `projeto_lattes`, bancas, eventos, equipamentos, websites).
- Inclusão das colunas podadas (`texto_resumo`, `url_lattes`, `nome_citacoes`, `ano_atualizacao_cv`, `instituicoes_atuacao_atual`, `subareas_atuacao`, contadores Lattes, `flag_coordenador`, `duracao_dias`).
- Alteração de `FORMATO = 2`, publicação de Release, correção do extrator externo `scriptLattes`, ou renderização de link clicável de `id_lattes` no frontend.

## Open Questions

- Nenhuma pergunta bloqueante aberta.

## Key Decisions Proposed

1. **8 views / 171 colunas líquidas** (`+16` Equipe de Execução, `+14` Currículo de Pesquisador, `-1` `area_conhecimento` em Ação de Extensão).
2. **`campus`/`instituicao_vinculo` unificados** em Currículo e Produção Científica (incluindo detecção da variante institucional `'Instituto Federal de Educação Ciência e Tecnologia'` como Ifes raiz sem campus).
3. **`formacoes_academicas`** montada na view no formato `Tipo: Curso (Instituição)` sem `(Carga Horária: ...)`, sem interrompidas/Ensino Médio/sem curso, e indexada em `embed_columns` + `multi_valor_columns`.
4. **Apenas `id_lattes` no banco**, com montagem dinâmica da URL registrada no `rules.md`.
5. **Mínimo estrito e consistente** em `rules.md`/`examples.json` nesta Issue `#139`, preservando `FORMATO = 2` e deixando a expansão massiva para a Issue `#119`.

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado integralmente sem ajustes pendentes.

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
