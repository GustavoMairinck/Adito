import { expect, test } from '@playwright/test'
import { installTauriMock, trackPageErrors } from './helpers/tauriMock'

test.describe('Explorar dados', () => {
  test('abre pelo menu, troca de tabela, pagina, busca e agrupa', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/chat')

    await page.getByRole('link', { name: 'Explorar dados' }).click()
    await expect(page).toHaveURL(/#\/explorar/)
    await expect(page.getByRole('heading', { name: 'Explorar dados' })).toBeVisible()

    // Tabela pelo dropdown; a tabela sem colunas aparece indisponível.
    await page.locator('#explorer-table').click()
    await expect(page.getByRole('option', { name: /^Ações\b/ })).toHaveAttribute('aria-disabled', 'true')
    await page.getByRole('option', { name: /Projetos de Pesquisa/ }).click()

    const consulta = page.getByRole('region', { name: 'Consulta da tabela' })
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()
    await expect(consulta.getByText('Página 1 de 2')).toBeVisible()
    // Cabeçalho com nome amigável, e o ID interno não aparece nem na lista de colunas.
    await expect(consulta.getByRole('columnheader', { name: /Título do projeto/ })).toBeVisible()
    await expect(consulta.getByRole('columnheader', { name: /ID do projeto/ })).toHaveCount(0)
    await expect(page.getByRole('checkbox', { name: 'ID do projeto' })).toHaveCount(0)

    // Recarregar continua na tabela escolhida, em vez de voltar para a primeira.
    await page.getByRole('button', { name: 'Recarregar tabelas' }).click()
    await expect(page.locator('#explorer-table')).toContainText('Projetos de Pesquisa')
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()

    // Ordenar: crescente, decrescente e de volta à ordem padrão (sem seta).
    const titulo = consulta.getByRole('columnheader', { name: /Título do projeto/ })
    const primeira = consulta.getByRole('row').nth(1).getByRole('cell').first()
    await titulo.getByRole('button').click()
    await expect(titulo).toHaveAttribute('aria-sort', 'ascending')
    await expect(primeira).toHaveText('Projeto 02')
    await titulo.getByRole('button').click()
    await expect(titulo).toHaveAttribute('aria-sort', 'descending')
    await titulo.getByRole('button').click()
    await expect(titulo).not.toHaveAttribute('aria-sort', /.+/)
    await expect(primeira).toHaveText('Robótica educacional 100%')

    await consulta.getByRole('button', { name: 'Próxima página' }).click()
    await expect(consulta.getByText('26 – 33 de 33')).toBeVisible()

    // Busca textual
    await page.getByPlaceholder('Digite um termo…').fill('Robótica')
    await expect(consulta.getByText('1 – 1 de 1')).toBeVisible()
    await expect(consulta.getByText('Robótica educacional 100%')).toBeVisible()
    // Clicar na célula de texto expande o valor; clicar de novo recolhe.
    const celula = consulta.getByRole('cell', { name: 'Robótica educacional 100%' })
    await celula.click()
    await expect(celula).toHaveAttribute('aria-expanded', 'true')
    await celula.click()
    await expect(celula).toHaveAttribute('aria-expanded', 'false')
    await page.getByPlaceholder('Digite um termo…').fill('')
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()

    // Dá para desmarcar todas as colunas e marcar de novo.
    await page.getByRole('button', { name: 'Desmarcar todas' }).click()
    await expect(consulta.getByText('Marque ao menos uma coluna')).toBeVisible()
    await page.getByRole('button', { name: 'Marcar todas' }).click()
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('monta gráfico em passos, com exemplo, clique, arrasto, filtro e fixa no painel', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    // Janela larga: o construtor fica em três colunas, com a coluna arrastada e o passo 3 visíveis juntos.
    await page.setViewportSize({ width: 1920, height: 1080 })
    await installTauriMock(page)
    await page.goto('/#/explorar')

    await page.getByRole('button', { name: 'Gráfico', exact: true }).click()
    // O seletor de tabela do topo é do modo Tabela; no Gráfico, as tabelas viram pastas.
    await expect(page.locator('#explorer-table')).toHaveCount(0)
    const arvore = page.getByRole('complementary', { name: 'Tabelas e colunas' })
    const grafico = page.getByRole('region', { name: 'Gráfico montado' })
    const frase = grafico.getByLabel('O que o gráfico mostra')

    // Exemplo pronto monta o gráfico e a frase explica o que ele mostra.
    await grafico.getByRole('button', { name: 'Projetos por grande área e natureza' }).click()
    await expect(frase).toHaveText('Quantidade de projetos por grande área, comparando por natureza do projeto, só onde Parecer diretoria é APROVADO')
    await expect(grafico.getByText('4 grupos')).toBeVisible()
    // O filtro padrão das rules aparece no passo 4 e vale só para a tabela dele.
    await expect(page.getByRole('group', { name: 'Filtros (opcional)' }).getByText(/padrão, só nesta tabela/)).toBeVisible()
    await expect(grafico.getByText('SQL desta consulta')).toBeVisible()
    await expect(grafico.getByRole('button', { name: 'Copiar SQL' })).toBeVisible()
    // Comparar: marcar só alguns valores da coluna comparada e alternar lado a lado / empilhado.
    const comparar = page.getByRole('group', { name: 'Comparar com (opcional)' })
    await comparar.getByRole('checkbox', { name: 'PESQUISA_BASICA' }).check()
    await expect(frase).toContainText('Natureza do projeto é PESQUISA_BASICA')
    await comparar.getByRole('checkbox', { name: 'PESQUISA_BASICA' }).uncheck()
    await expect(frase).not.toContainText('Natureza do projeto é')
    // Remover a medida mantém o resto; "Limpar tudo" volta à tela vazia.
    await page.getByRole('button', { name: 'Remover Quantidade de projetos' }).click()
    // Sem a medida da tabela, o filtro padrão dela sai junto (senão a frase mostraria um filtro que não vale).
    await expect(page.getByRole('group', { name: 'Filtros (opcional)' }).getByText(/padrão, só nesta tabela/)).toHaveCount(0)
    await expect(page.getByRole('group', { name: 'Eixo X' }).locator('span', { hasText: /^Grande área/ })).toBeVisible()
    await page.getByRole('button', { name: 'Limpar tudo' }).click()
    await expect(page.getByRole('group', { name: 'Eixo X' }).locator('span', { hasText: /^Grande área/ })).toHaveCount(0)
    await expect(grafico.getByRole('button', { name: 'Projetos por grande área e natureza' })).toBeVisible()

    // Passo 1 por botão; passo 2 pelo menu da coluna na pasta (a primeira pasta começa aberta).
    await page.getByRole('group', { name: 'Eixo Y' }).getByRole('button', { name: '+ projetos' }).click()
    await arvore.getByRole('button', { name: /^Bolsas e Orientações/ }).click()
    await arvore.getByRole('button', { name: /^Projetos de Pesquisa/ }).click()
    await arvore.getByRole('button', { name: 'Grande área', exact: true }).click()
    const menu = arvore.getByRole('group', { name: 'Usar Grande área em' })
    await expect(menu.getByText(/Exemplos: /)).toBeVisible()
    await expect(menu.getByRole('button', { name: 'Comparar com' })).toBeDisabled()
    await menu.getByRole('button', { name: 'Eixo X' }).click()
    await expect(grafico.getByText('4 grupos')).toBeVisible()

    // Arrastar a coluna para o passo 3 divide cada barra por ano.
    await arvore.getByRole('button', { name: 'Ano', exact: true }).dragTo(page.getByRole('group', { name: 'Comparar com (opcional)' }))
    await expect(frase).toContainText('comparando por ano')

    // Filtro com caixinhas dos valores que existem.
    await page.locator('#builder-pick-filter').click()
    await page.getByRole('option', { name: /Campus/ }).click()
    await page.getByRole('checkbox', { name: 'Vitória' }).check()
    await expect(frase).toContainText('Campus é Vitória')

    await grafico.getByRole('group', { name: 'Tipo de gráfico' }).getByRole('button', { name: 'Matriz' }).click()
    await expect(grafico.getByRole('columnheader', { name: '2023' })).toBeVisible()

    await grafico.getByRole('button', { name: 'Fixar no Meu Painel' }).click()
    await page.getByRole('button', { name: 'Salvar no Painel' }).click()
    await expect(grafico.getByRole('button', { name: 'Fixado no Meu Painel' })).toBeVisible()

    // Voltar para a tabela mantém a tabela como estava.
    await page.getByRole('button', { name: 'Tabela', exact: true }).click()
    await expect(page.getByRole('region', { name: 'Consulta da tabela' })).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('roda SQL numa aba, mostra valor único e gráfico e fixa no painel', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/explorar')

    await page.getByRole('button', { name: 'Consulta SQL', exact: true }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 1' })).toHaveAttribute('aria-selected', 'true')
    const editor = page.getByLabel('Consulta SQL')

    await editor.fill('DELETE FROM vfact_projeto_pesquisa_resolved')
    await page.getByRole('button', { name: /Executar/ }).click()
    await expect(page.getByRole('alert')).toContainText('somente SELECT')

    await editor.fill('SELECT COUNT(*) AS total FROM vfact_projeto_pesquisa_resolved')
    await editor.press('Control+Enter')
    await expect(page.getByText('Valor único')).toBeVisible()
    await expect(page.getByText('33', { exact: true })).toBeVisible()

    await editor.fill('SELECT grande_area, COUNT(*) AS total FROM vfact_projeto_pesquisa_resolved GROUP BY grande_area')
    await page.getByRole('button', { name: /Executar/ }).click()
    await expect(page.getByText(/\d+ linhas/)).toBeVisible()
    // Trocar de tela e voltar mantém a aba, o SQL e o resultado (memória enquanto o app está aberto).
    await page.getByRole('link', { name: 'Chat' }).click()
    await page.getByRole('link', { name: 'Explorar dados' }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 1' })).toHaveAttribute('aria-selected', 'true')
    await expect(editor).toHaveValue(/GROUP BY grande_area/)
    await expect(page.getByText(/\d+ linhas/)).toBeVisible()
    await page.getByRole('tabpanel', { name: 'Consulta 1' }).getByRole('button', { name: /Gráfico/ }).click()
    await page.getByRole('button', { name: 'Fixar no Meu Painel' }).click()
    await page.getByRole('button', { name: 'Salvar no Painel' }).click()
    await expect(page.getByRole('button', { name: 'Fixado no Meu Painel' })).toBeVisible()

    // Fechar a aba volta para a tabela.
    await page.getByRole('button', { name: 'Fechar Consulta 1' }).click()
    await expect(page.getByRole('region', { name: 'Consulta da tabela' })).toBeVisible()

    // Numeração reaproveita o número livre, e a aba pode ser renomeada.
    await page.getByRole('button', { name: 'Consulta SQL', exact: true }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 1' })).toBeVisible()
    await page.getByRole('button', { name: 'Renomear Consulta 1' }).click()
    await page.getByLabel('Nome de Consulta 1').fill('Bolsas por ano')
    await page.getByLabel('Nome de Consulta 1').press('Enter')
    await expect(page.getByRole('tab', { name: 'Bolsas por ano' })).toBeVisible()
    await page.getByRole('button', { name: 'Nova consulta' }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 2' })).toBeVisible()
    // Abas ligadas aos painéis, dentro da tela Consulta SQL, e botão de nova consulta fora da lista de abas.
    await expect(page.getByRole('tab', { name: 'Consulta 2' })).toHaveAttribute('aria-controls', 'panel-sql-2')
    await expect(page.getByRole('tabpanel', { name: 'Consulta 2' })).toBeVisible()
    await expect(page.getByRole('tablist').getByRole('button', { name: 'Nova consulta' })).toHaveCount(0)
    await expect(page.getByRole('group', { name: 'Visualização dos dados' }).getByRole('button', { name: 'Consulta SQL' })).toHaveAttribute('aria-pressed', 'true')

    expect(getErrors()).toEqual([])
  })

  test('mantém área do gráfico ampla no construtor em tela Full HD (1920x1080)', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await page.setViewportSize({ width: 1920, height: 1080 })
    await installTauriMock(page)
    await page.goto('/#/explorar')

    await page.getByRole('button', { name: 'Gráfico', exact: true }).click()
    const grafico = page.getByRole('region', { name: 'Gráfico montado' })
    await expect(grafico).toBeVisible()

    const box = await grafico.boundingBox()
    expect(box).not.toBeNull()
    // Em 1920px com container max-w-[1600px] e 3 colunas, a área central do gráfico fica em ~860px (vs ~670px com max-w-7xl).
    expect(box!.width).toBeGreaterThanOrEqual(800)

    expect(getErrors()).toEqual([])
  })
})
