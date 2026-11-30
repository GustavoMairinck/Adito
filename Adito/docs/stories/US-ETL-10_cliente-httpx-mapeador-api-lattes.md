# User Story: [US-ETL-10] Cliente `httpx` da nova API pública do CNPq e mapeador JSON/XML para `brutos/lattes/<id16>.json`

**Epic:** EPIC-20 — Correção do Extrator Lattes via Nova API Pública do CNPq (Issue #143)
**GitHub Epic Issue:** -
**GitHub US Issue:** #143
**Prioridade:** 🔴 Alta (Vertical Slice 1)
**Story Points:** 5
**Sprint:** -
**Status:** 🔍 Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** mantenedor do ETL do Adito
**Eu quero** buscar e mapear os dados públicos de um currículo Lattes diretamente da nova API REST/XML do CNPq via `httpx`
**Para que** o JSON gerado mantenha 100% de compatibilidade com o formato filtrado e sanitizado de `brutos/lattes/<id16>.json`, sem depender de `scriptLattes` nem Playwright

### Contexto Adicional

Desde 27/11/2026, `http://lattes.cnpq.br/<id16>` redireciona para a nova SPA Angular `https://busca-cv-lattes.cnpq.br/curriculo/<id16>` (sem `?id=<id10>`), quebrando o `scriptLattes v0.8.0` (Playwright). A nova plataforma consome a API REST pública oficial `https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...` sem login nem reCAPTCHA para leitura por `id16` (o reCAPTCHA v3 `X-Busca-Token` é exigido apenas na busca textual `busca-curriculo/cv-list`).

Origem: [discovery/extrator-lattes-api-cnpq.md](../discovery/extrator-lattes-api-cnpq.md) e [requirements/extrator-lattes-api-cnpq.md](../requirements/extrator-lattes-api-cnpq.md) (`FR02`–`FR04`, `FR07`, `BR01`–`BR05`, `NFR01`, `NFR03`, `NFR04`, `A01`, `A02`, `KD01`–`KD03`).

### Pontos de Esclarecimento

Nenhum ponto bloqueante pendente. (Durante a implementação, confirmar empiricamente com os 12 IDs reais de `entradas/lattes.csv` se `/producao` já retorna a lista completa ou se `/producao/paginado` é necessário para currículos extensos — `A02`.)

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Cliente HTTP público sem CAPTCHA):** cliente em `httpx` (URL base configurável via `LATTES_API_URL`, `User-Agent` identificável, zero novas dependências externas) consulta `/estrutura`, `/secoes/has-content`, os endpoints JSON (`/producao`, `/orientacoes`, `/bancas`, `/eventos`, `/patentes` — `/producao` confirmado sem truncamento e `/inovacao` dispensado por retornar apenas subconjunto redundante de `/patentes` + projetos já obtidos no XML `atuacoes`) e os endpoints XML canônico (`Accept: application/xml` em `/secao.xml?secao=<slug>` para `formacao`, `atuacoes`, `areas-atuacao`, `idiomas`, `premios-titulos` e `enderecos`) somente quando indicados como presentes, tratando `HTTP 204` como seção vazia.
- [x] **Criterio 2 (Zero bypass de CAPTCHA):** nenhum endpoint protegido por reCAPTCHA (`busca-curriculo/cv-list` ou `buscatextual.cnpq.br/preview.do`) é acessado.
- [x] **Criterio 3 (Paridade de contrato JSON com o pipeline):** mapeador puro converte payloads JSON + XML para todas as seções de `colunas.SECOES` e `colunas.INFORMACOES_PESSOAIS` esperadas por `cruzamento/leitores.py` e `Adito/scripts/popular_banco.py` — incluindo `informacoes_pessoais`, `formacao_academica`, `atuacao_profissional`, `projetos_{pesquisa,extensao,desenvolvimento}` (com `integrantes`/`papel` e `financiadores`/`tipo_apoio`), `linhas_de_pesquisa`, `areas_de_atuacao`, `idiomas`, `premios_titulos`, `producao_{bibliografica,tecnica,artistica}` e `patentes_registros` alinhados a `Carregador.PRODUCOES` e `softwares_com_patente`, `orientacoes` (com `financiador` quando disponível), `bancas` e `eventos` — sem inventar valores para campos ausentes na fonte.
- [x] **Criterio 4 (Validação e LGPD/Anti-PII):** todo currículo mapeado passa por `filtrar_curriculo` (`colunas.py` + `sem_contato`) e `pii.sanitizar`, recusando currículos sem `nome_completo` ou sem `id_lattes` de 16 dígitos.
- [x] **Criterio 5 (Testes automatizados offline):** `Adito/etl/tests/test_lattes.py` cobre o cliente `httpx` (via `httpx.MockTransport`), mapeamento completo JSON + XML, paginação (se aplicável), seções ausentes (`204` / `has-content: false`), recusa de currículo sem nome e sanitização PII com fixtures anonimizadas, rodando 100% offline.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Comportamento interno de pipeline ETL com contrato já consolidado pelo repositório (`colunas.py` / `popular_banco.py` / `test_lattes.py`), sem nova API pública do Adito.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec governada; regras de mapeamento e contrato bruto já estão registradas nos Requirements (`FR02`–`FR04`, `BR01`–`BR05`) e validadas por testes unitários e de carga.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract governado; consome API externa de terceiros (CNPq) e preserva o formato interno já existente de `brutos/lattes/<id16>.json`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:** `Adito/etl/src/adito_etl/fontes/lattes/` (novos módulos ex. `api_cnpq.py` e `mapeador.py`, ajustes pontuais em `converter.py`/`colunas.py` se necessários), `Adito/etl/tests/test_lattes.py`.
- **Task Issues previstas:** N/A

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** `Adito/etl/src/adito_etl/fontes/lattes/` (cliente HTTP + mapeador JSON/XML) e `Adito/etl/tests/test_lattes.py`.
- **APIs necessarias:** `https://busca-cv-lattes-api.cnpq.br/busca-textual-api/v1/busca-curriculo/cv/<id16>/...` (via `httpx`, já instalado).
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** `Adito/scripts/popular_banco.py` (`Carregador.um_curriculo` e `Carregador.PRODUCOES`, linhas 671–950) e `Adito/etl/src/adito_etl/cruzamento/leitores.py` (`ler_lattes`).
- **Erros observaveis esperados:** `ValueError` para currículo sem `nome_completo` ou ID inválido; exceções HTTP claras propagadas para a camada de orquestração (`US-ETL-11`).

