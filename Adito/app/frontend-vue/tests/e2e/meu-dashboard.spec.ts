import { expect, test } from '@playwright/test'
import { installTauriMock, trackPageErrors } from './helpers/tauriMock'

test.describe('Meu painel — Pinning e gestão de widgets', () => {
  test('fixa análise do chat no painel, visualiza gráfico salvo e exclui widget sem erros JS', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/chat')

    // Envia pergunta e fixa a resposta no painel
    const input = page.getByLabel('Pergunta sobre pesquisa e extensão')
    await input.fill('Quantos projetos existem por grande área?')
    await input.press('Enter')

    await expect(page.getByText(/existem 236 projetos de pesquisa ativos no Campus Serra/i)).toBeVisible()
    await page.getByRole('button', { name: /Fixar no Meu Painel/i }).last().click()

    await expect(page.getByRole('heading', { name: 'Fixar no Meu Painel' })).toBeVisible()
    const titleInput = page.getByPlaceholder('Ex: Evolução de Pagamentos')
    await titleInput.fill('Projetos por Grande Área (E2E)')
    await page.getByRole('button', { name: /Salvar no Painel/i }).click()

    // Navega para Meu painel e confirma que tanto o widget inicial quanto o recém-fixado aparecem
    await page.getByRole('link', { name: 'Meu painel' }).click()
    await expect(page).toHaveURL(/#\/meu-dashboard/)
    await expect(page.getByText('Bolsas por Ano', { exact: true })).toBeVisible()
    await expect(page.getByText('Projetos por Grande Área (E2E)', { exact: true })).toBeVisible()

    // Exclui o widget recém-criado e valida que desaparece da tela
    await page.getByRole('button', { name: 'Excluir Painel' }).last().click()
    const confirmBtn = page.getByRole('button', { name: /Confirmar|Excluir|Remover/i }).last()
    if (await confirmBtn.isVisible().catch(() => false)) {
      await confirmBtn.click()
    }
    await expect(page.getByText('Projetos por Grande Área (E2E)', { exact: true })).toBeHidden()

    expect(getErrors()).toEqual([])
  })

  test('revisa botões do Meu Painel, auto layout, renomear, ordenação de tabela, Explorar Dados e escala de fonte', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await page.setViewportSize({ width: 1366, height: 860 })
    await installTauriMock(page)
    await page.goto('/#/meu-dashboard')

    await expect(page.getByText('Bolsas por Ano', { exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Atualizar dados' }).first()).toBeVisible()
    await expect(page.getByRole('button', { name: 'Auto layout' })).toBeVisible()

    // Padrões de layout em dropdown único na ordem definida, desabilitando opções sem indicador
    const presetsSelect = page.getByRole('combobox', { name: 'Padrões de layout' })
    await expect(presetsSelect).toBeVisible()
    await presetsSelect.click()
    const presetOptions = page.getByRole('option')
    await expect(presetOptions).toHaveText([
      'Indicadores à esquerda',
      'Indicadores à direita',
      'Indicadores no topo',
      'Gráficos no topo',
      'Tabelas no topo',
    ])
    await expect(page.getByRole('option', { name: 'Indicadores à esquerda' })).toHaveAttribute('aria-disabled', 'true')
    await expect(page.getByRole('option', { name: 'Indicadores no topo' })).toHaveAttribute('aria-disabled', 'true')
    await page.keyboard.press('Escape')

    // Renomear título do card inline
    await page.getByRole('button', { name: 'Renomear card' }).first().click()
    const renameInput = page.getByLabel('Novo título do card')
    await renameInput.fill('Bolsas Renomeado')
    await renameInput.press('Enter')
    await expect(page.getByText('Bolsas Renomeado', { exact: true })).toBeVisible()

    // Ordenação clicável na tabela do card
    const firstColBtn = page.locator('table thead th button').first()
    await firstColBtn.click()
    await expect(page.getByRole('button', { name: 'Redefinir ordenação' })).toBeVisible()

    // Troca o tipo de visualização pelo dropdown no rodapé (Tabela → Barras horizontais)
    const typeSelect = page.getByRole('combobox', { name: 'Tipo de visualização' }).first()
    await expect(typeSelect).toBeVisible()
    await typeSelect.click()
    await page.getByRole('option', { name: 'Barras horizontais' }).click()
    await expect(page.locator('.apexcharts-bar-series').first()).toBeVisible()

    // Expande o card pelo botão de expandir e restaura sem erros
    await page.getByRole('button', { name: 'Expandir card' }).first().click()
    await expect(page.getByRole('button', { name: 'Restaurar tamanho do card' }).first()).toBeVisible()

    // Testa mudança de escala de fonte para "muito-grande" (155%) garantindo zero overflow horizontal
    await page.evaluate(() => {
      document.documentElement.dataset.fontScale = 'muito-grande'
    })
    await page.waitForTimeout(200)
    const docOverflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(docOverflow).toBeLessThanOrEqual(1)

    // Valida que a busca na sidebar não exibe contorno verde externo ao focar
    await page.getByRole('button', { name: 'Buscar conversas' }).click()
    const searchInput = page.getByLabel('Filtrar conversas')
    await searchInput.focus()
    const outlineStyle = await searchInput.evaluate((el) => getComputedStyle(el).outlineStyle)
    expect(outlineStyle).toBe('none')

    // Cards vindos do Chat não exibem "Editar gráfico", mas permitem consultar o SQL no modal e abrir na Consulta SQL
    await expect(page.getByRole('button', { name: 'Editar gráfico' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Ver consulta SQL' }).first().click()
    const sqlDialog = page.getByRole('dialog', { name: 'Consulta SQL do card' })
    await expect(sqlDialog).toBeVisible()
    await sqlDialog.getByRole('button', { name: 'Abrir na Consulta SQL' }).click()
    await expect(page).toHaveURL(/#\/explorar/)

    expect(getErrors()).toEqual([])
  })

  test('gera relatório do Meu Painel escolhendo cards, título e exibindo pré-visualização com Exportar PDF', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page)
    await page.goto('/#/meu-dashboard')

    await expect(page.getByText('Bolsas por Ano', { exact: true })).toBeVisible()
    const reportBtn = page.getByRole('button', { name: 'Gerar relatório' })
    await expect(reportBtn).toBeEnabled()
    await reportBtn.click()

    const form = page.getByTestId('report-form')
    await expect(form).toBeVisible()
    await form.getByLabel('Título do relatório').fill('Relatório Executivo do Painel')
    await form.getByRole('button', { name: 'Gerar relatório' }).click()

    const reportPreview = page.getByTestId('report-message')
    await expect(reportPreview).toBeVisible()
    await expect(reportPreview.getByText('Relatório Executivo do Painel')).toBeVisible()
    await expect(reportPreview.getByRole('button', { name: 'Copiar' })).toBeVisible()
    await expect(reportPreview.getByRole('button', { name: 'Exportar PDF' })).toBeVisible()

    // Volta para editar seleção e fecha o modal sem erros
    await page.getByRole('button', { name: 'Editar seleção' }).click()
    await expect(page.getByTestId('report-form')).toBeVisible()
    await page.getByRole('button', { name: 'Fechar relatório' }).click()
    await expect(page.getByRole('dialog', { name: 'Gerar relatório do Meu Painel' })).toHaveCount(0)

    expect(getErrors()).toEqual([])
  })
})
