# `vfact_extensao_participacao_resolved` — Público Atendido

## O que representa e grão
- **Nome amigável:** **Público Atendido**.
- **Grão:** 1 linha = 1 inscrição/participação de público atendido em uma atividade de ação do SRC (`id_participacao`).
- Contém as **4 naturezas** do SRC (`natureza` direta na view).

## Colunas críticas
- `id_participacao`, `id_acao`, `titulo_acao`, `id_atividade`, `nome_atividade`, `tipo_atividade`, `tipo_acao`, `natureza`.
- `campus`: multivalor `; ` → use **`('; ' || campus || '; ') LIKE '%; Serra; %'`**.
- `id_pessoa_participante`, `nome_participante`, `situacao_participante` (`'Aprovado'`, `'Cursando'`, `'Reprovado'`).
- Flags e métricas: `flag_certificado = 1`, `flag_aprovado = 1`, `carga_horaria` (em horas), `data_inicio`, `data_termino`, `ano_participacao`.

## Regras inquebráveis
- **Métricas:** participações/inscrições = `COUNT(*)`; pessoas distintas = **`COUNT(DISTINCT id_pessoa_participante)`**; horas = `SUM(carga_horaria)`.
- **Diferença para Equipe de Execução:** esta view representa **público atendido** (inscritos/ouvintes/cursistas), não organizadores/executores.
  - Em perguntas abertas como *"Quantas pessoas participaram de projetos/ações de extensão?"*, **NÃO** restrinja só a esta view: retorne `UNION ALL` separado com **Público Atendido** (esta view) e **Equipe de Execução** (`vfact_extensao_equipe_execucao_resolved`).
  - Se a pergunta pedir explicitamente *"público atendido"*, *"inscritos"*, *"certificados"*, *"carga horária"* ou *"participantes com mais horas"*, use apenas esta view.
- **Filtros diretos:** para `"projetos de extensão"`, filtre **`natureza LIKE 'Extensão' AND tipo_acao LIKE 'Projeto'`** direto nesta view.

## Joins permitidos
- Interno SRC: `id_acao` (ex.: para `orgao_fomento` ou `flag_relatorio_aprovado` de `vfact_extensao_acao_resolved`) ou `id_atividade`, sempre em CTE agregada/deduplicada.
- Outras bases: apenas via `id_pessoa_participante` em CTE agregada por pessoa.
