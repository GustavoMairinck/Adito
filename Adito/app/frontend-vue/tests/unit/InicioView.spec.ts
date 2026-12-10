import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import InicioView from '@/modules/inicio/views/InicioView.vue'

const callMock = vi.fn()
const pushMock = vi.fn()
const replaceMock = vi.fn()
const mockRoute = { query: {} as Record<string, string> }
const mockUser = ref<{ llm_configured: boolean }>({ llm_configured: false })

vi.mock('@/common/api/core', () => ({
  call: (...args: unknown[]) => callMock(...args),
}))

vi.mock('vue-router', () => ({
  useRoute: () => mockRoute,
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
}))

vi.mock('@/modules/auth/composables/useAuth', () => ({
  useAuth: () => ({ user: mockUser }),
}))

vi.mock('vue3-apexcharts', () => ({
  default: {
    name: 'VueApexCharts',
    props: ['type', 'height', 'options', 'series'],
    template: '<div data-testid="apexchart-stub" />',
  },
}))

describe('modules/inicio/views/InicioView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRoute.query = {}
    mockUser.value = { llm_configured: false }
    callMock.mockImplementation((method: string) => {
      if (method === 'inicio.filtros') {
        return Promise.resolve({
          campi: ['Serra'],
          campus_padrao: 'Serra',
          anos: [2025, 2024],
          pesquisa: { grandes_areas: ['Engenharias'], naturezas_projeto: ['PESQUISA_APLICADA'], programas_fomento: ['pibic'] },
          extensao: { grandes_areas: ['Engenharias'], naturezas: ['Extensão'], tipos_acao: ['Curso'] },
        })
      }
      if (method === 'inicio.visao_geral') {
        return Promise.resolve({
          kpis: {
            projetos_pesquisa: 215,
            acoes_extensao: 207,
            publico_atendido: 4120,
            orientacoes_bolsas: 680,
            investimento_estimado: 320000,
          },
          evolucao_anual: [
            { ano: 2024, projetos_pesquisa: 72, acoes_extensao: 68, orientacoes_bolsas: 145, publico_atendido: 1520 },
          ],
          avisos: ['Valores monetários de bolsas representam estimativas calculadas.'],
        })
      }
      if (method === 'inicio.pesquisa') {
        return Promise.resolve({
          kpis: {
            total_projetos: 215, projetos_completos: 175, projetos_inferidos: 40, projetos_aprovados: 168,
            total_orientacoes: 680, bolsistas_distintos: 210, voluntarios_distintos: 165, investimento_estimado: 320000,
            obras_unicas: 1232, artigos_periodico: 410, softwares_patentes: 62, autores_distintos: 93,
            pesquisadores_lattes: 93, bolsistas_produtividade: 9, grupos_certificados: 28, membros_ativos_grupos: 312, lideres_grupos: 42,
          },
          evolucao_anual: [{ ano: 2024, projetos: 72, orientacoes: 145, obras_unicas: 420 }],
          bolsas_por_programa: [{ programa: 'pibic', bolsistas: 140, voluntarios: 20, total_orientacoes: 160, investimento_estimado: 190000 }],
          producoes_por_tipo: [{ tipo: 'ARTIGO_OU_EVENTO', obras_unicas: 890 }],
          projetos_por_natureza: [{ natureza: 'PESQUISA_APLICADA', total: 145 }],
          avisos: ['Investimento em bolsas é uma estimativa calculada.'],
        })
      }
      if (method === 'inicio.extensao') {
        return Promise.resolve({
          kpis: {
            total_acoes: 207, acoes_extensao: 164, total_participacoes: 6741, publico_distinto: 4120,
            total_certificados: 4890, carga_horaria_total: 24600, extensionistas_distintos: 385,
            acoes_fomento_externo: 34, pendencias_relatorio: 56, acoes_sem_participacao: 114,
          },
          evolucao_anual: [{ ano: 2024, acoes: 68, participacoes: 2400, publico_distinto: 1520 }],
          acoes_por_tipo: [{ tipo_acao: 'Projeto', total: 84 }],
          acoes_por_area: [{ grande_area: 'Engenharias', total: 70 }],
          equipe_por_vinculo: [{ vinculo: 'Aluno', vinculos: 1120, pessoas_distintas: 240 }],
          avisos: ['Ações de extensão não possuem valores monetários.'],
        })
      }
      return Promise.resolve({
        entidade: 'projetos',
        columns: [{ key: 'titulo_projeto', label: 'Título do projeto' }],
        field_formats: {},
        rows: [{ titulo_projeto: 'Projeto Teste' }],
        total: 1,
        page: 1,
        page_size: 10,
        truncated: false,
        export_limit: 5000,
      })
    })
  })

  it('carrega Visão Geral com Campus Serra por padrão sem exigir token de IA', async () => {
    const wrapper = mount(InicioView)
    await flushPromises()

    expect(callMock).toHaveBeenCalledWith('inicio.filtros', {}, expect.any(Object))
    expect(callMock).toHaveBeenCalledWith('inicio.visao_geral', { campus: 'Serra', ano: null }, expect.any(Object))
    expect(wrapper.findAll('[data-testid^="kpi-vg-"]')).toHaveLength(4)
    expect(wrapper.find('[data-testid="kpi-vg-projetos"]').text()).toBe('215')
    expect(wrapper.find('[data-testid="kpi-vg-acoes"]').text()).toBe('207')
    expect(wrapper.find('[data-testid="kpi-vg-bolsas"]').text()).toBe('680')
    expect(wrapper.find('[data-testid="kpi-vg-publico"]').text()).toBe('4.120')
    expect(wrapper.find('[data-testid="inicio-atalho-pesquisa"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="inicio-atalho-extensao"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="inicio-chart-vg-evolucao"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="inicio-chart-vg-publico"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="inicio-abrir-chat"]').text()).toContain('Perguntar no Chat')
    expect(wrapper.find('[data-testid="inicio-escopo-campus"]').text()).toContain('Campus Serra')
    expect(wrapper.find('#inicio-filtro-campus').exists()).toBe(false)
    expect(wrapper.find('[data-testid="inicio-chat-sem-ia-aviso"]').exists()).toBe(false)
  })

  it('alterna entre Visão Geral, Pesquisa e Extensão atualizando a aba ativa', async () => {
    const wrapper = mount(InicioView, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    })
    await flushPromises()

    await wrapper.find('[data-testid="inicio-subtab-pesquisa"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="inicio-tab-pesquisa"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid^="kpi-pesq-"]')).toHaveLength(4)
    expect(wrapper.find('[data-testid="inicio-pesq-ir-explorar"]').exists()).toBe(true)
    expect(callMock).toHaveBeenCalledWith('inicio.pesquisa', expect.objectContaining({ campus: 'Serra' }), expect.any(Object))

    // Gráficos seguem o padrão do Chat com seletor de tipo (Pizza habilitada em série única e desabilitada em multi-série)
    const prodChart = wrapper.find('[data-testid="inicio-chart-pesq-producao-tipo"]')
    const prodPieBtn = prodChart.find('[data-chart-type="pie"]')
    expect(prodPieBtn.attributes('aria-disabled')).toBeUndefined()
    await prodPieBtn.trigger('click')
    expect(prodPieBtn.attributes('aria-pressed')).toBe('true')

    const evolChart = wrapper.find('[data-testid="inicio-chart-pesq-evolucao"]')
    const evolPieBtn = evolChart.find('[data-chart-type="pie"]')
    expect(evolPieBtn.attributes('aria-disabled')).toBe('true')
    const evolAreaBtn = evolChart.find('[data-chart-type="area"]')
    await evolAreaBtn.trigger('click')
    expect(evolAreaBtn.attributes('aria-pressed')).toBe('true')

    await wrapper.find('[data-testid="inicio-subtab-extensao"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-testid="inicio-tab-extensao"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid^="kpi-ext-"]')).toHaveLength(4)
    expect(wrapper.find('[data-testid="inicio-ext-ir-explorar"]').exists()).toBe(true)
    expect(callMock).toHaveBeenCalledWith('inicio.extensao', expect.objectContaining({ campus: 'Serra' }), expect.any(Object))

    // Botão Atualizar recarrega filtros e indicadores da aba ativa (sem disparar inicio.lista)
    callMock.mockClear()
    await wrapper.find('[data-testid="inicio-atualizar-btn"]').trigger('click')
    await flushPromises()
    expect(callMock).toHaveBeenCalledWith('inicio.filtros', {}, expect.any(Object))
    expect(callMock).toHaveBeenCalledWith('inicio.extensao', expect.objectContaining({ campus: 'Serra' }), expect.any(Object))
    expect(callMock).not.toHaveBeenCalledWith('inicio.lista', expect.anything(), expect.anything())
  })

  it('orienta para Configurações ao clicar em Perguntar no Chat sem IA, e navega direto com IA configurada', async () => {
    const wrapper = mount(InicioView)
    await flushPromises()

    await wrapper.find('[data-testid="inicio-abrir-chat"]').trigger('click')
    expect(wrapper.find('[data-testid="inicio-chat-sem-ia-aviso"]').exists()).toBe(true)

    await wrapper.find('[data-testid="inicio-ir-configuracoes-ia"]').trigger('click')
    expect(pushMock).toHaveBeenCalledWith({ path: '/configuracoes', query: { aba: 'ia' } })

    mockUser.value = { llm_configured: true }
    await flushPromises()
    await wrapper.find('[data-testid="inicio-abrir-chat"]').trigger('click')
    expect(pushMock).toHaveBeenCalledWith({
      path: '/chat',
      query: { novo: '1' },
      state: { newChat: true },
    })

    const suggestionBtn = wrapper
      .findAll('button')
      .find((b) => b.text().includes('Inteligência Artificial'))
    expect(suggestionBtn).toBeDefined()
    await suggestionBtn!.trigger('click')
    expect(pushMock).toHaveBeenCalledWith(
      expect.objectContaining({
        path: '/chat',
        query: expect.objectContaining({ enviar: '1' }),
        state: expect.objectContaining({ autoSend: true }),
      }),
    )
  })

  it('omite zeros iniciais de Projetos antes do primeiro ano com registro e exibe Sem registro no tooltip', async () => {
    callMock.mockImplementation((method: string) => {
      if (method === 'inicio.filtros') {
        return Promise.resolve({
          campi: ['Serra'],
          campus_padrao: 'Serra',
          anos: [2024, 2023, 2022, 2021, 2020],
          pesquisa: { grandes_areas: [], naturezas_projeto: [], programas_fomento: [] },
          extensao: { grandes_areas: [], naturezas: [], tipos_acao: [] },
        })
      }
      if (method === 'inicio.visao_geral') {
        return Promise.resolve({
          kpis: {
            projetos_pesquisa: 22,
            acoes_extensao: 50,
            publico_atendido: 900,
            orientacoes_bolsas: 120,
            investimento_estimado: 50000,
          },
          evolucao_anual: [
            { ano: 2020, projetos_pesquisa: 0, acoes_extensao: 8, orientacoes_bolsas: 47, publico_atendido: 45 },
            { ano: 2021, projetos_pesquisa: 0, acoes_extensao: 8, orientacoes_bolsas: 26, publico_atendido: 36 },
            { ano: 2022, projetos_pesquisa: 2, acoes_extensao: 23, orientacoes_bolsas: 24, publico_atendido: 432 },
            { ano: 2023, projetos_pesquisa: 6, acoes_extensao: 17, orientacoes_bolsas: 55, publico_atendido: 716 },
          ],
          avisos: [],
        })
      }
      if (method === 'inicio.pesquisa') {
        return Promise.resolve({
          kpis: {
            total_projetos: 22, projetos_completos: 20, projetos_inferidos: 2, projetos_aprovados: 20,
            total_orientacoes: 120, bolsistas_distintos: 40, voluntarios_distintos: 30, investimento_estimado: 50000,
            obras_unicas: 300, artigos_periodico: 100, softwares_patentes: 10, autores_distintos: 20,
            pesquisadores_lattes: 20, bolsistas_produtividade: 2, grupos_certificados: 10, membros_ativos_grupos: 80, lideres_grupos: 12,
          },
          evolucao_anual: [
            { ano: 2020, projetos: 0, orientacoes: 47, obras_unicas: 157 },
            { ano: 2021, projetos: 0, orientacoes: 26, obras_unicas: 161 },
            { ano: 2022, projetos: 2, orientacoes: 24, obras_unicas: 209 },
          ],
          bolsas_por_programa: [],
          producoes_por_tipo: [],
          projetos_por_natureza: [],
          avisos: [],
        })
      }
      return Promise.resolve({})
    })

    const wrapper = mount(InicioView, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    })
    await flushPromises()

    const vgChart = wrapper.find('[data-testid="inicio-chart-vg-evolucao"]')
    expect(vgChart.text()).toContain('Projetos com ano de início a partir de 2022.')

    const vgApex = vgChart.findComponent({ name: 'VueApexCharts' })
    const vgSeries = vgApex.props('series') as Array<{ name: string; data: Array<number | null> }>
    expect(vgSeries[0]).toEqual({ name: 'Projetos de pesquisa', data: [null, null, 2, 6] })
    expect(vgSeries[1]).toEqual({ name: 'Ações de extensão e ensino', data: [8, 8, 23, 17] })

    const vgOptions = vgApex.props('options') as { tooltip: { custom: (ctx: any) => string } }
    const tooltip2020 = vgOptions.tooltip.custom({
      series: vgSeries.map((s) => s.data),
      dataPointIndex: 0,
      w: { globals: { labels: ['2020', '2021', '2022', '2023'], seriesNames: vgSeries.map((s) => s.name) } },
    })
    expect(tooltip2020).toContain('Sem registro')
    expect(tooltip2020).toContain('47')

    await wrapper.find('[data-testid="inicio-subtab-pesquisa"]').trigger('click')
    await flushPromises()

    const pesqChart = wrapper.find('[data-testid="inicio-chart-pesq-evolucao"]')
    expect(pesqChart.text()).toContain('Projetos com ano de início a partir de 2022.')
    const pesqSeries = pesqChart.findComponent({ name: 'VueApexCharts' }).props('series') as Array<{ name: string; data: Array<number | null> }>
    expect(pesqSeries[0]).toEqual({ name: 'Projetos', data: [null, null, 2] })
    expect(pesqSeries[1]).toEqual({ name: 'Orientações e bolsas', data: [47, 26, 24] })
  })

  it('exibe travessão e nota nos KPIs quando o ano selecionado é anterior ao início da base', async () => {
    callMock.mockImplementation((method: string, params?: Record<string, unknown>) => {
      if (method === 'inicio.filtros') {
        return Promise.resolve({
          campi: ['Serra'],
          campus_padrao: 'Serra',
          anos: [2024, 2022, 2021],
          pesquisa: { grandes_areas: [], naturezas_projeto: [], programas_fomento: [] },
          extensao: { grandes_areas: [], naturezas: [], tipos_acao: [] },
        })
      }
      if (method === 'inicio.visao_geral') {
        const ano = params?.ano as number | null
        return Promise.resolve({
          kpis: {
            projetos_pesquisa: ano === 2021 ? 0 : 22,
            acoes_extensao: 8,
            publico_atendido: 36,
            orientacoes_bolsas: 33,
            investimento_estimado: 15000,
          },
          anos_minimos: {
            projetos_pesquisa: 2022,
            acoes_extensao: 2013,
            orientacoes_bolsas: 2015,
            publico_atendido: 2013,
          },
          evolucao_anual: [
            { ano: ano ?? 2024, projetos_pesquisa: ano === 2021 ? 0 : 16, acoes_extensao: 8, orientacoes_bolsas: 33, publico_atendido: 36 },
          ],
          avisos: [],
        })
      }
      return Promise.resolve({})
    })

    const wrapper = mount(InicioView, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    })
    await flushPromises()

    const anoSelect = wrapper.findComponent({ name: 'AppSelect' })
    anoSelect.vm.$emit('update:modelValue', '2021')
    await flushPromises()

    expect(wrapper.find('[data-testid="kpi-vg-projetos"]').text()).toBe('—')
    expect(wrapper.find('[data-testid="inicio-tab-visao-geral"]').text()).toContain('Sem registro por ano antes de 2022')
    expect(wrapper.find('[data-testid="kpi-vg-acoes"]').text()).toBe('8')
    expect(wrapper.find('[data-testid="kpi-vg-bolsas"]').text()).toBe('33')
  })
})
