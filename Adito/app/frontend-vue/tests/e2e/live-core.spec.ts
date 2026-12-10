import { expect, test } from '@playwright/test'
import { installLiveBridge, trackPageErrors } from './helpers/tauriMock'

const bridgeUrl = process.env.E2E_BRIDGE_URL || 'http://127.0.0.1:18765'

test.describe('E2E Live — Frontend + Núcleo Python real (dados.db)', () => {
  test('redireciona /#/dashboard para /#/inicio, carrega dados reais e contextos de Administração sem erros JS', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installLiveBridge(page, bridgeUrl)

    await page.goto('/#/dashboard')
    await expect(page).toHaveURL(/#\/inicio/)
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByTestId('inicio-escopo-campus')).toContainText('Campus Serra')

    const projetosKpi = page.getByTestId('kpi-vg-projetos')
    await expect.poll(async () => {
      const txt = (await projetosKpi.textContent())?.trim() || ''
      return txt !== '' && txt !== '…' && txt !== '0'
    }, { timeout: 10000 }).toBe(true)

    await page.getByTestId('inicio-subtab-pesquisa').click()
    await expect(page.getByTestId('inicio-tab-pesquisa')).toBeVisible()
    const pesqProjetosKpi = page.getByTestId('kpi-pesq-projetos')
    await expect.poll(async () => {
      const txt = (await pesqProjetosKpi.textContent())?.trim() || ''
      return txt !== '' && txt !== '…' && txt !== '0'
    }, { timeout: 10000 }).toBe(true)
    await expect(page.getByTestId('inicio-chart-pesq-evolucao')).toBeVisible()
    await expect(page.getByTestId('inicio-pesq-ir-explorar')).toBeVisible()

    await page.goto('/#/configuracoes?aba=contextos')
    await expect(page.getByText('Contextos carregados')).toBeVisible()
    await expect(page.getByText('pesquisa-extensao-ifes')).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('filtra Início por ano real do dados.db, recalcula KPIs e limpa filtros', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installLiveBridge(page, bridgeUrl)
    await page.goto('/#/inicio')

    const projetosKpi = page.getByTestId('kpi-vg-projetos')
    await expect.poll(async () => {
      const txt = (await projetosKpi.textContent())?.trim() || ''
      return txt !== '' && txt !== '…' && txt !== '0'
    }, { timeout: 10000 }).toBe(true)
    const projetosAntes = ((await projetosKpi.textContent()) || '').trim()

    const anoSelect = page.locator('#inicio-filtro-ano')
    await anoSelect.click()
    const options = page.getByRole('option')
    await expect.poll(async () => options.count()).toBeGreaterThan(2)
    await options.nth(1).click()

    await expect.poll(async () => {
      const txt = ((await projetosKpi.textContent()) || '').trim()
      return txt === '…' ? projetosAntes : txt
    }, { timeout: 10000 }).not.toBe(projetosAntes)

    await page.getByTestId('inicio-limpar-filtros').click()
    await expect(projetosKpi).toHaveText(projetosAntes)

    expect(getErrors()).toEqual([])
  })
})
