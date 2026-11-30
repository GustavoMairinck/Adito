# User Story: [US-EXPL-01] Explorar dados redesenhado, com abas de consulta SQL

**Epic:** EPIC-19 — Explorar dados
**GitHub Epic Issue:** -
**GitHub US Issue:** #134
**Prioridade:** 🔴 Alta
**Story Points:** 8
**Sprint:** - (implementação direta na branch `feat/explorar-dados-sql`, no fork)
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** pessoa que consulta os dados de pesquisa e extensão do Ifes no Adito
**Eu quero** navegar pelas tabelas com uma tela clara e escrever minhas próprias consultas SQL em abas, com tabela, gráfico e opção de fixar no painel
**Para que** eu responda perguntas que o chat não cobre, sem depender da IA, e entenda os gráficos sem esforço

### Contexto Adicional

A tela Explorar dados voltou no PR #126 com `<select>` nativos, filtro por coluna e valor exato e gráfico com rótulos inclinados. A issue #134 pediu dropdowns no padrão do Adito, agrupamentos que façam sentido, clareza entre busca e filtro e nada de "contexto" na tela. Esta story junta o redesenho, as abas de SQL e os ajustes pedidos na revisão de 2026-11-29, inclusive os que tocam o chat e o Meu painel.

Origem: issue #134 e revisão do Gustavo em 2026-11-29.

### Pontos de Esclarecimento

- Nomes amigáveis das tabelas ficam só no front. O `views.json` do contexto não muda (2026-11-29).
- O modo Gráfico continua: nem todo mundo sabe SQL.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Layout):** a tabela é escolhida num dropdown no topo; o seletor de base só aparece com mais de um contexto, com o nome "Base de dados"; a barra lateral reúne a busca em todas as colunas e as colunas visíveis; o filtro por coluna e valor exato sai.
- [x] **Criterio 2 (Tabela):** cabeçalho e primeira coluna fixos na rolagem, ordenação pelo cabeçalho, paginação de 25, 50 ou 100, e o resultado anterior fica na tela enquanto a nova consulta roda, sem piscar.
- [x] **Criterio 3 (Abas de consulta SQL):** "Nova consulta SQL" abre uma aba, como num navegador; a aba da tabela é fixa. A consulta roda no núcleo (`explorer.sql`), sem IA, só com `SELECT` e sem `*`, pela mesma política do contexto, e mostra até 1.000 linhas.
- [x] **Criterio 4 (Resultado do SQL):** a aba mostra tabela, gráfico (com troca de tipo) ou valor único, e permite fixar no Meu painel; o widget fixado roda a consulta inteira.
- [x] **Criterio 5 (Abas renomeáveis):** a nova aba recebe o menor número livre (fechar a Consulta 1 e abrir outra traz a Consulta 1 de volta); o nome muda pelo lápis ou com clique duplo, com Enter para salvar e Esc para cancelar.
- [x] **Criterio 6 (Modo Gráfico mantido):** o agrupamento por coluna continua para quem não usa SQL; o padrão é uma coluna de tempo, em ordem cronológica, ou uma categoria; ID e URL saem das opções.
- [x] **Criterio 7 (Nomes amigáveis só no front):** as 6 views aparecem como Ações de Extensão, Participações em Extensão, Projetos de Pesquisa, Bolsas e Orientações, Produção Científica e Grupos de Pesquisa, por um mapa em `ExplorarDadosView.vue`; sem entrada no mapa, vale o `label` do núcleo e depois o nome técnico.
- [x] **Criterio 8 (Gráficos legíveis, também no chat e no painel):** coluna de identificador (`id`, `id_*`, `*_id`, `codigo`) não vira série nem rótulo; categorias abrem em barras horizontais; rótulo nunca inclinado; uma cor só nas barras.
- [x] **Criterio 9 (Erro de SQL visível):** o aviso de erro é todo vermelho com letra branca; o selo "Ctrl+Enter" sai do botão Executar (o atalho continua).
- [x] **Criterio 10 (Chat — Mostrar SQL):** abrir o SQL ou trocar o gráfico de uma mensagem antiga não rola a conversa até o fim; ela só rola com mensagem nova ou com a última resposta crescendo.
- [x] **Criterio 11 (Meu painel):** o rodapé do card de gráfico perde o "Visto: hora", os ícones de tipo ficam à direita e os tons slate saem; os botões Cancelar, Travar/Editar Layout e Sincronizar Tudo ficam com a mesma altura, numa linha.
- [ ] **Criterio 12:** Adicionar os resultados ao comentário da Issue.

---

## Evidências

- `npm run test:unit`: 141 passando.
- `npx playwright test --project=mock`: 40/40, com `chat-rolagem.spec.ts` novo e o contador e o renomear em `explorar.spec.ts`.
- `vue-tsc -b`: sem erro.
- `core.tests` + `core.test_datastore_sqlite`: 128 OK; `teste_contrato.py`: 67/67.

## Fora desta story

- O núcleo ainda manda só os 12 valores mais frequentes no modo Gráfico; com mais de 12 anos, alguns somem do gráfico de tempo.
- O mapa de colunas filtráveis e agrupáveis por view, pedido na #134, virou regra geral (sem ID, URL, título, nome ou descrição como padrão), não uma lista por view.
- A lentidão relatada em 2026-11-29 não se reproduziu no Chromium; falta medir no WebKit da janela do app.
