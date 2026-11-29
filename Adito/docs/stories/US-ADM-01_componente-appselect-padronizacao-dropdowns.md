# User Story: [US-ADM-01] Componente `AppSelect` no Padrão Visual do Adito e Substituição dos 13 `<select>` Nativos

**Epic:** EPIC-18 — Padronização de Dropdowns e Cancelamento Seguro na Administração
**GitHub Epic Issue:** -
**GitHub US Issue:** -
**Prioridade:** Alta (Vertical Slice 1)
**Story Points:** 5
**Sprint:** A definir
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** usuário do Adito (gestor, analista ou administrador)
**Eu quero** que todos os dropdowns do aplicativo sigam a mesma identidade visual do Adito (no padrão do seletor de provedor de IA, em tema claro e escuro, acessíveis por teclado e sem cortes em modais)
**Para que** a interface seja visualmente consistente, legível e confortável de operar em todas as telas do aplicativo.

### Contexto Adicional

Hoje o seletor de provedor de IA ([ProviderSelect.vue](../../app/frontend-vue/src/modules/settings/components/ProviderSelect.vue)) já usa um combobox customizado com as cores, bordas, foco e navegação por teclado do Adito, enquanto **13 seletores** espalhados por 4 módulos (Administração, Chat, Dashboard e Explorar Dados) ainda usam `<select>` nativo do sistema/WebView — gerando contraste inconsistente no tema escuro e aparência destoante.

- **Origem:** `Adito/docs/discovery/ux-dropdowns-e-cancelamento-indexacao.md` e `Adito/docs/requirements/ux-dropdowns-e-cancelamento-indexacao.md`
- **Requisitos cobertos:** `FR01`, `FR02`, `FR03`, `FR04`, `BR05`, `NFR01`, `NFR02`, `NFR04`

### Pontos de Esclarecimento

Nenhum ponto pendente.

---

## Criterios de Aceitacao

- [ ] **Criterio 1 (`AppSelect.vue` visual e tokens):** Existe o componente reutilizável `Adito/app/frontend-vue/src/common/components/AppSelect.vue` seguindo o padrão visual do `ProviderSelect.vue` (tokens claro/escuro `--brand-primary`, `--conv-selected`, `--conv-hover`, `bg-surface`, `border-border-subtle`, `#68d388` no dark mode, seta animada, estados `disabled` e `placeholder`, e variantes de tamanho `default` e `compact`).
- [ ] **Criterio 2 (`Teleport` e posicionamento dinâmico):** O menu de opções é renderizado via `<Teleport to="body">` com cálculo de posição via `getBoundingClientRect()`, inversão automática para cima quando faltar espaço abaixo na viewport e fechamento/reposicionamento em eventos de `scroll` e `resize`, sem sofrer corte em modais ou containers com `overflow-hidden`.
- [ ] **Criterio 3 (Acessibilidade e teclado):** O componente implementa `role="combobox"`, `role="listbox"`, `role="option"`, `aria-expanded`, `aria-selected`, associação com `<label>` (`id`/`labelledBy`), fechamento ao clicar fora, restauração de foco ao gatilho e navegação por teclado (`ArrowDown`, `ArrowUp`, `Home`, `End`, `Enter`, `Space`, `Escape`).
- [ ] **Criterio 4 (Substituição integral dos 13 `<select>`):** Todos os 13 `<select>` nativos do aplicativo estão substituídos por `AppSelect.vue`, mantendo integralmente `v-model` (`string`, `number` e `null`/vazio), rótulos e eventos (`update:modelValue`/`change`):
  - `AdminView.vue` (1) e `AddTrainingModal.vue` (1);
  - `ContextoSelector.vue` (1);
  - `FilterBar.vue` (3) e `MeuDashboardView.vue` (3);
  - `FilterPanel.vue` (1) e `ExplorarDadosView.vue` (3).
