import { expect, test } from '@playwright/test'
import { installLiveBridge, trackPageErrors } from './helpers/tauriMock'

const bridgeUrl = process.env.E2E_BRIDGE_URL || 'http://127.0.0.1:18765'

test.describe('E2E Live — Frontend + Núcleo Python real (dados.db)', () => {
  test('redireciona /#/dashboard para /#/inicio, navega em 2 níveis por Pesquisa e Extensão reais sem erros JS', async ({ page }) => {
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

    // Pesquisa e Produção → Grupos → Detalhe real
    await page.getByTestId('inicio-subtab-pesquisa').click()
    await expect(page).toHaveURL(/#\/inicio\/pesquisa/)
    await page.getByTestId('portal-tab-grupos').click()
    await expect(page).toHaveURL(/#\/inicio\/grupos/)
    await expect(page.getByTestId('catalogo-kpis')).toBeVisible()
    await expect(page.getByTestId('catalogo-graficos')).toBeVisible()
    await page.locator('[data-testid^="catalogo-item-"]').first().click()
    await expect(page.getByTestId('detalhe-cabecalho')).toBeVisible()

    // Extensão e Comunidade → Extensionistas → Perfil real
    await page.getByTestId('inicio-subtab-extensao').click()
    await expect(page).toHaveURL(/#\/inicio\/extensao/)
    await page.getByTestId('portal-tab-ext-extensionistas').click()
    await expect(page).toHaveURL(/#\/inicio\/extensao\/extensionistas/)
    await expect(page.getByTestId('catalogo-kpis')).toBeVisible()
    await page.locator('[data-testid^="catalogo-item-"]').first().click()
    await expect(page.getByTestId('detalhe-cabecalho')).toBeVisible()

    await page.goto('/#/configuracoes?aba=contextos')
    await expect(page.getByText('Contextos carregados')).toBeVisible()
    await expect(page.getByText('pesquisa-extensao-ifes')).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('filtra Visão Geral por ano real do dados.db, recalcula KPIs e limpa filtros', async ({ page }) => {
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
