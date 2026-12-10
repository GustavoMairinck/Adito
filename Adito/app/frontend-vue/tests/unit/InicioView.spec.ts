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
})