- [ ] **Criterio 5 (`ProviderSelect.vue` preservado):** `ProviderSelect.vue` continua intacto como componente especializado de provedores de IA (com ícones e badges de uso/chave salva), mantendo paridade visual com o `AppSelect.vue`.
- [ ] **Criterio 6 (Sem novas dependências e testes verdes):** Nenhuma nova dependência npm é adicionada; testes unitários Vitest cobrem `AppSelect.vue` (renderização, seleção, `number`/`null`, teclado, clique fora, `disabled` e `Teleport`) e toda a suíte Vitest existente permanece passando.

---

## Governanca e Rastreabilidade

- **Nivel ScrumAIDev:** `1`
- **Justificativa do nivel:** Mudança observável de interface/UX no frontend sem alteração de contrato RPC, schema ou boundary externo.
- **US exige Spec governada?** Nao
- **Justificativa da Spec:** Comportamento estritamente de componente UI/design system, totalmente coberto pelos requisitos `FR01`–`FR04`, `BR05`, `NFR01`–`NFR02` e testes Vitest.
- **Spec prevista:** N/A
- **US exige Contract governado?** Nao
- **Justificativa do Contract:** Não altera payloads, status codes, rotas RPC ou contratos de backend.
- **Contract previsto:** N/A
- **Padrao de erro aplicavel:** N/A
- **BDD previsto:** N/A
- **Gates opcionais aplicaveis:** N/A
- **Touch List preliminar:**
  - `Adito/app/frontend-vue/src/common/components/AppSelect.vue` (novo)
  - `Adito/app/frontend-vue/src/common/components/__tests__/AppSelect.spec.ts` (novo)
  - `Adito/app/frontend-vue/src/modules/admin/views/AdminView.vue`
  - `Adito/app/frontend-vue/src/modules/admin/components/AddTrainingModal.vue`
  - `Adito/app/frontend-vue/src/modules/chat/components/ContextoSelector.vue`
  - `Adito/app/frontend-vue/src/modules/dashboard/components/FilterBar.vue`
  - `Adito/app/frontend-vue/src/modules/dashboard/views/MeuDashboardView.vue`
  - `Adito/app/frontend-vue/src/modules/dataExplorer/components/FilterPanel.vue`
  - `Adito/app/frontend-vue/src/modules/dataExplorer/views/ExplorarDadosView.vue`
  - Testes Vitest existentes que interajam com `<select>` nas telas alteradas (se houver)
- **Task Issues previstas:** N/A

---

## Mockups/Wireframes

Referência visual canônica: `Adito/app/frontend-vue/src/modules/settings/components/ProviderSelect.vue` (sem a sublinha monoespaçada/badges específicos de provedor, mantendo gatilho, borda/foco verde, lista `rounded-xl shadow-elevated`, highlight `--conv-selected`/`--conv-hover`, ícone `Check` na opção selecionada e `ChevronDown` animado).

---

## Notas Tecnicas

### Arquitetura

- **Componentes afetados:** Novo `AppSelect.vue` + 7 arquivos Vue em 4 módulos (`admin`, `chat`, `dashboard`, `dataExplorer`).
- **APIs necessarias:** Nenhuma.
- **Database changes:** Nenhuma.
- **Referencias do modelo de dados:** N/A.
- **Erros observaveis esperados:** N/A.

### Dependencias

- [ ] Nenhuma dependência externa ou de outras stories (Vertical Slice 1 independente).

### Consideracoes de Performance

- Listeners de `scroll`/`resize`/`mousedown` devem ser anexados apenas enquanto o menu estiver aberto (`watch(open, ...)` + limpeza em `onBeforeUnmount`), evitando overhead quando houver vários `AppSelect` montados na mesma tela (ex.: `FilterBar` + `MeuDashboardView`).

---

## Plano de Testes

### Testes Unitarios

