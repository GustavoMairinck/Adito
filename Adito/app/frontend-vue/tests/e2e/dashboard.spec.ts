import { expect, test } from '@playwright/test'
import { installTauriMock, trackPageErrors } from './helpers/tauriMock'

test.describe('Dashboard legado → redirecionamento para Início', () => {
  test('redireciona /#/dashboard para /#/inicio e renderiza KPIs do Painel sem erros JS', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/dashboard')

    await expect(page).toHaveURL(/#\/inicio/)
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('236')
    await expect(page.getByTestId('kpi-vg-acoes')).toHaveText('207')

    expect(getErrors()).toEqual([])
  })

  test('aplica filtro de ano no Painel, recalcula KPIs e limpa filtros corretamente', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/inicio')

    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('236')
    await page.locator('#inicio-filtro-ano').click()
    await page.getByRole('option', { name: '2023', exact: true }).click()
    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('48')

    await page.getByTestId('inicio-limpar-filtros').click()
    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('236')

    expect(getErrors()).toEqual([])
  })
})
