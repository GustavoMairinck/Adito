# User Story: [US-EXPL-03] Explorar dados na memória e ordenação em três estados

**Epic:** EPIC-19 — Explorar dados
**GitHub Epic Issue:** -
**GitHub US Issue:** #184
**Prioridade:** 🟡 Média
**Story Points:** 2
**Sprint:** - (implementação direta na branch `feat/explorar-filtros-consultas-salvas`, local)
**Status:** Review
**Behavior Change Esperado:** YES

---

## Historia

**Como** pessoa que consulta os dados de pesquisa e extensão do Ifes no Adito
**Eu quero** que as consultas SQL e o gráfico que montei continuem lá quando troco de tela, e poder voltar a tabela para a ordem padrão
**Para que** eu não perca o trabalho ao olhar o chat ou o painel e consiga desfazer uma ordenação

### Pontos de Esclarecimento

- "Consultas salvas" é memória da sessão, não um recurso novo: fechar o app apaga (Gustavo, 2026-12-16).
- Os filtros na Tabela saíram depois do teste no app ("não ficou legal", 2026-12-16).
- A Tabela não mostra as colunas de ID, como no PR #192.

---

## Criterios de Aceitacao

- [x] **Criterio 1 (Memória):** ao trocar de tela e voltar, o Explorar mostra as mesmas abas SQL, com o texto e o último resultado, e o gráfico montado (`KeepAlive` no `MainLayout`, só para o Explorar).
- [x] **Criterio 2 (Ordenação):** clicar no cabeçalho ordena crescente, de novo decrescente, e no terceiro clique volta à ordem de quando a tabela abre (sem seta).
- [x] **Criterio 3 (Sem IDs):** as colunas de ID não aparecem na Tabela nem na lista de colunas.
- [x] **Criterio 4 (Editar gráfico pelo Explorar):** fica para uma issue própria: o widget do Meu painel guarda só o SQL, não a montagem do construtor.
- [ ] **Criterio 5:** Adicionar os resultados ao comentário da Issue.
