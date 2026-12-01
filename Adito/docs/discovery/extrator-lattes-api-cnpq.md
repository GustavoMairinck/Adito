# Discovery — Correção do Extrator Lattes via Nova API Pública do CNPq (Issue #143)

**Status:** PROBLEM_READY
**Classificacao de Processo:** NORMAL PROCESS
**Origem:** hibrido (Issue #143 + investigação no código e na nova API pública do CNPq em 30/11/2026)

## Intent
Restaurar o funcionamento completo e confiável do extrator de currículos Lattes no ETL do Adito (`make etl-lattes` / `adito-etl lattes`), substituindo o fluxo quebrado baseado em `scriptLattes`/Playwright pelo consumo direto da nova API pública do CNPq lançada em 27/11/2026, para voltar a alimentar `brutos/lattes/`, o cruzamento de pessoas (`trabalho/pessoas.json`) e o banco `dados.db` sem quebrar nenhuma view analítica.

## Problem
O extrator do Lattes (`Adito/etl/src/adito_etl/fontes/lattes/download.py`) está totalmente inoperante e não consegue mais baixar nenhum currículo a partir de `Adito/etl/entradas/lattes.csv`:
- Em 27/11/2026, o CNPq mudou o redirecionamento de `http://lattes.cnpq.br/<id16>` do portal legado (`buscatextual.cnpq.br/buscatextual/visualizacv.do?id=<id10>`) para a nova SPA Angular gov.br `https://busca-cv-lattes.cnpq.br/curriculo/<id16>`.
- O `scriptLattes v0.8.0` (Playwright/Chromium), usado pelo `download.py`, tenta extrair o parâmetro `?id=<id10>` da URL redirecionada; sem esse parâmetro, o robô falha silenciosamente e encerra com `"scriptLattes não gravou o currículo <id16>"`.
- Além disso, o portal legado `buscatextual.cnpq.br/preview.do` exige o `id10` (ausente em `lattes.csv`) e aciona `grecaptcha.execute`, tornando insustentável manter o fluxo legado.

## Users / Stakeholders relevantes
- **Equipe de dados / mantenedores do ETL:** executam `make etl-lattes`, `make etl-cruzar`, `make db` e `make publicar-dados` para atualizar o `dados.db` semanalmente.
- **Usuários finais do Adito (pesquisadores, gestores, pró-reitorias do IFES):** consultam produção científica (`vfact_producao_cientifica_resolved`), formação, orientações, bancas, eventos e cruzamentos de pesquisadores no Chat, Dashboard e Explorar dados.

## Current Situation
- `Adito/etl/entradas/lattes.csv` fornece `nome,lattes_id` (ID de 16 dígitos).
- `download.py` aplica monkey-patch em `scriptLattes.baixaLattes`, baixa HTMLs via Playwright/Chromium, roda `executar_scriptLattes(..., somente_json=True)`, enriquece financiadores de orientações via `financiadores.py` e passa por `converter.py` (`colunas.py` + `sem_contato` + `pii.sanitizar`) para gerar `brutos/lattes/<id16>.json`.
- **Descoberta técnica validada ao vivo (30/11/2026):** a nova Plataforma Lattes expõe a API REST pública oficial `https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...`, **sem login e sem reCAPTCHA** para leitura por `id16` (o reCAPTCHA v3 `X-Busca-Token` é exigido apenas na busca textual `busca-curriculo/cv-list`).
- Todos os dados consumidos pelo Adito estão acessíveis com `HTTP 200 OK`:
  - **Endpoints JSON:** `/estrutura` (`DADOS-GERAIS`, `ATUACAO-PROFISSIONAL`, `DATA-ATUALIZACAO`, `NUMERO-IDENTIFICADOR`), `/secoes/has-content` (mapa de seções presentes no CV), `/producao` (e `/producao/paginado`), `/orientacoes`, `/bancas`, `/eventos`, `/patentes`, `/inovacao`, `/educacao-popularizacao`.
  - **Endpoints XML canônico (`Accept: application/xml`):** `/secao.xml?secao=<slug>` para `formacao`, `atuacoes` (incluindo vínculos, projetos de pesquisa/extensão/desenvolvimento com integrantes/financiadores e linhas de pesquisa), `areas-atuacao`, `idiomas`, `premios-titulos` e `enderecos`.
- O restante do pipeline (`Adito/etl/src/adito_etl/cruzamento/leitores.py` e `Adito/scripts/popular_banco.py`) depende exclusivamente do contrato JSON em `brutos/lattes/<id16>.json`.

## Desired Outcome
- `make etl-lattes` e `adito-etl lattes` voltam a baixar, mapear, sanitizar e gravar currículos reais em `Adito/etl/brutos/lattes/<id16>.json` usando apenas `httpx` (sem Playwright nem `scriptLattes` no download), de forma significativamente mais rápida, determinística e resiliente.
- O contrato JSON de `brutos/lattes/<id16>.json` permanece 100% compatível com `cruzamento/leitores.py`, `popular_banco.py` e as 6 views analíticas (`vfact_producao_cientifica_resolved` etc.).
- Erros de rede, rate-limit ou currículos indisponíveis são tratados com retries controlados e log claro sem travar a execução nem corromper arquivos já gravados.

## Success Criteria
- Causa raiz documentada e validada (`lattes.cnpq.br/<id16>` → `busca-cv-lattes.cnpq.br/curriculo/<id16>` + nova API pública `busca-cv-lattes-api.cnpq.br`).
- `adito-etl lattes` (e `make etl-lattes`) extrai currículos reais de `Adito/etl/entradas/lattes.csv` via `httpx`, gerando `brutos/lattes/<id16>.json` no formato esperado por `colunas.py`, `leitores.py` e `popular_banco.py`.
- Zero vazamento de PII (telefones/fax/ramal removidos de `endereco_profissional`, e-mails/CPFs sanitizados via `pii.sanitizar`, `make etl-pii` limpo).
- `make etl-cruzar`, `make db`, `make test-etl` e `make test-core` executam com sucesso, populando `vfact_producao_cientifica_resolved` e demais tabelas Lattes sem quebrar views ou testes.
- Falha em um currículo (ex.: 404, 5xx após retries, payload inválido) é isolada, registrada em `exe.falha()` e preserva eventual JSON anterior em `brutos/lattes/`; a execução só falha se 0 currículos forem extraídos.
- `Adito/etl/tests/test_lattes.py` atualizado e passando 100% offline com fixtures anonimizadas da nova API.

## Scope

### IN
- Novo cliente HTTP (`httpx`) para a API pública do CNPq (`busca-cv-lattes-api.cnpq.br`) com suporte a `/estrutura`, `/secoes/has-content`, endpoints JSON (`/producao` / `/producao/paginado`, `/orientacoes`, `/bancas`, `/eventos`, `/patentes`, `/inovacao`) e XML (`/secao.xml?secao=...`).
- Mapeador/normalizador dos payloads JSON + XML da nova API para o contrato exato de `brutos/lattes/<id16>.json` (`colunas.SECOES` + `colunas.INFORMACOES_PESSOAIS`), preservando `sem_contato` e `pii.sanitizar`.
- Resiliência: retry com backoff exponencial em `timeout`/`429`/`5xx`, concorrência controlada (`--workers`), falha isolada por currículo e gravação atômica (preservando arquivo anterior em caso de falha).
- Remoção da dependência de `scriptLattes`/Playwright no fluxo principal (`adito-etl lattes`), mantendo `pyproject.toml` / `Makefile` compatíveis com `make setup` e preservando `adito-etl lattes-converter` (`converter.py`) para JSONs legados.
- Atualização de `Adito/etl/tests/test_lattes.py` com fixtures offline da nova API e validação real ponta a ponta (`make etl-lattes`, `make etl-cruzar`, `make db`, `make etl-pii`, `make test-etl`, `make test-core`).
- Atualização de `Adito/docs/product_backlog.md` (`EPIC-20`) e da documentação do ETL (`Adito/etl/README.md`) se necessário.

### OUT
- Alteração do schema SQLite 3FN ou das 6 views analíticas (`04_fatos_views.sql`).
- Redesenho do formato de `brutos/lattes/<id16>.json` ou mudanças em `popular_banco.py` / `cruzamento/leitores.py` (salvo eventual correção pontual caso um campo legítimo da nova API exija ajuste mínimo e compatível).
- Busca textual de currículos no CNPq por nome (`busca-curriculo/cv-list`, que exige reCAPTCHA v3) ou qualquer mecanismo de contorno de CAPTCHA.
- Alterações no fork externo `ifesserra-lab/scriptLattes`.

### LATER
- Remoção definitiva do subcomando legado `adito-etl lattes-converter` e de `financiadores.py` (parsing HTML do `scriptLattes`) após a equipe não depender mais de acervos JSON antigos.
- Extração incremental baseada em `DATA-ATUALIZACAO` de `/estrutura` (pular re-download das demais seções quando a data de atualização do CV não mudou).

## Constraints / Feasibility
- **Zero novas dependências externas:** usar apenas `httpx` (já em `pyproject.toml`) e `xml.etree.ElementTree` (stdlib Python) / `beautifulsoup4` (já em `pyproject.toml`).
- **LGPD / Anti-PII:** manter obrigatoriamente a lista branca de `colunas.py`, remoção de telefone/fax/ramal em `endereco_profissional` e `pii.sanitizar()` em todo JSON gravado; nunca persistir HTML/XML bruto nem payloads não filtrados ao final da execução.
- **Compatibilidade de ambiente:** `make setup` em `Makefile:292` passa `[sigpesq,cnpq,lattes,infisical,dev]` — o extra `lattes` em `pyproject.toml` deve permanecer válido (vazio) ou atualizado em sincronia com o `Makefile` para não quebrar instalações novas.
- **Política de uso responsável da API pública:** concorrência baixa por padrão (`workers=3`), timeouts definidos e respeito a `Retry-After` / backoff em `429`/`5xx`, sem nunca interagir com endpoints protegidos por CAPTCHA.

## Assumptions
- `[ASSUMPTION]` A API pública `https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...` permanecerá acessível sem autenticação/CAPTCHA para leitura de currículos públicos pelo ID de 16 dígitos.
- `[ASSUMPTION]` Quando um currículo tiver muitas produções, o endpoint `/producao` (ou `/producao/paginado` se houver paginação/limite) entrega todas as produções bibliográficas, técnicas e artísticas sem truncamento silencioso — verificaremos na implementação se `/producao` retorna lista completa ou se `/producao/paginado` é necessário.
- `[ASSUMPTION]` `bolsa_produtividade` (campo opcional em `informacoes_pessoais`) e eventuais subcampos secundários que não existam na nova API podem ficar ausentes/`None` sem impactar `popular_banco.py` nem `vfact_producao_cientifica_resolved` (serão explicitamente auditados e documentados).

## Risks
- **Mudança ou rate-limit na API nova do CNPq:** por ser um lançamento recente (27/11/2026), o CNPq pode ajustar rotas, nomes de campos ou aplicar rate-limit mais rígido → mitigação: URL base configurável via env (`LATTES_API_URL`), backoff exponencial, `User-Agent` claro e tratamento tolerante a campos opcionais.
- **Diferenças sutis de taxonomia em `producao` / `orientacoes` / `bancas`:** os rótulos de `tipoProducao`/`subTipoproducao` da API nova precisam mapear exatamente para as chaves de `Carregador.PRODUCOES` em `popular_banco.py:851-869` (ex.: `artigos_periodicos`, `artigos_aceitos`, `trabalhos_completos_congressos`, `softwares_sem_patente`, `patentes_registros`) para não zerar contagens em `vfact_producao_cientifica_resolved` → mitigação: auditar payloads reais de múltiplos pesquisadores de `entradas/lattes.csv` comparando contra os JSONs anteriores de `brutos/lattes/` (já existentes localmente de 12/11/2026!).
- **Regressão em `make setup`:** remover o extra `lattes` sem ajustar o `Makefile` quebraria o `pip install` → mitigação: atualizar `pyproject.toml` e `Makefile` em sincronia (ou manter `lattes = []`).

## Open Questions
- `[BLOCKING? nao]` Vale manter `lattes = []` em `pyproject.toml` (para não quebrar scripts/comandos antigos que chamem `pip install -e '.[lattes]'`) além de atualizar `Makefile`? (Proposta inicial: sim, manter `lattes = []` como alias vazio compatível.)

## Review & Adjust

- [x] Usuario revisou a proposta completa
- [x] Alteracoes solicitadas foram incorporadas
- [x] Decisoes relevantes foram confirmadas
- [x] Nao existem perguntas bloqueantes abertas

### User adjustments
- Aprovado sem alterações em 30/11/2026 (mantendo `lattes = []` em `pyproject.toml`).

## Gate G0 — PROBLEM READY

**Status:** APPROVED

**Aprovado pelo usuario:** sim