- [ ] `AppSelect.spec.ts`: renderiza rótulo da opção selecionada e placeholder quando vazio/`null`.
- [ ] `AppSelect.spec.ts`: abre e fecha ao clicar no gatilho, ao clicar fora e ao pressionar `Escape` (restaurando foco).
- [ ] `AppSelect.spec.ts`: navega opções com `ArrowDown`, `ArrowUp`, `Home`, `End` e seleciona com `Enter`/`Space`, emitindo `update:modelValue` e `change` com tipos `string`, `number` e `null`.
- [ ] `AppSelect.spec.ts`: respeita `disabled` (não abre nem altera valor) e renderiza opções via `Teleport` (`role="listbox"` / `role="option"` / `aria-selected`).
- [ ] Suíte Vitest existente nos módulos `admin`, `chat`, `dashboard` e `dataExplorer` passando sem regressão.

### Testes de Integracao

- [ ] Verificar binding real dos 13 seletores com seus estados/filtros (ex.: filtro de contexto no Admin, `pageSize` numérico no Explorar Dados, filtros do Dashboard e modal de edição de widget).

### Testes de Contract

- [ ] N/A (sem boundary governado).

### Testes Manuais

- [ ] Abrir tema claro e tema escuro em Administração, Chat, Dashboard (incluindo modal de widget) e Explorar Dados, verificando contraste, flip para cima próximo à borda inferior e ausência de clipping em modais.

### BDD / Cenarios de Comportamento

- [ ] N/A.

---

## Tasks (Breakdown)

- [ ] **[TASK-001]** Criar `AppSelect.vue` com visual do `ProviderSelect`, `Teleport`, flip dinâmico, variantes `default`/`compact` e acessibilidade/teclado.
  - GitHub Task Issue: N/A
  - Estimativa: 2h
  - Assignee: -
- [ ] **[TASK-002]** Substituir os 13 `<select>` nativos nos 7 arquivos (Admin, Chat, Dashboard e Explorar Dados), ajustando testes existentes impactados.
  - GitHub Task Issue: N/A
  - Estimativa: 2h
  - Assignee: -
- [ ] **[TASK-003]** Escrever `AppSelect.spec.ts` e validar `vitest` + `vue-tsc`/build.
  - GitHub Task Issue: N/A
  - Estimativa: 1h
  - Assignee: -

---

## IA Insights

### Sugestoes de Implementacao

- Tipar `AppSelectOption<T = string | number | null>` com `{ value: T; label: string; disabled?: boolean }` para suportar diretamente tanto strings, `null` (ex.: "Todos os contextos") quanto números (`pageSize` em `ExplorarDadosView.vue`).
- Reutilizar a mesma técnica de reposicionamento via `Teleport` já validada em `ChatMessageBubble.vue` (menu Exportar) com detecção de espaço inferior para flip vertical.

### Riscos Identificados

- Testes unitários/E2E existentes que usam `find('select')` ou `selectOption()` podem precisar de ajuste para usar `role="combobox"` / clique na `role="option"`.

### Alternativas Consideradas

- Estilizar `<select>` nativo via CSS puro — descartado pois `<option>` nativo no WebKitGTK/Windows WebView2 não obedece integralmente tokens customizados de tema escuro/hover/bordas arredondadas.

---

## Notas e Comentarios

- Zero `<select>` nativos devem restar em `Adito/app/frontend-vue/src/` ao concluir esta story.

---

## Definition of Done Checklist

- [ ] Codigo implementado conforme criterios de aceitacao
- [ ] Decisao sobre Spec governada foi registrada
- [ ] Decisao sobre Contract governado foi registrada
- [ ] Nivel ScrumAIDev foi registrado
- [ ] Spec, Contract e BDD foram atualizados quando aplicavel
- [ ] Gates opcionais executados ou dispensados com justificativa
- [ ] Error handling observavel segue o padrao compartilhado quando aplicavel
- [ ] Code review aprovado
- [ ] Testes unitarios com cobertura adequada
- [ ] Testes de integracao e contract passando
- [ ] Documentacao atualizada
- [ ] Build/CI passando
- [ ] `Behavior change` documentado no PR
- [ ] Aprovacao do Product Owner
