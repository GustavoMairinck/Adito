import { expect, test } from '@playwright/test'
import { installTauriMock } from './helpers/tauriMock'

test.describe('Navegação principal e layout', () => {
  test('abre por padrão em Início e navega entre todas as seções do menu lateral sem erros', async ({ page }) => {
    await installTauriMock(page)
    await page.goto('/')

    await expect(page).toHaveURL(/#\/inicio/)
    await expect(page.getByRole('heading', { name: 'Adito', exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByRole('link', { name: 'Administração' })).toHaveCount(0)

    await page.getByRole('link', { name: 'Chat' }).click()
    await expect(page).toHaveURL(/#\/chat/)
    await expect(page.getByLabel('Pergunta sobre pesquisa e extensão')).toBeVisible()

    await page.getByRole('link', { name: 'Meu painel' }).click()
    await expect(page).toHaveURL(/#\/meu-dashboard/)

    await page.getByRole('link', { name: 'Explorar dados' }).click()
    await expect(page).toHaveURL(/#\/explorar/)
    await expect(page.getByRole('heading', { name: 'Explorar dados' })).toBeVisible()

    await page.getByRole('link', { name: 'Configurações' }).click()
    await expect(page).toHaveURL(/#\/configuracoes/)
    await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Provedor de IA' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Contextos de dados' })).toBeVisible()
  })
})
