# Requirements — Correção do Extrator Lattes via Nova API Pública do CNPq (Issue #143)

**Status:** REQUIREMENTS_READY
**Discovery de origem:** `Adito/docs/discovery/extrator-lattes-api-cnpq.md`
**Classificacao de Processo:** NORMAL PROCESS

## Intent Summary
Substituir o download quebrado baseado em `scriptLattes`/Playwright por um cliente HTTP próprio em `httpx` contra a nova API pública do CNPq (`busca-cv-lattes-api.cnpq.br`), preservando 100% do contrato JSON de `Adito/etl/brutos/lattes/<id16>.json`, as garantias de LGPD/anti-PII, a resiliência a falhas individuais e a integridade ponta a ponta até o `dados.db` e suas 6 views analíticas.

## Functional Requirements
- **FR01** — Ler a lista de pesquisadores (`nome,lattes_id`) de `Adito/etl/entradas/lattes.csv` (ou `--lista`), mantendo deduplicação por `id_lattes` de 16 dígitos, aviso de linhas inválidas e suporte aos parâmetros `--max` e `--workers` em `adito-etl lattes` / `make etl-lattes`.
- **FR02** — Consultar os endpoints públicos da nova API do CNPq (`https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...`, URL base configurável via `LATTES_API_URL`) usando `httpx`:
  - `/estrutura` (dados gerais, atualização do CV e lista de seções);
  - `/secoes/has-content` para consultar apenas as seções efetivamente presentes no currículo;
  - endpoints JSON (`/producao` — ou `/producao/paginado` caso haja paginação/truncamento —, `/orientacoes`, `/bancas`, `/eventos`, `/patentes`, `/inovacao`);
  - endpoints XML canônico (`Accept: application/xml` em `/secao.xml?secao=<slug>` para `formacao`, `atuacoes`, `areas-atuacao`, `idiomas`, `premios-titulos` e `enderecos`).
- **FR03** — Mapear os payloads JSON e XML da nova API para o contrato exato esperado em `Adito/etl/brutos/lattes/<id16>.json`, cobrindo todas as seções de `colunas.SECOES` e `colunas.INFORMACOES_PESSOAIS` consumidas por `cruzamento/leitores.py` e `Adito/scripts/popular_banco.py`:
  - `informacoes_pessoais` (`id_lattes`, `nome_completo`, `nome_citacoes`, `atualizacao_cv`, `url`, `texto_resumo`, `endereco_profissional` e `bolsa_produtividade` quando presente);
  - `formacao_academica` (tipo/nível + curso, `nome_instituicao`, `ano_inicio`, `ano_conclusao`, `descricao` com título/orientador/coorientador quando disponível);
  - `atuacao_profissional`, `projetos_pesquisa`, `projetos_extensao`, `projetos_desenvolvimento` (com `integrantes` + `papel` e `financiadores` + `tipo_apoio`) e `linhas_de_pesquisa`;
  - `areas_de_atuacao` (`grande_area`, `area`, `subarea`, `especialidade`), `idiomas` e `premios_titulos`;
  - `producao_bibliografica`, `producao_tecnica`, `producao_artistica` e `patentes_registros` alinhados exatamente às chaves de `Carregador.PRODUCOES` e patentes/softwares com patente em `popular_banco.py`;
  - `orientacoes` (`em_andamento` / `concluidas` por modalidade, incluindo `titulo`, `orientando`, `instituicao`, `ano_inicio`, `ano_conclusao`, `tipo_trabalho` e `financiador` quando disponível);
  - `bancas` (por modalidade, com `aluno`, `titulo_trabalho`, `ano`, `curso`, `universidade`, `descricao`) e `eventos` (`participacoes` / `organizacoes`).
- **FR04** — Aplicar a mesma filtragem e sanitização LGPD/anti-PII existente (`colunas.py`, `converter.filtrar_curriculo`, `sem_contato` para remover telefone/fax/ramal de `endereco_profissional`, remoção de chaves pessoais e `pii.sanitizar`) antes de gravar cada arquivo em `brutos/lattes/<id16>.json`.
- **FR05** — Implementar política de resiliência e tratamento de erros por currículo:
  - retry com backoff exponencial (respeitando `Retry-After` quando presente) para erros transitórios (`timeout`, `429`, `5xx`, falhas de conexão);
  - falha em um currículo (`404`, currículo vazio/sem nome, erro de payload ou falha após retries) registrada com mensagem clara em `exe.falha(f"lattes:{ident}", exc)` e log, sem interromper os demais currículos da lista;
  - encerramento com erro (`RuntimeError`) apenas se nenhum currículo válido for gravado (`0` sucessos);
  - gravação atômica por currículo, preservando eventual arquivo anterior em `brutos/lattes/<id16>.json` se a atualização daquele currículo falhar.