### Dependencias

- [ ] Nenhuma dependência externa nova (somente `httpx` e `xml.etree.ElementTree` stdlib).

### Consideracoes de Performance

- Consultar `/secoes/has-content` antes das requisições de seção para evitar chamadas desnecessárias quando o currículo não possui patentes, prêmios, eventos etc.
- Reutilizar conexão HTTP via `httpx.Client` (keep-alive).

---

## Plano de Testes

### Testes Unitarios

- [ ] Mapeamento completo de payload real anonimizado (`/estrutura` + JSONs de produção/orientações/bancas/eventos/patentes + XMLs de formação/atuações/projetos/linhas/áreas/idiomas/prêmios/endereço) para o formato `brutos/lattes/<id16>.json`.
- [ ] Validação de compatibilidade do JSON gerado diretamente com `ler_lattes()` (`cruzamento/leitores.py`) e com as chaves de `Carregador.PRODUCOES` (`popular_banco.py`).
- [ ] Remoção de telefone/fax/ramal em `endereco_profissional` (`sem_contato`) e mascaramento de e-mail/CPF via `pii.sanitizar`.
- [ ] Tratamento de `has-content: false` e `HTTP 204` em `/secao.xml` como seções vazias sem erro.
- [ ] Recusa de currículo sem `nome_completo` ou com `id_lattes` inválido.

### Testes de Integracao

- [ ] Teste do cliente `httpx` com `httpx.MockTransport` cobrindo toda a sequência de endpoints (incluindo paginação de `/producao/paginado`, caso aplicável).

### Testes de Contract

- [ ] N/A (contrato interno validado por testes unitários e carga em `popular_banco.py`).

### Testes Manuais

- [ ] Comparar o JSON gerado pela nova API para IDs reais de `Adito/etl/entradas/lattes.csv` contra os JSONs de referência de 12/11/2026 em `brutos/lattes/` (contagens por seção e subtipo de produção).

### BDD / Cenarios de Comportamento

- [ ] N/A

---

## Tasks (Breakdown)

- [x] **[TASK-001]** Inspecionar payloads reais completos (JSON + XML) dos IDs de `entradas/lattes.csv` e verificar comportamento de `/producao` vs `/producao/paginado`.
- [x] **[TASK-002]** Implementar cliente `httpx` da API pública do CNPq (`api_cnpq.py`) consultando `/estrutura`, `/secoes/has-content`, endpoints JSON e `/secao.xml`.
- [x] **[TASK-003]** Implementar mapeador puro JSON/XML → contrato `brutos/lattes/<id16>.json` (`mapeador.py`) integrado a `filtrar_curriculo` + `pii.sanitizar`.
- [x] **[TASK-004]** Adicionar fixtures anonimizadas e testes unitários offline em `Adito/etl/tests/test_lattes.py` com `httpx.MockTransport`.

---

## Definition of Done Checklist

- [x] Codigo implementado conforme criterios de aceitacao
- [x] Decisao sobre Spec governada foi registrada
- [x] Decisao sobre Contract governado foi registrada
- [x] Nivel ScrumAIDev foi registrado
- [x] Testes unitarios com cobertura adequada (100% offline)
- [x] Sem vazamento de PII
- [x] Paridade de mapeamento validada contra JSONs de referência
