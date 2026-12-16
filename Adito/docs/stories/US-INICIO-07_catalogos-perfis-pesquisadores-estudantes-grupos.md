# User Story: US-INICIO-07 Catálogos e Páginas de Detalhe de Pesquisadores, Estudantes e Grupos de Pesquisa

**Epic:** EPIC-25 — Portal Início Estilo Horizon (Busca Global, Catálogos e Perfis Offline)
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (slice 2)
**Story Points:** 8
**Sprint:** A definir
**Status:** Backlog
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, docente, estudante ou visitante)
**Eu quero** navegar, filtrar e inspecionar perfis completos de **Pesquisadores**, **Estudantes/Orientandos** e **Grupos de Pesquisa** do Campus Serra
**Para que** eu descubra competências, titulações, linhas de pesquisa, lideranças, orientações, coautores frequentes e links públicos Lattes/CNPq sem depender de IA ou SQL.

### Contexto Adicional

- **Discovery de origem:** `Adito/docs/discovery/portal-inicio-horizon.md` (`PROBLEM_READY`)
- **Requirements de origem:** `Adito/docs/requirements/portal-inicio-horizon.md` (`REQUIREMENTS_READY`)
- **Requisitos cobertos:** `FR05`–`FR07`, `FR13` (itens 1–3), `BR01`–`BR03`, `BR06`–`BR07`, `NFR01`–`NFR05`, `A02`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (RPCs paginados de catálogo e detalhe — FR05–FR07, FR13, NFR02):** adicionar em `rpc/inicio_portal.py` (e registrar em `referencia.json`) os métodos somente-leitura para listagem paginada (`page`, `page_size <= 50`, filtros próprios e busca `unaccent_lower`) e detalhe por ID (retornando `404` quando inexistente ou fora do Campus Serra) de:
  - **Pesquisadores** (`id_pessoa`);
  - **Estudantes / Orientandos** (`id_pessoa_orientado`);
  - **Grupos de Pesquisa** (`id_grupo_pesquisa`).
- [ ] **Criterio 2 (Catálogo e Perfil de Pesquisador — FR05, FR13.1, BR06, BR07, A02):** `/inicio/pesquisadores` oferece busca e filtros (titulação, bolsista PQ, grande área) com resumo quantitativo por pessoa; `/inicio/pesquisadores/:id` exibe titulação, bolsa PQ, link Lattes validado (`^\d{16}$`), data de atualização do CV, formações acadêmicas, idiomas, áreas/linhas de pesquisa, projetos coordenados, orientações/estudantes, grupos CNPq, produções científicas, **ranking de coautores frequentes** e ações de extensão — aceitando também coordenadores/orientadores/líderes sem currículo Lattes (com aviso discreto).
- [ ] **Criterio 3 (Catálogo e Perfil de Estudante — FR06, FR13.2, BR07):** `/inicio/estudantes` oferece busca e filtros (nível de treinamento, curso, modalidade/programa, ano); `/inicio/estudantes/:id` exibe cursos, níveis, orientadores (clicáveis quando no campus), histórico de bolsas/voluntariado, projetos vinculados e participação em grupos/extensão quando houver vínculo por `id_pessoa`.
- [ ] **Criterio 4 (Catálogo e Detalhe de Grupo de Pesquisa — FR07, FR13.3, BR06, BR07):** `/inicio/grupos` oferece busca e filtros (situação, grande área) com contagem de líderes e membros ativos; `/inicio/grupos/:id` exibe sigla, situação, ano de formação, URL CNPq validada (`https?://`), grande área/área, linhas de pesquisa, instituições parceiras, líderes e membros (ativos/egressos, clicáveis quando houver perfil no campus) e projetos relacionados.
- [ ] **Criterio 5 (Navegação, resiliência e testes — BR07, NFR03–NFR05):** breadcrumbs em todas as telas, nomes sem `id_pessoa` ou externos renderizados como texto simples (sem 404), auto-reload via `dadosReloadSeq`, e testes unitários backend/frontend + contrato + build passando.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** 1
- **Justificativa do nivel:** Catálogos e perfis somente-leitura consumidos exclusivamente pelo frontend desktop do Adito.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** US nao exige Spec — requisitos consolidados em `Adito/docs/requirements/portal-inicio-horizon.md`.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** US nao exige Contract YAML externo — contrato RPC interno validado por `referencia.json` e `teste_contrato.py`.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** `ApiError(404)` para IDs inexistentes/fora do escopo
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/backend/nucleo/rpc/inicio_portal.py`
  - `Adito/app/backend/nucleo/core/test_inicio_portal.py`
  - `Adito/app/scripts/contrato/referencia.json`
  - `Adito/app/frontend-vue/src/router/`
  - `Adito/app/frontend-vue/src/modules/inicio/` (views/componentes de catálogos e detalhes de Pesquisadores, Estudantes e Grupos + paginação/breadcrumbs compartilhados)
  - `Adito/app/frontend-vue/tests/unit/` e `tests/e2e/helpers/tauriMock.ts`

---

## Notas Tecnicas

- **Coautores frequentes (Pesquisador):** cruzar `vfact_producao_cientifica_resolved` por `id_producao` compartilhado excluindo o próprio `id_pessoa_autor`, ordenando por `COUNT(DISTINCT id_producao) DESC` e exibindo link clicável apenas quando o coautor possuir ficha no Campus Serra.
- **Validação de links externos:** reutilizar helper seguro para Lattes (`^\d{16}$`) e URLs (`https?://`), com `target="_blank" rel="noopener noreferrer"`.

---

## Plano de Testes

- [ ] **Unitário Backend (`core.test_inicio_portal`):** listagem paginada, filtros, busca sem acento, perfis completos de pesquisador (com e sem Lattes), estudante e grupo, ranking de coautores e `404` para ID inválido.
- [ ] **Contrato (`scripts/teste_contrato.py`):** novos métodos registrados e coerentes.
- [ ] **Unitário Frontend (Vitest):** filtros, paginação, renderização de perfis, validação de link Lattes/CNPq e estado 404 amigável.
- [ ] **Build (`npm run build`):** sem erros de TypeScript/Vite.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Implementar RPCs de catálogo e detalhe de `pesquisadores`, `estudantes` e `grupos` em `rpc/inicio_portal.py` + `core/test_inicio_portal.py` + `referencia.json`
- [ ] **[TASK-002]** Criar componentes compartilhados de catálogo (filtros, paginação, breadcrumb, badge de estimativa/link seguro) e as views de Pesquisadores, Estudantes e Grupos
- [ ] **[TASK-003]** Conectar rotas/cards da Home e Busca Global, atualizar mocks/testes Vitest e validar suíte

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Testes unitarios, contrato e build passando
- [ ] Documentacao atualizada (`US-INICIO-07`, `product_backlog.md`)