- **FR06** — Remover a dependência de `scriptLattes` e Playwright do fluxo principal `adito-etl lattes`, mantendo o extra `lattes = []` em `Adito/etl/pyproject.toml` para compatibilidade com `make setup` e preservando o subcomando `adito-etl lattes-converter` (`converter.py`) para conversão offline de JSONs legados.
- **FR07** — Atualizar `Adito/etl/tests/test_lattes.py` com testes automatizados 100% offline usando fixtures anonimizadas da nova API (JSON + XML), validando mapeamento completo, paginação (se aplicável), sanitização PII, retries/backoff, isolamento de falhas e preservação de arquivo anterior; e atualizar `Adito/etl/README.md` se necessário.

## Business / Domain Rules
- **BR01 (Compatibilidade do contrato bruto):** o JSON gravado em `Adito/etl/brutos/lattes/<id16>.json` deve permanecer 100% compatível com `Adito/etl/src/adito_etl/cruzamento/leitores.py` e `Adito/scripts/popular_banco.py`, sem exigir mudanças nas 6 views analíticas (`04_fatos_views.sql`).
- **BR02 (LGPD / Anti-PII):** nenhum CPF, e-mail em claro, telefone, fax, ramal ou celular pode persistir em `brutos/lattes/`; `make etl-pii` deve encerrar limpo e nenhum payload bruto/XML temporário pode permanecer em disco após o término da execução.
- **BR03 (Zero bypass de CAPTCHA):** o extrator deve consultar exclusivamente os endpoints públicos de leitura por `id16` da API do CNPq e nunca interagir com rotas protegidas por reCAPTCHA (`busca-curriculo/cv-list` ou `buscatextual.cnpq.br/preview.do`).
- **BR04 (Transparência sobre lacunas da fonte):** se algum campo ou subseção secundária não for exposto pela nova API do CNPq, ele deve ficar ausente/vazio conforme o contrato (nunca inventado ou preenchido com valor falso como `sexo="Masculino"`) e documentado explicitamente.
- **BR05 (Validação de currículo real):** currículos sem `nome_completo` ou sem `id_lattes` de 16 dígitos não podem ser gravados em `brutos/lattes/`.

## Non-Functional Requirements
- **NFR01 (Zero novas dependências externas):** utilizar exclusivamente `httpx` (já em `Adito/etl/pyproject.toml`), `xml.etree.ElementTree` (stdlib) e dependências já presentes no pacote.
- **NFR02 (Uso responsável da API pública):** concorrência controlada (`workers=3` por padrão, configurável via `--workers`), timeouts explícitos (`LATTES_TIMEOUT_S`), tentativas configuráveis (`LATTES_TENTATIVAS`, `LATTES_ESPERA_S`) e cabeçalho `User-Agent` identificável.
- **NFR03 (Desempenho):** extração de uma lista de ~12 currículos deve concluir em segundos (substituindo minutos do Chromium/Playwright), sem vazamento de conexões (`httpx.Client` gerenciado em `with`).
- **NFR04 (Testabilidade offline):** `pytest` em `Adito/etl/tests/test_lattes.py` deve rodar 100% sem acesso à internet (mock de transporte `httpx.MockTransport` + fixtures JSON/XML).
- **NFR05 (Rastreabilidade e logs):** registrar no `Execucao` contagens claras (`curriculos_listados`, `curriculos`, `valores_mascarados`, falhas por ID) e progresso legível no log padrão.

## User Scenarios

### Main flow
1. Desenvolvedor/equipe executa `make etl-lattes` (ou `adito-etl lattes --max 5`).
2. O extrator lê `Adito/etl/entradas/lattes.csv`, valida os IDs de 16 dígitos e remove duplicatas.
3. Para cada ID (com até `workers` concorrentes), o cliente `httpx` consulta `/estrutura`, `/secoes/has-content`, os endpoints JSON e `/secao.xml?secao=...` presentes.
4. O mapeador converte os payloads para o formato `brutos/lattes/<id16>.json`, aplica `filtrar_curriculo` + `pii.sanitizar` e grava atomicamente em `brutos/lattes/<id16>.json`.
5. Ao final, a equipe executa `make etl-cruzar`, `make db`, `make etl-pii`, `make test-etl` e `make test-core`, obtendo `dados.db` atualizado com `vfact_producao_cientifica_resolved` populada.

### Alternative / Error / Edge cases
- **Currículo inexistente (`HTTP 404`) ou resposta vazia (`204`):** falha registrada em `exe.falha("lattes:<id>", ...)` com motivo claro; demais currículos continuam normalmente; se havia JSON antigo em `brutos/lattes/<id>.json`, ele é preservado.
- **Oscilação / rate-limit (`HTTP 429` ou `503`/timeout):** retry automático com backoff exponencial (respeitando `Retry-After`) até `LATTES_TENTATIVAS`; se ainda falhar, isola o currículo sem derrubar o lote.
- **Seção ausente no currículo (`has-content` retorna `false` ou `secao.xml` retorna `204`):** não dispara requisição desnecessária / trata `204` como seção vazia sem erro.
- **Todos os currículos falham (ex.: API fora do ar ou sem rede):** `exe.falha` registra os erros e `extrair_lattes` lança `RuntimeError` indicando que nenhum currículo foi extraído.
- **Currículo com muitas produções:** verificar se `/producao` retorna todas as produções ou se precisa iterar `/producao/paginado` para não perder obras.
- **Conversão offline legada:** `adito-etl lattes-converter --de <pasta>` continua funcionando normalmente com JSONs antigos do `scriptLattes`.

