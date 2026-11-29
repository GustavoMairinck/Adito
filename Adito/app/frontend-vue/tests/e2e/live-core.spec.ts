import { expect, test } from '@playwright/test'
import { installLiveBridge, trackPageErrors } from './helpers/tauriMock'

const bridgeUrl = process.env.E2E_BRIDGE_URL || 'http://127.0.0.1:18765'

test.describe('E2E Live — Frontend + Núcleo Python real (dados.db)', () => {
  test('carrega Dashboard e contextos de Administração com registros reais no dados.db sem erros JS', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installLiveBridge(page, bridgeUrl)

    await page.goto('/#/dashboard')
    await expect(page.getByText('Investimento estimado')).toBeVisible()
    await expect(page.getByText('Top 10 projetos por investimento')).toBeVisible()
    await expect(page.locator('table tbody tr').first()).toBeVisible()

    await page.goto('/#/configuracoes?aba=contextos')
    await expect(page.getByText('Contextos carregados')).toBeVisible()
    await expect(page.getByText('pesquisa-extensao-ifes')).toBeVisible()

    expect(getErrors()).toEqual([])
  })

  test('filtra Dashboard por ano real do dados.db e atualiza KPIs', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installLiveBridge(page, bridgeUrl)
    await page.goto('/#/dashboard')
    await expect(page.locator('table tbody tr').first()).toBeVisible()

    const projetosCard = page.locator('.premium-card', { hasText: 'Projetos distintos no filtro' })
    await expect(projetosCard).not.toContainText('...')
    const projetosAntes = (await projetosCard.textContent()) || ''

    const anoSelect = page.locator('#dashboard-filter-ano')
    await anoSelect.click()
    const options = page.getByRole('option')
    await expect.poll(async () => options.count()).toBeGreaterThan(2)
    await options.nth(1).click()
    await expect.poll(async () => {
      const txt = (await projetosCard.textContent()) || ''
      return txt.includes('...') ? projetosAntes : txt
    }, { timeout: 5000 }).not.toBe(projetosAntes)

    expect(getErrors()).toEqual([])
  })
})
