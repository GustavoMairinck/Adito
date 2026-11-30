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
    await expect(page.getByRole('option', { name: /Ações de Extensão/ })).toHaveAttribute('aria-disabled', 'true')
    await page.getByRole('option', { name: /Projetos de Pesquisa/ }).click()

    const consulta = page.getByRole('region', { name: 'Consulta da tabela' })
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()
    await expect(consulta.getByText('Página 1 de 2')).toBeVisible()

    await consulta.getByRole('button', { name: 'Próxima página' }).click()
    await expect(consulta.getByText('26 – 33 de 33')).toBeVisible()

    // Busca textual
    await page.getByPlaceholder('Digite um termo…').fill('Robótica')
    await expect(consulta.getByText('1 – 1 de 1')).toBeVisible()
    await expect(consulta.getByText('Robótica educacional 100%')).toBeVisible()
    await page.getByPlaceholder('Digite um termo…').fill('')
    await expect(consulta.getByText('1 – 25 de 33')).toBeVisible()

    // Gráfico: conta os registros por valor da coluna escolhida
    await consulta.getByRole('button', { name: /Gráfico/ }).click()
    await page.locator('#explorer-group').click()
    await page.getByRole('option', { name: 'grande_area' }).click()
    await expect(consulta.getByText(/valores mais frequentes de grande_area/)).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('roda SQL numa aba, mostra valor único e gráfico e fixa no painel', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/explorar')

    await page.getByRole('button', { name: 'Nova consulta SQL' }).click()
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
    await page.getByRole('button', { name: /Gráfico/ }).click()
    await page.getByRole('button', { name: 'Fixar no painel' }).click()
    await page.getByRole('button', { name: 'Salvar no Painel' }).click()
    await expect(page.getByRole('button', { name: 'Fixado no painel' })).toBeVisible()

    // Fechar a aba volta para a tabela.
    await page.getByRole('button', { name: 'Fechar Consulta 1' }).click()
    await expect(page.getByRole('region', { name: 'Consulta da tabela' })).toBeVisible()

    // Numeração reaproveita o número livre, e a aba pode ser renomeada.
    await page.getByRole('button', { name: 'Nova consulta SQL' }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 1' })).toBeVisible()
    await page.getByRole('button', { name: 'Renomear Consulta 1' }).click()
    await page.getByLabel('Nome de Consulta 1').fill('Bolsas por ano')
    await page.getByLabel('Nome de Consulta 1').press('Enter')
    await expect(page.getByRole('tab', { name: 'Bolsas por ano' })).toBeVisible()
    await page.getByRole('button', { name: 'Nova consulta SQL' }).click()
    await expect(page.getByRole('tab', { name: 'Consulta 2' })).toBeVisible()
    // Abas ligadas aos painéis e botão de nova consulta fora da lista de abas.
    await expect(page.getByRole('tab', { name: 'Consulta 2' })).toHaveAttribute('aria-controls', 'panel-sql-2')
    await expect(page.getByRole('tabpanel', { name: 'Consulta 2' })).toBeVisible()
    await expect(page.getByRole('tablist').getByRole('button', { name: 'Nova consulta SQL' })).toHaveCount(0)

    expect(getErrors()).toEqual([])
  })
})
