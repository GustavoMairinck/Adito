# User Story: US-INICIO-11 Portal de Extensão e Comunidade (Extensionistas, Temas, Comunidade, Fomento e Pendências)

**Epic:** EPIC-25 — Portal Início Estilo Horizon e Extensão Offline
**Prioridade:** Alta (slice 6)
**Story Points:** 8
**Status:** In Progress
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou comunidade externa)
**Eu quero** explorar **Extensionistas** (com perfil individual), **Temas** (com drill-down), **Comunidade** (público + funil da Jornada), **Fomento** e **Pendências** dentro de `Extensão e Comunidade`
**Para que** a frente de Extensão tenha a mesma profundidade visual e navegável da frente de Pesquisa, 100% offline sobre o `dados.db` local.

### Contexto Adicional
- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-extensao-2niveis.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-extensao-2niveis.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR04`–`FR09`, `BR01`–`BR05`, `NFR01`–`NFR04`, `A02`

---

## Criterios de Aceitacao
- [ ] **Criterio 1 (`Extensionistas` + perfil):** catálogo `ext_extensionistas` (filtros + busca compacta + 4 KPIs + 2 gráficos + diretório paginado) e detalhe `extensionista` (`/inicio/extensao/extensionistas/:id`) com ações e links cruzados seguros para Pesquisador/Estudante.
- [ ] **Criterio 2 (`Temas` + drill-down):** catálogo `ext_temas` (4 KPIs + 1 gráfico comparativo amplo + diretório) e detalhe `tema_extensao` (`/inicio/extensao/temas/:id`) exclusivo de Extensão.
- [ ] **Criterio 3 (`Comunidade` + funil da Jornada):** catálogo `ext_comunidade` com 4 KPIs, 2 gráficos (funil Participações → Aprovados → Certificados + evolução anual) e diretório de ações por alcance.
- [ ] **Criterio 4 (`Fomento` sem R$):** catálogo `ext_fomento` com 4 KPIs (sem valores monetários), 2 gráficos (por órgão de fomento + fomento externo vs. recurso próprio por ano) e diretório de ações fomentadas.
- [ ] **Criterio 5 (`Pendências`):** catálogo `ext_pendencias` com filtro de tipo de pendência (*Todas*, *Relatório pendente*, *Sem participação registrada*), 4 KPIs, 2 gráficos e diretório destacando as pendências de cada ação.
- [ ] **Criterio 6 (Regras e validação):** Campus Serra multivalor (`'; Serra; '`, sem `Centro-Serrano`), teto `<= 2026`, zero PII, zero novas dependências, e suíte completa (`core.test_inicio*`, `teste_contrato.py`, `npm run build`, `test:unit`, `test:e2e`) verde.

---

## Governanca e Rastreabilidade
- **Nivel ScrumAIDev:** 1 | **Spec:** Nao | **Contract:** Nao (contrato interno em `teste_contrato.py`)
