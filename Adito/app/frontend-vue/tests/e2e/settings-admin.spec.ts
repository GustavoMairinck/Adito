import { expect, test } from '@playwright/test'
import { installTauriMock } from './helpers/tauriMock'

test.describe('Configurações unificadas', () => {
  test('permite testar, salvar e trocar para provedor local em Configurações', async ({ page }) => {
    await installTauriMock(page, { llmConfigured: false })
    await page.goto('/#/configuracoes')

    await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible()
    await expect(page.getByText('Não configurada')).toBeVisible()

    const keyInput = page.getByLabel(/Chave API/i)
    await keyInput.fill('chave-valida-e2e')
    await page.getByRole('button', { name: /Testar e salvar|Salvar/i }).click()

    await expect(page.getByText(/Chave válida e guardada/i)).toBeVisible()
    await expect(page.getByText('Configurada', { exact: true })).toBeVisible()

    // Alterna para Ollama local sem chave via dropdown customizado e confirma privacidade 100% local
    await page.getByRole('combobox', { name: 'Provedor' }).click()
    await page.getByRole('option', { name: /Ollama \(Local\)/i }).click()
    await expect(page.getByText(/100% local — nenhum dado sai do seu computador/i)).toBeVisible()
    await page.getByRole('button', { name: /Testar e salvar/i }).click()
    await expect(page.getByText(/provedor local/i)).toBeVisible()
  })

  test('redireciona /admin para /configuracoes e exibe as 5 abas, Aparência com tamanho da fonte, aviso de busca semântica e sem Base de conhecimento nem SQLite Vec', async ({ page }) => {
    await installTauriMock(page, { llmProvider: 'openai', semVetores: true })
    await page.goto('/#/admin')

    await expect(page).toHaveURL(/#\/configuracoes/)
    await expect(page.getByRole('tab', { name: 'Provedor de IA' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Contextos de dados' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Auditoria SQL' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Aparência' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Sistema' })).toBeVisible()
    await expect(page.getByText('Base de conhecimento')).toHaveCount(0)

    await page.getByRole('tab', { name: 'Contextos de dados' }).click()
    await expect(page.getByText('Contextos carregados')).toBeVisible()
    await expect(page.getByText('pesquisa-extensao-ifes')).toBeVisible()

    await page.getByRole('tab', { name: 'Aparência' }).click()
    await expect(page.getByRole('heading', { name: 'Tamanho da fonte' })).toBeVisible()
    await expect(page.getByTestId('font-scale-preview')).toBeVisible()

    await page.getByRole('tab', { name: 'Sistema' }).click()
    await expect(page.getByText('Status do Ecossistema')).toBeVisible()
    await expect(page.getByText('Versão do Sistema')).toBeVisible()
    await expect(page.getByText('IA em Operação')).toBeVisible()
    await expect(page.getByText('Busca semântica de valores desligada')).toBeVisible()
    await expect(page.getByText('SQLite Vec')).toHaveCount(0)
  })
})
