# Especificação Técnica: Resoluções e Regras de Negócio das Fatos Analíticas (v2.0)

**Status:** Aprovado / Implementado (atualizado na Revisão v2.2 — Issue #139 / EPIC-21)  
**Data da Revisão:** 18/11/2026 (Revisão v2.1 em 29/11/2026; Revisão v2.2 em 30/11/2026)  
**Foco:** Conceito, modelagem dimensional (Kimball) e resolução integral das inconsistências estruturais e semânticas identificadas nas **8 tabelas fato (`vfact_*_resolved`)** (6 originais v2.0/v2.1 + 2 novas na Revisão v2.2), adaptadas à arquitetura **100% SQLite (`dados.db`)** e implementadas como **VIEWs dinâmicas relacionais**.  
**Documento Canônico de Fatos:** [Adito/scripts/sql/04_fatos_views.sql](../../scripts/sql/04_fatos_views.sql) *(2026-12-01: `Docs/Fatos/PropostaFatos.md` removido no PR #154; mantido no histórico do Git)* · **Requisitos v2.1 (Issue #138):** [refatoracao-etl-views-analiticas.md](../requirements/refatoracao-etl-views-analiticas.md)  
**ADRs Relacionadas:** [ADR-0001 (Migração SQLite)](../../../Docs/ADR/ADR-0001-migracao-dados-100-sqlite.md) e [ADR-0003 (Views Dinâmicas OLTP)](../../../Docs/ADR/ADR-0003-camadas-3fn-e-fatos-materializadas.md)  

---

## 1. Conceito, Funcionamento e Modelo Dimensional (100% SQLite)

O Adito adota uma **Constelação de Fatos Conformes (Kimball)**: em vez de expor 82 tabelas normalizadas (3FN) ou misturar tudo em uma única tabela esparsa, o sistema materializa **6 visões/tabelas analíticas desnormalizadas**, cada uma representando um **evento de negócio** e um **grão** (o que significa exatamente **1 linha**):

| Tabela Fato (`vfact_*_resolved`) | Fonte Principal | Grão (1 linha =) | Papel Analítico |
| :--- | :--- | :--- | :--- |
| **`vfact_extensao_acao_resolved`** | SRC | 1 ação de extensão (`id_acao`) | Portfólio, tipos, aprovação de relatório e fomento da extensão |
| **`vfact_extensao_participacao_resolved`** | SRC | 1 inscrição em atividade (`id_participacao`) | Público atendido, certificados e carga horária cumprida |
| **`vfact_projeto_pesquisa_resolved`** | SigPesq | 1 projeto de pesquisa (`id_projeto`) | Natureza (básica/aplicada), parecer da diretoria e planos vinculados |
| **`vfact_orientacao_bolsa_resolved`** | SigPesq | 1 concessão de bolsa/orientação (`id_orientacao`) | Programas (PIBIC, PIBITI...), agências, bolsistas/voluntários e investimento |
| **`vfact_producao_cientifica_resolved`** | Lattes | 1 **autoria** de produção (`id_producao` + `id_pessoa_lattes`) | Artigos, congressos, livros/capítulos, produções técnicas e softwares |
| **`vfact_grupo_pesquisa_membro_resolved`** | CNPq DGP | 1 vínculo de membro em grupo (`id_membro_grupo`) | Grupos certificados, membros ativos/egressos, papéis e titulação |

### O que muda com a ADR-0001 (PostgreSQL + JSON + DuckDB → 100% SQLite `dados.db`)
- **Pipeline simplificado:** elimina Docker/PostgreSQL, `recriar_banco.sh`, `psql`, `exportar_json.py` e `gerar_duckdb.py`. Um script Python único com `sqlite3` gera diretamente `Adito/app/data/dados.db` a partir dos dados do `Adito/etl/`.
- **Fim do gargalo de exportação de 41 tabelas:** como todo o modelo unificado e as 6 fatos passam a residir diretamente dentro do mesmo `dados.db`, tabelas como `lideranca_grupo_pesquisa` já ficam acessíveis na geração das fatos sem depender de etapa intermediária de JSON.
- **Mudança obrigatória de dialeto SQL:** todas as queries das 6 fatos, o validador `sql_security.py` e o contexto do Adito (`rules.md` / `examples.json`) passam a operar em **SQLite** (sem `unificado.`, sem `::TYPE`, sem `EXTRACT`, sem `ILIKE`, usando `julianday()` para diferença de dias, `strftime()` para datas, `GROUP_CONCAT()` e `MIN()`/`MAX()`).

---

## 2. Os 5 Problemas de Prioridade Máxima (Causa Raiz + Solução Lógica)

### Problema 1 — Vínculo de `campus` distorcido nas Produções Científicas do Lattes
- **Escopo exato do problema:**
  - Ocorre especificamente nas **Produções Científicas do Lattes** (`vfact_producao_cientifica_resolved` — artigos, livros, produções técnicas), e **não** nos projetos do Lattes (`projeto_lattes` nem participa das 6 fatos).
  - Como uma publicação no Lattes não traz campus próprio, a view herda `pesquisador.id_organizacao`. Quando o pesquisador **não** recebeu campus prévio do SigPesq, a carga em [popular_banco.py](../../Adito/scripts/popular_banco.py) pega a **1ª atuação marcada como `"Atual"`** no currículo Lattes — que pode ser outra universidade (`UFES`) ou até uma **agência de fomento (`FAPES`)**.
- **Evidência nos dados reais (`1.220` linhas):** `421` produções saem como `campus = 'Universidade Federal do Espírito Santo'` e `247` como `'Fundação de Amparo à Pesquisa e Inovação do Espírito Santo'` (`54,8%` da tabela), misturando campi do IFES (`Serra`, `Vitória`), universidade externa e agência de fomento na mesma coluna.
- **Solução lógica:**
  1. **Hierarquia de vínculo institucional na carga SQLite:** priorizar sempre um **Campus do IFES** (vindo do SigPesq, do CNPq ou de atuação no IFES dentro do Lattes) antes de aceitar instituições externas, e **nunca** promover agência de fomento (`FAPES`, `CNPq`) a organização de lotação.
  2. **Separação semântica na fato (`vfact_producao_cientifica_resolved`):** manter `campus` restrita a campi reais do IFES (`'Externo / Não Vinculado'` quando de fora) e expor `instituicao_vinculo` (ex.: `'Universidade Federal do Espírito Santo'`), eliminando a mistura na coluna `campus`.

---

### Problema 2 — `flag_lider` sempre `0` (`lideranca_grupo_pesquisa` ausente da fato)
- **Conceito do problema:** A `PropostaFatos.md` promete identificar líderes de grupos de pesquisa via `papel_membro = 'Líder'` e `flag_lider = 1`. Porém, os líderes não são gravados como papel dentro de `membro_grupo` (que guarda apenas `Pesquisador`, `Estudante`, `Técnico`, `Membro`), e sim na tabela própria `lideranca_grupo_pesquisa` (`595` registros no banco).
- **Evidência nos dados reais:** Em `9.497` vínculos de `vfact_grupo_pesquisa_membro_resolved`, **`flag_lider = 1` ocorre `0` vezes**.
- **Solução lógica:**
  - Com a unificação em `dados.db` (ADR-0001), `lideranca_grupo_pesquisa` já reside no mesmo banco SQLite. Basta consultar `EXISTS (SELECT 1 FROM lideranca_grupo_pesquisa ...)` na criação da `vfact_grupo_pesquisa_membro_resolved` para calcular `flag_lider` sem multiplicar linhas.

---

### Problema 3 — Perda de dados como `NULL` por listas fechadas (ENUMs e Domínios incompletos)
- **Conceito do problema:** O modelo usa listas fechadas de categorias (`programa`, `situacao_grupo`, `nivel_treinamento`, `tipo_apoio_financiamento`). Quando a origem traz um valor válido fora dessas listas, a carga descarta o valor e grava `NULL`.
- **Evidência nos dados reais:**
  - Domínio `programa`: faltam `'pivic'`, `'pibic_em'`, `'jtc'` e `'picti'` → **`159` orientações** caíram em `'Não Especificado'` (só o `Pivic` tem `149` registros).
  - Situação de grupo (`tipo_situacao_grupo`): falta `'EXCLUIDO'` → **`19` grupos (`234` vínculos)** vieram como `"Excluído"` no CNPq e viraram `situacao_grupo = NULL`.
  - Domínios menores: `"Ensino Fundamental (1o grau)"` (`3` casos) e `"Financiamento"` (`3` casos).
- **Solução lógica:**
  - No schema SQLite (tabelas de domínio e `CHECK` constraints equivalentes aos antigos ENUMs) e no script de carga Python, ampliar as listas válidas com `'pivic'`, `'pibic_em'`, `'jtc'`, `'picti'`, `'EXCLUIDO'`, `'ENSINO_FUNDAMENTAL'` e `'FINANCIAMENTO'`, além de mapear `'excluido'` no carregador do CNPq.

---

### Problema 4 — Investimento em bolsas superestimado por ignorar desligamentos/cancelamentos
- **Conceito do problema:** Em `vfact_orientacao_bolsa_resolved`, `investimento_total_estimado` multiplica `valor_bolsa` pela duração prevista (`data_fim - data_inicio`), ignorando os campos `cancelado` e `data_cancelado` que já existem em `orientacao`.
- **Evidência nos dados reais:** Das `231` bolsas canceladas (`R$ 473.300,00` somados), **`71` foram canceladas antes da `data_fim`** e continuam somando **`R$ 221.000,00`** como se tivessem durado até o encerramento previsto.
- **Solução lógica (SQLite):**
  - Usar `julianday()` para diferença real de dias no SQLite e `MIN(data_fim, data_cancelado)` quando `cancelado = 1` e `data_cancelado IS NOT NULL` (zerando se `data_cancelado <= data_inicio`).
  - Expor `duracao_meses_efetiva` e `investimento_previsto_original` ao lado de `investimento_total_estimado` (efetivo).

---

### Problema 5 — Patentes e softwares com patente não são registrados (`0` linhas)
- **Conceito do problema:** `patente_registro` exige `id_instituicao_depositante NOT NULL`. Como o JSON do Lattes não traz essa informação estruturada, a carga descarta todas as `patentes_registros` e `softwares_com_patente` (`0` linhas no banco). Mesmo assim, `vfact_producao_cientifica_resolved` e `rules.md` prometem `flag_patente_software = 1` para patentes e softwares — ocultando inclusive os **`28` softwares sem patente** que já existem em `producao_tecnica_artistica_bibliografica` (`SOFTWARE_SEM_PATENTE`).
- **Solução lógica:**
  - **Caminho A (recomendado):** tornar `patente_registro.id_instituicao_depositante` anulável no DDL SQLite, implementar a gravação de `patentes_registros` e `softwares_com_patente` na carga, e adicionar `flag_software_sem_patente` na fato para distinguir softwares registrados dos não registrados.
  - **Caminho B (alternativo):** remover `flag_patente_software` das regras do contexto e direcionar consultas de software para `subtipo_producao = 'SOFTWARE_SEM_PATENTE'`.

---

## 3. Demais Problemas Relacionados às Fatos e à Migração SQLite

### Problema 6 — Dimensão prometida e esquecida no SQL (`parceiro_demandante_projeto`)
- **O que acontece:** `parceiro_demandante_projeto` (`38` registros no banco) é citada na Seção 3.3 e na Matriz da Seção 4 de `PropostaFatos.md`, mas não participa da query de `vfact_projeto_pesquisa_resolved`.
- **Solução lógica:** Agregar os parceiros por `id_projeto_pesquisa` via subquery com `GROUP_CONCAT` (SQLite) e expor `parceiros_demandantes` mantendo o grão `1:1`.

---

### Problema 7 — Projetos completos (`103`) misturados com projetos mínimos inferidos (`133`)
- **O que acontece:** `56,4%` das `236` linhas de `vfact_projeto_pesquisa_resolved` foram geradas apenas como "âncoras mínimas" (só título) a partir do relatório de Orientações, ficando com `parecer_diretoria`, `natureza_projeto` e `data_inicio` nulos sem identificação de origem.
- **Solução lógica:** Expor `origem_registro` (`'CADASTRO_COMPLETO_SIGPESQ'` vs. `'INFERIDO_DE_ORIENTACAO'`) e `flag_projeto_completo` (`0/1`).

---

### Problema 8 — Armadilha de grão em Produções (`qtd_producoes = 1` para autorias)
- **O que acontece:** O grão de `vfact_producao_cientifica_resolved` é **1 autoria** (`1.220` linhas para `1.175` obras distintas — `45` repetições por coautoria), mas a coluna se chama `1 AS qtd_producoes`, induzindo dupla contagem.
- **Solução lógica:** Renomear para `qtd_autorias` e criar `flag_obra_unica` (`ROW_NUMBER() OVER (PARTITION BY ap.id_producao ORDER BY ap.id_pessoa_lattes) = 1`, suportado nativamente no SQLite 3.25+).

---

### Problema 9 — Risco estrutural de *fan-out* (multiplicação de linhas) em Extensão
- **O que acontece:** `vfact_extensao_acao_resolved` e `vfact_extensao_participacao_resolved` fazem `LEFT JOIN` direto com `acao_campus` e `fomento_acao` (relações N:N). Múltiplos campi ou múltiplos fomentos multiplicariam ações e participações.
- **Solução lógica:** Pré-agregar `acao_campus` e `fomento_acao` por `id_acao` em subqueries com `GROUP_CONCAT(..., '; ')` antes do `JOIN`.

---

### Problema 10 — Grupos exclusivos do SigPesq ocultados e cálculo negativo de permanência
- **O que acontece em `vfact_grupo_pesquisa_membro_resolved`:**
  1. `FROM membro_grupo_cnpq INNER JOIN grupo_pesquisa_cnpq` deixa **`6` dos `353` grupos do SigPesq** fora da fato.
  2. O cálculo de dias sem guarda gera **`7` valores negativos** (`tempo_participacao_dias < 0`) quando `data_fim < data_inicio` no DGP.
- **Solução lógica (SQLite):** Calcular dias usando `CAST(julianday(COALESCE(mg.data_fim, date('now'))) - julianday(mg.data_inicio) AS INTEGER)` apenas quando `COALESCE(mg.data_fim, date('now')) >= mg.data_inicio` (retornando `NULL` caso contrário), e avaliar inclusão dos grupos sem espelho CNPq em ciclos pós-MVP.

---

### Problema 11 — Travas fixas de contagem e dialeto SQL incompatível com SQLite
- **O que acontece:**
  1. Scripts/testes antigos (`tests.py`) travavam contagens fixas (`6741`, `1232`, `553`) que quebram a cada nova extração.
  2. As views originais de `PropostaFatos.md` usam sintaxes incompatíveis com SQLite (`unificado.`, `::TEXT`, `::INTEGER`, `EXTRACT(YEAR FROM ...)`, `ILIKE`, `STRING_AGG`, `LEAST`/`GREATEST`, e `data_fim - data_inicio` — que em SQLite subtrai apenas o ano como inteiro em vez de retornar dias!).
- **Solução lógica:** Reescrever todas as 6 definições em SQLite padrão (ver `PropostaFatosV2.md`), alinhar `sql_security.py` + `rules.md` + `examples.json` para o dialeto `sqlite` (com suporte da transpilação via `sqlglot` prevista na ADR-0001) e validar o `dados.db` estruturalmente em `core/tests.py`.

---

### Problema 12 — Assimetria geográfica e lacunas de dimensões úteis no `dados.db`
- **O que acontece:** SRC está 100% em Serra (`207`); SigPesq é 98% Serra; CNPq traz todo o IFES (`347` grupos); Lattes traz `11` CVs específicos. Além disso, tabelas já existentes no modelo unificado como `membro_equipe_execucao_src` (`2.461`), `linha_pesquisa` (`1.266`/`1.310`), `participacao_pesquisador_projeto` (`294`), `participacao_estudante_projeto` (`279`), `fomento_projeto` (`152`) e `projeto_lattes` (`173`) ficam reservadas para evolução pós-MVP.
- **Solução lógica:** Explicitar o escopo geográfico nas regras do contexto (ou ampliar a extração do SRC para todos os campi) e incorporar as dimensões extras seletivamente após estabilizar o MVP das 6 fatos.

---

## 4. Decisão sobre as 82 Tabelas na Arquitetura 100% SQLite (`dados.db`)

- **No banco `dados.db`:** o script Python único cria e popula diretamente com `sqlite3` as **82 tabelas relacionais em 3FN** do modelo unificado (excluindo fisicamente `email`, `fax` e `telefone` por LGPD, conforme ADR-0003 revisada) e expõe as **6 fatos (`vfact_*_resolved`)** como views dinâmicas, preservando as tabelas extras já populadas (Lattes, bancas, linhas de pesquisa, etc.) para futuras views.
- **Para o Adito (`ReadPolicy` + `views.json`):** o agente e o Explorador continuam acessando **exclusivamente as 6 fatos** (nunca as 82 tabelas 3FN cruas), mantendo baixo risco de alucinação de SQL, proteção LGPD (`email`/`telefone`/`fax` removidas do DDL) e latência < 10 ms em SQLite.

---

## 5. Ordem Recomendada de Aplicação (Alinhada à ADR-0001)

1. **DDL & Domínios SQLite:** definir schema SQLite equivalente sem `ENUM`s fechados incompletos (`pivic`, `pibic_em`, `jtc`, `picti`, `'EXCLUIDO'`, etc.) e `patente_registro.id_instituicao_depositante` anulável.
2. **Gerador Python Único (`sqlite3` → `Adito/app/data/dados.db`):** preservar campus IFES no pesquisador (P1), gravar patentes (P5), mapear `'EXCLUIDO'` (P3) e materializar/criar as 6 fatos da `PropostaFatosV2.md`.
3. **Backend, Contexto e Testes (`datastore.py`, `sql_security.py`, `pesquisa-extensao-ifes/`, `core/tests.py`):** apontar leitura `read-only` para `dados.db`, dialeto `sqlite`, atualizar `views.json`/`rules.md`/`examples.json` e validar `manage.py test core` sem travas fixas.

---

## 6. Adendo — Revisão v2.1 (Issue #138, 29/11/2026)

> As seções 1 a 5 acima preservam o histórico das resoluções v2.0 (EPIC-08). A partir da **Issue #138 (EPIC-16)**, o contrato ativo das 6 views (`Adito/scripts/sql/04_fatos_views.sql`) e da carga (`Adito/scripts/popular_banco.py`) passa a seguir as atualizações abaixo (requisitos completos em [refatoracao-etl-views-analiticas.md](../requirements/refatoracao-etl-views-analiticas.md)):

1. **Limpeza de colunas redundantes e padronização `flag_*`:**
   - Removidas das views as colunas `0/1` duplicadas (`relatorio_aprovado`, `certificado_emitido`, `cancelado`, `relatorio_enviado`) e todas as 6 colunas constantes `= 1` (`qtd_acoes`, `qtd_participacoes`, `qtd_projetos`, `qtd_orientacoes`, `qtd_autorias`, `qtd_membros`).
   - `sigilo` renomeada para `flag_sigilo` em `vfact_projeto_pesquisa_resolved`.
   - `id_pessoa_lattes` removida de `vfact_producao_cientifica_resolved` por ser idêntica a `id_pessoa_autor` (`plat.id == p.id`); grão da view passa a ser `(id_producao, id_pessoa_autor)`.
   - Mantidos `flag_aprovado`, `status_participacao` + `flag_ativo` e `qtd_atividades_vinculadas`.
2. **Chaves universais de pessoa e IDs estruturais:**
   - Expostas em todas as 6 views as chaves `id_pessoa_<papel>` (`id_pessoa_coordenador`, `id_pessoa_participante`, `id_pessoa_orientador`, `id_pessoa_orientado`, `id_pessoa_autor`, `id_pessoa_membro`) compartilhando `pessoa.id` para contagens, agrupamentos e cruzamentos sem colisão de homônimos.
   - Expostos os IDs estruturais `id_projeto` e `id_plano_trabalho` (`vfact_orientacao_bolsa_resolved`) e `id_acao_pai` (`vfact_extensao_acao_resolved`).
   - Em `vfact_projeto_pesquisa_resolved`, `id_grupo_pesquisa` não é exposto (para evitar perda silenciosa em projetos vinculados a múltiplos grupos); os grupos ficam concatenados em `grupos_pesquisa`.
3. **Novos atributos (zero *fan-out* via pré-agregação):**
   - `vfact_extensao_acao_resolved`: `titulo_acao_pai`, `qtd_equipe_execucao`.
   - `vfact_projeto_pesquisa_resolved`: `grupos_pesquisa` (`"Nome (SIGLA)"` com detecção de sigla por palavra inteira), `grupos_externos`, `qtd_pesquisadores_equipe`, `qtd_estudantes_equipe`.
   - `vfact_grupo_pesquisa_membro_resolved`: `linhas_pesquisa`, `instituicoes_parceiras`, `data_situacao`, `data_ultimo_envio`.
4. **Política única de valores ausentes e guardas de coerência:**
   - Textos categóricos sem rótulo específico unificados em `'Não Informado'` (eliminando `'Não Informada'`, `'Campus Não Informado'`, `'Não Especificado'`, `'Não Classificado'`, `'Não Vinculada'` e `NULL` em textos categóricos).
   - Rótulos semânticos próprios preservados/padronizados (`'Recurso Próprio / Sem Fomento'`, `'Recurso Institucional Ifes'`, `'Sem Parceiro Demandante'`, `'Sem Edital Vinculado'`, `'Externo / Não Vinculado'`, `'Sem Ação Vinculante'`, `'Sem Instituição Parceira'`, `'Sem Grupo de Pesquisa Vinculado'`, `'Sem Grupo Externo Vinculado'`, `'Sem Linha de Pesquisa Informada'`).
   - `NULL` real preservado exclusivamente em datas, anos/meses, números/durações (incluindo guarda de data invertida em `duracao_meses`), IDs e campos de cancelamento (`nome_cancelador` e `data_cancelado`) quando `flag_cancelado = 0` (`nome_cancelador` recebe `'Não Informado'` apenas se `flag_cancelado = 1` sem nome).
5. **Integridade da carga ETL e compatibilidade de formato do pacote (`FORMATO = 2`):**
   - `popular_banco.py` deduplica `orientacao` por `id_origem` entre arquivos anuais (`2016..2026.json`), sobrescrevendo campos de estado mutável (`cancelado`, `nome_cancelador`, `data_cancelado`, `modalidade`, `id_financiador`, `valor_bolsa`, `relatorio_enviado`) mesmo quando `None`, e valida unicidade em `validar_sanidade_banco`.
   - `Makefile` (`make db`) dispara `adito-etl cruzar` automaticamente quando houver arquivos em `brutos/` mais novos que `trabalho/pessoas.json`.
   - Como a remoção/renomeação de colunas quebra o contexto da `v0.1.1`, `FORMATO` em `Adito/app/src-tauri/src/dados.rs` foi incrementado de `1` para `2` e gravado em `dados.json`, protegendo instalações antigas e exigindo atualização do `dados.db` no app novo.

---

## 7. Adendo — Revisão v2.2 (Issue #139 / EPIC-21, 30/11/2026)

> A partir da **Issue #139 (`EPIC-21`, `US-SQLITE-06` e `US-SQLITE-07`)**, o contrato analítico em `Adito/scripts/sql/04_fatos_views.sql` passa de **6 para 8 views analíticas** (171 colunas líquidas, cobrindo 58 de 82 tabelas 3FN — 70,7%), mantendo `FORMATO = 2` (requisitos em [novas-views-analiticas.md](../requirements/novas-views-analiticas.md)):

1. **Nova View 7 — `vfact_extensao_equipe_execucao_resolved` (SRC — 16 colunas):**
   - **Grão:** 1 vínculo de pessoa na equipe de execução de uma atividade de extensão (`id_membro_equipe` — 2.461 linhas, zero *fan-out*).
   - **Colunas:** `id_membro_equipe`, `id_acao`, `titulo_acao`, `id_atividade`, `nome_atividade`, `tipo_atividade`, `tipo_acao`, `campus` (pré-agregado `; `), `grande_area`, `id_pessoa_membro`, `nome_membro`, `vinculo`, `papel_membro`, `data_inicio`, `data_fim`, `ano_inicio`.
   - Mantida separada de `vfact_extensao_participacao_resolved` para não distorcer público atendido, carga horária nem taxa de certificação.
2. **Nova View 8 — `vfact_pesquisador_curriculo_resolved` (Lattes — 14 colunas):**
   - **Grão:** 1 pesquisador com currículo Lattes baixado (`WHERE NULLIF(TRIM(pl.id_lattes), '') IS NOT NULL` — 126 linhas na base completa com Lattes; 0 linhas sem erro sem Lattes).
   - **Colunas:** `id_pessoa_pesquisador`, `nome_pesquisador`, `id_lattes` (sem `url_lattes` fixa — URL montada dinamicamente via `rules.md`), `campus`, `instituicao_vinculo`, `titulacao`, `flag_bolsista_produtividade`, `bolsa_produtividade` (`'Sem Bolsa de Produtividade'`), `data_atualizacao_cv`, `grandes_areas` (`; `), `areas_atuacao` (`; `), `linhas_pesquisa` (`; `, `'Sem Linha de Pesquisa Informada'`), `idiomas` (`; `) e `formacoes_academicas` (`; `).
   - **Regra de `formacoes_academicas`:** exclui `ENSINO_MEDIO`, `ENSINO_MEDIO_2O_GRAU`, `GRADUACAO_INTERROMPIDA`, `MESTRADO_INTERROMPIDO` e registros sem curso (exceto `POS_DOUTORADO`, preservado como `POS_DOUTORADO (Instituição)` mesmo sem nome de curso); formata como `Tipo: Curso (Instituição)` omitindo `(Instituição)` quando a instituição iniciar com `(Carga Horária:`, tiver `< 3` caracteres ou estiver vazia, com `ORDER BY` determinístico antes do `GROUP_CONCAT`.
3. **Ajustes de consistência em 2 views existentes:**
   - **`vfact_producao_cientifica_resolved`:** unificada com `vfact_pesquisador_curriculo_resolved` na regra de `campus` e `instituicao_vinculo` via `LEFT JOIN organizacao org_pai ON org_vinc.id_organizacao_pai = org_pai.id`: `instituicao_vinculo` sobe para o pai (`COALESCE(org_pai.nome, org_vinc.nome, 'Não Informado')`, expondo `'Instituto Federal do Espírito Santo'` para campi do Ifes); `campus` retorna o campus real quando filho do Ifes, `'Não Informado'` para Ifes raiz sem campus (sem confundir com outros IFs da Rede Federal) ou sem vínculo, e `'Externo / Não Vinculado'` exclusivamente para instituições externas (incluindo outros IFs do país).
   - **`vfact_extensao_acao_resolved`:** removida a coluna redundante `area_conhecimento` (100% duplicada com `grande_area` no SRC), ficando com 20 colunas.
