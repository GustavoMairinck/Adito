import { expect, test } from '@playwright/test'
import { installTauriMock, trackPageErrors } from './helpers/tauriMock'

test.describe('Aba Início — Pesquisa (Horizon) e Extensão (SRC) sem token de API', () => {
  test('abre diretamente em Início sem token de IA, sem bloqueios, e navega nas 3 sub-abas', async ({ page }) => {
    const getErrors = trackPageErrors(page)
    await installTauriMock(page, { llmConfigured: false })
    await page.goto('/')

    await expect(page).toHaveURL(/#\/inicio/)
    await expect(page.getByRole('heading', { name: 'Início' })).toBeVisible()
    await expect(page.getByTestId('inicio-tab-visao-geral')).toBeVisible()
    await expect(page.locator('[data-testid^="kpi-vg-"]')).toHaveCount(4)
    await expect(page.getByTestId('kpi-vg-projetos')).toHaveText('236')
    await expect(page.getByTestId('kpi-vg-acoes')).toHaveText('207')
    await expect(page.getByTestId('kpi-vg-bolsas')).toHaveText('680')
    await expect(page.getByTestId('kpi-vg-publico')).toHaveText('4.120')
    await expect(page.getByTestId('inicio-atalho-pesquisa')).toHaveCount(0)
    await expect(page.getByTestId('inicio-atalho-extensao')).toHaveCount(0)
    await expect(page.getByTestId('inicio-chart-vg-evolucao')).toBeVisible()
    await expect(page.getByTestId('inicio-chart-vg-publico')).toBeVisible()
    await expect(page.getByTestId('inicio-abrir-chat')).toContainText('Perguntar no Chat')
    await expect(page.getByTestId('inicio-escopo-campus')).toContainText('Campus Serra')
    await expect(page.locator('#inicio-filtro-campus')).toHaveCount(0)
    // Sem banner intrusivo de falta de IA na abertura
    await expect(page.getByTestId('inicio-chat-sem-ia-aviso')).toHaveCount(0)

    // Sub-aba Pesquisa e Produção: 4 KPIs, gráficos com troca de tipo e link discreto para Explorar dados (sem tabela)
    await page.getByTestId('inicio-subtab-pesquisa').click()
    await expect(page.getByTestId('inicio-tab-pesquisa')).toBeVisible()
    await expect(page.locator('[data-testid^="kpi-pesq-"]')).toHaveCount(4)
    await expect(page.getByTestId('kpi-pesq-projetos')).toHaveText('215')
    await expect(page.getByTestId('kpi-pesq-obras')).toHaveText('1.232')
    await expect(page.getByTestId('inicio-chart-pesq-producao-anual')).toBeVisible()
    await expect(page.getByTestId('inicio-busca-tabela')).toHaveCount(0)
    await expect(page.getByTestId('inicio-pesq-ir-explorar')).toBeVisible()

    // Trocar formato do gráfico igual ao Chat (série única aceita Pizza; multi-série aceita Área/Barras e desabilita Pizza)
    const prodChartCard = page.getByTestId('inicio-chart-pesq-producao-tipo')
    await prodChartCard.locator('[data-chart-type="pie"]').click()
    await expect(prodChartCard.locator('[data-chart-type="pie"]')).toHaveAttribute('aria-pressed', 'true')
    const evolChartCard = page.getByTestId('inicio-chart-pesq-evolucao')
    await expect(evolChartCard.locator('[data-chart-type="pie"]')).toHaveAttribute('aria-disabled', 'true')
    await evolChartCard.locator('[data-chart-type="area"]').click()
    await expect(evolChartCard.locator('[data-chart-type="area"]')).toHaveAttribute('aria-pressed', 'true')

    // Sub-aba Extensão e Comunidade: 4 KPIs, gráficos limpos e link discreto para Explorar dados (sem tabela)
    await page.getByTestId('inicio-subtab-extensao').click()
    await expect(page.getByTestId('inicio-tab-extensao')).toBeVisible()
    await expect(page.locator('[data-testid^="kpi-ext-"]')).toHaveCount(4)
    await expect(page.getByTestId('kpi-ext-acoes')).toHaveText('207')
    await expect(page.getByTestId('kpi-ext-publico')).toHaveText('4.120')
    await expect(page.getByTestId('kpi-ext-certificados')).toHaveText('4.890')
    await expect(page.getByTestId('kpi-ext-extensionistas')).toHaveText('385')
    await expect(page.getByTestId('inicio-busca-tabela')).toHaveCount(0)
    await expect(page.getByTestId('inicio-ext-ir-explorar')).toBeVisible()

    // Clicar em Perguntar no Chat sem IA configurada mostra orientação com link para Configurações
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

    // Clicar em "Perguntar no Chat" abre conversa nova limpa mesmo havendo histórico salvo
    await page.getByTestId('inicio-abrir-chat').click()
    await expect(page).toHaveURL(/#\/chat/)
    await expect(page.getByRole('heading', { name: /Explore a pesquisa e a extensão/i })).toBeVisible()
    await expect(page.getByText('Panorama de Projetos')).toBeVisible()
    await expect(page.getByLabel('Pergunta sobre pesquisa e extensão')).toHaveValue('')

    // Voltar para Início e clicar numa sugestão envia a pergunta automaticamente em nova conversa
    await page.goto('/#/inicio')
    await page.getByRole('button', { name: /Quem pesquisa sobre Inteligência Artificial/i }).click()
    await expect(page).toHaveURL(/#\/chat/)
    await expect(page.getByText(/Quem trabalha ou pesquisa sobre Inteligência Artificial/i).first()).toBeVisible()
    await expect(page.getByLabel('Pergunta sobre pesquisa e extensão')).toHaveValue('')
    await expect(page.getByRole('button', { name: /Ver SQL Gerado/i }).first()).toBeVisible()

    expect(getErrors()).toEqual([])
  })
})
