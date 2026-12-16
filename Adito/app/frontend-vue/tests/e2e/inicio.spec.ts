import { expect, test } from '@playwright/test'
import { installTauriMock, trackPageErrors } from './helpers/tauriMock'

test.describe('Aba Início — Navegação em 2 níveis (Visão Geral, Pesquisa e Extensão)', () => {
  test('abre em Visão Geral sem token de IA, navega em 2 níveis por Pesquisa e Extensão com KPIs, gráficos e detalhes', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page, { llmConfigured: false })
    await page.goto('/')

    // 1º nível em Visão Geral (sem 2º nível nem barra de busca)
    await expect(page).toHaveURL(/#\/inicio/)
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByTestId('inicio-portal-tabs')).toBeVisible()
    await expect(page.getByTestId('inicio-portal-subtabs')).toHaveCount(0)
    await expect(page.getByTestId('inicio-tab-visao-geral')).toBeVisible()
    await expect(page.locator('[data-testid^="kpi-vg-"]')).toHaveCount(4)
    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('236')
    await expect(page.getByTestId('kpi-vg-acoes')).toHaveText('207')
    await expect(page.getByTestId('inicio-chat-sem-ia-aviso')).toHaveCount(0)

    // Entrar em Pesquisa e Produção → abre no Resumo + 8 sub-abas no 2º nível
    await page.getByTestId('inicio-subtab-pesquisa').click()
    await expect(page).toHaveURL(/#\/inicio\/pesquisa/)
    await expect(page.getByTestId('inicio-tab-pesquisa')).toBeVisible()
    await expect(page.locator('[data-testid="inicio-portal-subtabs"] a')).toHaveCount(8)
    await expect(page.getByTestId('kpi-pesq-projetos')).toHaveText('215')

    // Troca de formato de gráfico no Resumo de Pesquisa
    const prodChartCard = page.getByTestId('inicio-chart-pesq-producao-tipo')
    await prodChartCard.locator('[data-chart-type="pie"]').click()
    await expect(prodChartCard.locator('[data-chart-type="pie"]')).toHaveAttribute('aria-pressed', 'true')

    // Sub-aba Pesquisadores dentro de Pesquisa e Produção
    await page.getByTestId('portal-tab-pesquisadores').click()
    await expect(page).toHaveURL(/#\/inicio\/pesquisadores/)
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByTestId('catalogo-kpis')).toBeVisible()
    await expect(page.getByTestId('kpi-cat-pesq-total')).toHaveText('62')
    await expect(page.getByTestId('catalogo-graficos')).toBeVisible()
    await page.getByTestId('catalogo-busca-input').fill('joao')
    await page.getByTestId('catalogo-item-10').click()
    await expect(page).toHaveURL(/#\/inicio\/pesquisadores\/10/)
    await expect(page.getByTestId('detalhe-cabecalho')).toContainText('João Silva')
    await expect(page.getByTestId('detalhe-link-lattes')).toHaveAttribute('href', 'http://lattes.cnpq.br/1234567890123456')

    // Entrar em Extensão e Comunidade → abre no Resumo + 7 sub-abas no 2º nível
    await page.getByTestId('inicio-subtab-extensao').click()
    await expect(page).toHaveURL(/#\/inicio\/extensao/)
    await expect(page.getByTestId('inicio-tab-extensao')).toBeVisible()
    await expect(page.locator('[data-testid="inicio-portal-subtabs"] a')).toHaveCount(7)
    await expect(page.getByTestId('kpi-ext-acoes')).toHaveText('207')

    // Sub-aba Extensionistas e Pendências dentro de Extensão
    await page.getByTestId('portal-tab-ext-extensionistas').click()
    await expect(page).toHaveURL(/#\/inicio\/extensao\/extensionistas/)
    await expect(page.getByTestId('catalogo-kpis')).toBeVisible()
    await expect(page.getByTestId('catalogo-graficos')).toBeVisible()

    await page.getByTestId('portal-tab-ext-pendencias').click()
    await expect(page).toHaveURL(/#\/inicio\/extensao\/pendencias/)
    await expect(page.getByTestId('catalogo-lista')).toContainText('Relatório pendente')

    // Voltar para Visão Geral e testar orientação de Chat sem IA
    await page.getByTestId('inicio-subtab-visao-geral').click()
    await expect(page).toHaveURL(/#\/inicio/)
    await page.getByTestId('inicio-abrir-chat').click()
    await expect(page.getByTestId('inicio-chat-sem-ia-aviso')).toBeVisible()
    await page.getByTestId('inicio-ir-configuracoes-ia').click()
    await expect(page).toHaveURL(/#\/configuracoes\?aba=ia/)

    expect(getErrors()).toEqual([])
  })

  test('com IA configurada, Perguntar no Chat abre conversa limpa preservando histórico e sugestão envia automaticamente', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page, { llmConfigured: true })
    await page.goto('/#/inicio')

    await page.getByTestId('inicio-abrir-chat').click()
    await expect(page).toHaveURL(/#\/chat/)
    await expect(page.getByRole('heading', { name: /Explore a pesquisa e a extensão/i })).toBeVisible()
    await expect(page.getByText('Panorama de Projetos')).toBeVisible()
    await expect(page.getByLabel('Pergunta sobre pesquisa e extensão')).toHaveValue('')

    await page.goto('/#/inicio')
    await page.getByRole('button', { name: /Quem pesquisa sobre Inteligência Artificial/i }).click()
    await expect(page).toHaveURL(/#\/chat/)
    await expect(page.getByText(/Quem trabalha ou pesquisa sobre Inteligência Artificial/i).first()).toBeVisible()
    await expect(page.getByLabel('Pergunta sobre pesquisa e extensão')).toHaveValue('')
    await expect(page.getByRole('button', { name: /Ver SQL Gerado/i }).first()).toBeVisible()

    expect(getErrors()).toEqual([])
  })
})