## Business / Domain Context
- A base do Adito cruza 4 fontes acadêmicas (SRC, SigPesq, CNPq/DGP e Lattes). O Lattes é a fonte primária de produção científica (`vfact_producao_cientifica_resolved`), formação acadêmica (`formacao_academica`, titulação do pesquisador), atuação profissional, projetos Lattes, orientações Lattes, bancas, eventos, áreas de atuação, idiomas e prêmios.
- A pasta local `Adito/etl/brutos/lattes/` já possui JSONs de referência extraídos em 12/11/2026 para os mesmos pesquisadores de `entradas/lattes.csv`, permitindo comparação direta de paridade após a migração.

## Technical Context & Constraints
- **Módulos afetados:** `Adito/etl/src/adito_etl/fontes/lattes/` (`download.py`, novo cliente/mapeador ex. `api_cnpq.py` / `mapeador.py`, `colunas.py`, `converter.py`), `Adito/etl/pyproject.toml`, `Adito/etl/tests/test_lattes.py`, `Adito/etl/README.md` (se necessário).
- **Consumidores intactos (validação obrigatória):** `Adito/etl/src/adito_etl/cruzamento/leitores.py`, `Adito/scripts/popular_banco.py`, `Adito/scripts/sql/04_fatos_views.sql`, `Makefile`.
- **Nível ScrumAIDev:** Nível 1 (sem Spec/Contract/BDD governado adicional).

## Quality Attributes
- **Confiabilidade:** tolerância a falhas parciais + escrita atômica + retries com backoff.
- **Manutenibilidade:** separação clara entre cliente HTTP (rede/retries), mapeador de payloads CNPq → contrato bruto (função pura facilmente testável) e orquestração/gravação.
- **Segurança / Privacidade:** filtragem por lista branca (`colunas.py`) + sanitização PII obrigatória antes de tocar em disco.
- **Testabilidade:** `httpx.MockTransport` para testar toda a pilha HTTP/retry/mapeamento sem depender da rede.

## Assumptions
- **A01** — A API pública `https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...` permanecerá aberta para leitura de currículos públicos pelo `id16`.
- **A02** — Durante a implementação da US-1, será verificado empiricamente com os 12 IDs reais de `entradas/lattes.csv` se `/producao` já devolve a lista completa ou se `/producao/paginado` é necessário para currículos extensos.
- **A03** — O extra `lattes = []` permanece declarado como lista vazia em `Adito/etl/pyproject.toml` para preservar retrocompatibilidade de `make setup` e comandos antigos (`pip install -e '.[lattes]'`).

## Out of Scope
- Alteração de schema SQLite ou das 6 views analíticas (`04_fatos_views.sql`).
- Busca por nome na nova API do CNPq (`busca-curriculo/cv-list`) ou qualquer interação com reCAPTCHA.
- Alteração do fork externo `ifesserra-lab/scriptLattes`.
- Extração incremental por `DATA-ATUALIZACAO` (fica para LATER).

## Open Questions
- Nenhuma pergunta bloqueante aberta.

## Key Decisions Proposed
- **KD01:** Substituir `scriptLattes`/Playwright por cliente próprio em `httpx` + mapeador JSON/XML puro em `Adito/etl/src/adito_etl/fontes/lattes/` (zero novas dependências).
- **KD02:** Manter 100% do contrato atual de `brutos/lattes/<id16>.json` (sem alterar `leitores.py`, `popular_banco.py` nem `04_fatos_views.sql`).
- **KD03:** Separar cliente HTTP (`api_cnpq.py` ou similar) e mapeamento puro (`mapeador.py`) para permitir testes unitários 100% offline com `httpx.MockTransport` e fixtures anonimizadas.
- **KD04:** Manter `lattes = []` em `pyproject.toml` e preservar `adito-etl lattes-converter` (`converter.py`) para compatibilidade legada.
- **KD05:** Usar `gravar_json` de forma atômica (arquivo temporário + `os.replace`) para nunca corromper ou sobrescrever um JSON anterior em caso de falha.

## Review & Adjust

O usuario pode **aprovar, editar, adicionar, remover ou reclassificar** qualquer requisito/regra antes do gate.

- [x] Proposta completa apresentada ao usuario
- [x] Ajustes solicitados incorporados
- [x] IDs estabilizados depois da revisao
- [x] Nenhuma pergunta bloqueante aberta

### User adjustments
- Aprovado sem alterações em 30/11/2026.

## Gate G1 — REQUIREMENTS READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
