# User Story: US-INICIO-10 Navegação em 2 Níveis no Início e Áreas Exclusivo de Pesquisa

**Epic:** EPIC-25 — Portal Início Estilo Horizon e Extensão Offline
**Prioridade:** Alta (slice 5)
**Story Points:** 5
**Status:** In Progress
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito
**Eu quero** navegar na aba `Início` por 2 níveis bem organizados (**Visão Geral · Pesquisa e Produção · Extensão e Comunidade** no 1º nível e sub-barras dedicadas no 2º nível)
**Para que** eu encontre rapidamente tanto os resumos executivos quanto os diretórios de Pesquisa e de Extensão sem poluição visual.

### Contexto Adicional
- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-extensao-2niveis.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-extensao-2niveis.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR01`–`FR04`, `BR04`, `NFR01`–`NFR04`, `A01`

---

## Criterios de Aceitacao
- [ ] **Criterio 1:** Cabeçalho fixo (`Início` + *"Indicadores de Pesquisa e Extensão do IFES Campus Serra."* + `Atualizar`) preservado em todas as rotas `/inicio/*`.
- [ ] **Criterio 2:** 1º nível em `InicioPortalNav.vue` exibe exatamente 3 abas (`Visão Geral` `/inicio`, `Pesquisa e Produção` `/inicio/pesquisa`, `Extensão e Comunidade` `/inicio/extensao`).
- [ ] **Criterio 3:** 2º nível aparece apenas em `Pesquisa e Produção` (8 sub-abas: `Resumo · Grupos · Pesquisadores · Estudantes · Áreas · Projetos · Orientações · Publicações`) e em `Extensão e Comunidade` (7 sub-abas: `Resumo · Ações · Extensionistas · Temas · Comunidade · Fomento · Pendências`).
- [ ] **Criterio 4:** `Áreas` (`/inicio/areas` e `/inicio/areas/:id`) agrega exclusivamente frentes de Pesquisa (Pesquisadores, Grupos, Projetos e Orientações/Bolsas).
- [ ] **Criterio 5:** Rotas retrocompatíveis funcionando (`/inicio?aba=pesquisa` → `/inicio/pesquisa`, `/inicio?aba=extensao` → `/inicio/extensao`, `/inicio/extensao/:id(\d+)` → `/inicio/extensao/acoes/:id`) e zero menções a "Horizon"/"SRC" na UI.

---

## Governanca e Rastreabilidade
- **Nivel ScrumAIDev:** 1 | **Spec:** Nao | **Contract:** Nao (contrato interno em `teste_contrato.py`)
