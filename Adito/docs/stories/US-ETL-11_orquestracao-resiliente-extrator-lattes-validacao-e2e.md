# User Story: [US-ETL-11] Orquestração resiliente de `adito-etl lattes` sem `scriptLattes`/Playwright, gravação atômica e validação ponta a ponta no `dados.db`

**Epic:** EPIC-20 — Correção do Extrator Lattes via Nova API Pública do CNPq (Issue #143)
**GitHub Epic Issue:** -
**GitHub US Issue:** #143
**Prioridade:** 🔴 Alta (Vertical Slice 2)
**Story Points:** 3
**Sprint:** -
**Status:** 🔍 Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** operador da carga de dados do Adito
**Eu quero** executar `make etl-lattes` com resiliência a falhas de rede/currículos indisponíveis e sem depender de `scriptLattes`/Playwright
**Para que** o pipeline completo (`make etl-lattes` → `make etl-cruzar` → `make db`) atualize o `dados.db` e a view `vfact_producao_cientifica_resolved` de forma rápida, segura e sem travar quando um currículo falhar

### Contexto Adicional

Com o cliente `httpx` e o mapeador prontos na `US-ETL-10`, esta story conecta o fluxo principal (`download.py` / `adito-etl lattes` / `make etl-lattes`), adiciona política de retry com backoff exponencial, isolamento de falhas por currículo e gravação atômica, remove `scriptLattes`/Playwright do download principal (mantendo compatibilidade de `make setup` e do comando legado `adito-etl lattes-converter`) e executa a validação ponta a ponta real no `dados.db`.

Origem: [discovery/extrator-lattes-api-cnpq.md](../discovery/extrator-lattes-api-cnpq.md) e [requirements/extrator-lattes-api-cnpq.md](../requirements/extrator-lattes-api-cnpq.md) (`FR01`, `FR05`–`FR07`, `BR01`, `BR02`, `NFR02`, `NFR05`, `A03`, `KD04`, `KD05`).

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Orquestração sem `scriptLattes`/Playwright):** `extrair_lattes` em `Adito/etl/src/adito_etl/fontes/lattes/download.py` lê `entradas/lattes.csv` (`--lista`, `--max`, `--workers`, padrão `workers=3`), chama o novo cliente/mapeador `httpx` (sem importar `scriptLattes` nem Playwright) e registra contagens claras em `Execucao` (`curriculos_listados`, `curriculos`, `valores_mascarados`, falhas por ID).
- [x] **Criterio 2 (Resiliência, retries e falha isolada):** erros transitórios (`timeout`, `HTTP 429`, `5xx`, erro de conexão) sofrem retry com backoff exponencial (respeitando `Retry-After` quando presente, configurável por `LATTES_TENTATIVAS` e `LATTES_ESPERA_S`); falha definitiva em um currículo (`404`, indisponível, erro de payload ou após retries) é registrada em `exe.falha(f"lattes:{ident}", exc)` e no log sem interromper os demais currículos; a execução falha com `RuntimeError` apenas se `0` currículos forem gravados.
- [x] **Criterio 3 (Gravação atômica e limpeza):** cada arquivo em `Adito/etl/brutos/lattes/<id16>.json` é gravado atomicamente (arquivo temporário + `os.replace`), preservando eventual arquivo anterior caso a extração daquele currículo falhe; nenhum XML ou payload bruto temporário permanece em disco ao final da execução.
- [x] **Criterio 4 (Dependências e compatibilidade legada):** `Adito/etl/pyproject.toml` remove `scriptLattes` mantendo o extra `lattes = []` compatível com `make setup`; o subcomando `adito-etl lattes-converter` (`converter.py`) continua funcionando para JSONs legados.
- [x] **Criterio 5 (Testes de resiliência offline):** `Adito/etl/tests/test_lattes.py` valida retry/backoff em `429` (com `Retry-After`) e `503`, isolamento de `404` sem travar demais currículos, preservação de JSON anterior em caso de falha e `RuntimeError` quando todos falham.
- [x] **Criterio 6 (Validação ponta a ponta real + docs):** execução bem-sucedida sobre `Adito/etl/entradas/lattes.csv` de `make etl-lattes`, `make etl-cruzar`, `make db`, `make etl-pii` (zero PII), `make test-etl`, `make test-core` e verificação de `vfact_producao_cientifica_resolved` no `dados.db`; `Adito/etl/README.md` atualizado refletindo a nova extração via API pública do CNPq.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Orquestração interna de CLI/ETL com validação completa por testes automatizados e carga real em `dados.db`.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec governada; comportamento observável de CLI/resiliência está especificado nos Requirements (`FR05`–`FR07`, `NFR02`, `NFR05`).
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract governado; preserva interface CLI (`adito-etl lattes`) e contrato bruto `brutos/lattes/<id16>.json`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/etl/src/adito_etl/fontes/lattes/download.py`, `Adito/etl/src/adito_etl/comum.py` (se necessário para `gravar_json` atômico), `Adito/etl/pyproject.toml`, `Adito/etl/tests/test_lattes.py`, `Adito/etl/README.md`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `download.py`, `comum.py` (verificar se `gravar_json` já é atômico), `pyproject.toml`, `test_lattes.py`, `Adito/etl/README.md`.
- **APIs necessarias:** Cliente implementado em `US-ETL-10`.
- **Database changes:** Nenhuma; validação de carga em `dados.db` via `make db`.
- **Referencias do modelo de dados:** `Adito/scripts/popular_banco.py` e `Adito/scripts/sql/04_fatos_views.sql` (`vfact_producao_cientifica_resolved`).
- **Erros observaveis esperados:** log claro por currículo falho (`lattes:<id>: HTTP 404 / timeout / ...`), resumo em `Execucao`, `RuntimeError("nenhum currículo baixado")` apenas se todos falharem.

### Dependencias

- [ ] `US-ETL-10` concluída.

### Consideracoes de Performance

- Pool de threads limitado a `workers` (padrão 3) compartilhando cliente HTTP de forma segura (ou 1 `httpx.Client` por worker/pool com limites) e backoff exponencial em `429`/`5xx` para não sobrecarregar a API pública do CNPq.

---

## Plano de Testes

### Testes Unitarios

- [ ] Retry com backoff em `HTTP 429` (honrando `Retry-After`) e `HTTP 503`/timeout até sucesso.
- [ ] Isolamento de erro em um currículo (`HTTP 404`) enquanto os demais da lista são gravados normalmente.
- [ ] Preservação de arquivo anterior em `brutos/lattes/<id>.json` quando a nova tentativa falha.
- [ ] Falha da execução (`RuntimeError`) quando todos os currículos falham (`0` gravados).
- [ ] Retrocompatibilidade de `adito-etl lattes-converter` preservada.

### Testes de Integracao

- [ ] `make etl-lattes` sobre `Adito/etl/entradas/lattes.csv` (12 pesquisadores reais).
- [ ] `make etl-pii` sem ocorrências de PII em `brutos/lattes/`.
- [ ] `make etl-cruzar` + `make db` + consulta à view `vfact_producao_cientifica_resolved`.
- [ ] `make test-etl` e `make test-core` verdes.

### Testes de Contract

- [ ] N/A

### Testes Manuais

- [ ] Verificar logs gerados no terminal durante `make etl-lattes` (progresso, contagens e ausência de stacktraces ruidosos para falhas isoladas).

### BDD / Cenarios de Comportamento

- [ ] N/A

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Refatorar `download.py` para usar o cliente/mapeador da `US-ETL-10`, retries com backoff, falha isolada e gravação atômica (verificando `gravar_json` em `comum.py`).
- [x] **[TASK-002]** Atualizar `Adito/etl/pyproject.toml` (`lattes = []`) e `Adito/etl/README.md`.
- [x] **[TASK-003]** Adicionar testes de resiliência, isolamento de falhas e preservação de arquivo anterior em `Adito/etl/tests/test_lattes.py`.
- [x] **[TASK-004]** Executar validação ponta a ponta real (`make etl-lattes`, `make etl-pii`, `make etl-cruzar`, `make db`, `make test-etl`, `make test-core`) e auditar `vfact_producao_cientifica_resolved`.

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Testes unitarios e ponta a ponta passando
- [x] `make etl-pii` limpo
- [x] Documentacao atualizada (`Adito/etl/README.md` e status no backlog)
