# User Story: [US-EXPL-02] Construtor de gráficos no Explorar dados, cruzando as views

**Epic:** EPIC-19 — Explorar dados
**GitHub Epic Issue:** -
**GitHub US Issue:** #153
**Prioridade:** 🔴 Alta
**Story Points:** 8
**Sprint:** - (implementação direta na branch `feat/explorar-construtor-graficos`, no fork)
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** pessoa que consulta os dados de pesquisa e extensão do Ifes no Adito, sem saber SQL
**Eu quero** montar um gráfico escolhendo o que agrupar, o que contar ou somar, como separar por cor e o que filtrar, inclusive com colunas de tabelas diferentes
**Para que** eu cruze os dados como num BI (ex.: projetos por campus, separados por natureza)

### Contexto Adicional

O PO pediu que os gráficos do Explorar funcionem como no Power BI. O modo Gráfico anterior só agrupava por uma coluna, contava linhas e mostrava os 12 valores mais frequentes. A proposta com as opções de layout e funcionalidade e as respostas do Gustavo são de 2026-12-01.

### Pontos de Esclarecimento

- O construtor substitui o modo Gráfico; o modo Tabela e as abas SQL continuam iguais (2026-12-01).
- Ligação fixa para cada par de views; sem ligação, vale a coluna de mesmo nome nas duas (dimensão compartilhada) (2026-12-01).
- Nomes amigáveis só no front; o `views.json` não muda. O backend muda só no que serve ao Explorar (2026-12-01).
- Rótulos em linguagem simples: "Agrupar por", "Contar/Somar", "Separar por cor" e "Filtros" (2026-12-01).

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Layout):** no modo Gráfico, as views viram pastas à esquerda (a primeira aberta), o gráfico fica no centro e as quatro áreas à direita. O seletor de tabela do topo some no modo Gráfico, e o botão Tabela/Gráfico fica na linha das abas.
- [x] **Criterio 2 (Clique e arrasto):** clicar numa coluna abre as quatro áreas; arrastar a coluna até uma área também funciona. "Quantidade de …" vai direto para "Contar/Somar".
- [x] **Criterio 3 (Agregações):** contagem, contagem sem repetir, soma, média, mínimo, máximo, mediana e desvio padrão (amostral). Soma, média, mediana e desvio só para colunas numéricas. Mediana e desvio padrão são agregados registrados na conexão do `dados.db`.
- [x] **Criterio 4 (Quantidade certa):** "Quantidade de …" conta sem repetir o ID que a pasta representa (ex.: `id_producao` na produção, que tem uma linha por autoria).
- [x] **Criterio 5 (Separar por cor):** uma coluna vira uma série por valor (até 12), com um valor só em "Contar/Somar".
- [x] **Criterio 6 (Filtros):** é igual a, contém (sem acento e sem caixa), está entre e está vazio.
- [x] **Criterio 7 (Cruzar views):** `id_projeto` liga projetos e bolsas; `id_acao` liga ações, participações e equipe; a pessoa liga o currículo de pesquisadores às outras views. Nos outros pares, vale a coluna de mesmo nome; sem ela, aparece um aviso.
- [x] **Criterio 8 (Tipos):** barras verticais e horizontais (agrupadas e empilhadas), linhas, área, pizza, matriz e cartão de número (sem "Agrupar por").
- [x] **Criterio 9 (Limite e ordem):** 12 primeiros, 25 primeiros ou todos, com "Outros"; ordem pelo maior valor ou pela ordem do grupo (padrão para colunas de tempo).
- [x] **Criterio 10 (Fixar no painel):** o SQL montado pelo núcleo (`explorer.chart`) vai para o Meu painel; barras empilhadas entram como barras, a matriz como tabela e o cartão como cartão.
- [x] **Criterio 11 (Mais fácil de usar, 2026-12-01):** passos em forma de pergunta ("O que medir?", "Uma barra para cada…", "Dividir cada barra por…", "Só considerar…"), cada um com seletor só das colunas que cruzam; pastas com "Liga com o que você mede" ou "Só pelas colunas em comum" e colunas que não cruzam apagadas; frase acima do gráfico, com cada parte levando ao passo; 5 exemplos prontos; filtro "é um destes" com caixinhas dos valores que existem (`explorer.values`); exemplos de valores ao clicar ou passar o mouse na coluna; nota quando aparece "Sem valor"; nomes da direita quebram linha em vez de cortar.
- [ ] **Criterio 12:** Adicionar os resultados ao comentário da Issue.

---

## Evidências

- `core.tests` + `core.test_datastore_sqlite` + `core.test_embeddings_locais`: 165 OK; `teste_contrato.py`: 63/63; `teste_stdio.py`: 14 OK.
- `npm run test:unit`: 151 passando; `npx playwright test --project=mock`: 42/42; `vue-tsc -b`: sem erro.

## Fora desta story

- O Meu painel não tem barras empilhadas: o gráfico fixado aparece com as barras lado a lado.
- Datas não são agrupadas por mês ou ano; as views já trazem colunas de ano.
- Colunas com vários valores (ex.: `grupos_pesquisa`, separados por `; `) agrupam o texto inteiro.
