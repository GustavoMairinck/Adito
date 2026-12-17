import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import InicioPortalNav from '@/modules/inicio/components/InicioPortalNav.vue'
import InicioCatalogoView from '@/modules/inicio/views/InicioCatalogoView.vue'
import InicioDetalheView from '@/modules/inicio/views/InicioDetalheView.vue'

const callMock = vi.fn()
const openExternalUrlMock = vi.fn()
const dadosReloadSeqMock = ref(0)

vi.mock('@/common/api/core', () => ({
  call: (...args: unknown[]) => callMock(...args),
}))

vi.mock('@/common/utils/externalUrl', () => ({
  openExternalUrl: (...args: unknown[]) => openExternalUrlMock(...args),
}))

vi.mock('@/common/composables/useAtualizacoes', () => ({
  useAtualizacoes: () => ({ dadosReloadSeq: dadosReloadSeqMock }),
}))

vi.mock('@/modules/chat/components/ChatResultChart.vue', () => ({
  default: { template: '<div data-testid="mock-chart" />' },
}))

function makeRouter(initialPath = '/inicio') {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/inicio', component: { template: '<div />' } },
      { path: '/inicio/pesquisa', component: { template: '<div />' } },
      { path: '/inicio/extensao', component: { template: '<div />' } },
      { path: '/inicio/extensao/:sub', component: { template: '<div />' } },
      { path: '/inicio/extensao/:sub/:id', component: { template: '<div />' } },
      { path: '/inicio/:cat', component: { template: '<div />' } },
      { path: '/inicio/:cat/:id', component: { template: '<div />' } },
    ],
  })
  void router.push(initialPath)
  return router
}

describe('Portal Início — Navegação em 2 Níveis, Catálogos e Detalhes', () => {
  beforeEach(() => {
    callMock.mockReset()
    openExternalUrlMock.mockReset()
    dadosReloadSeqMock.value = 0
  })

  it('exibe 3 abas no 1º nível e sub-barras dedicadas em Pesquisa (8) e Extensão (7)', async () => {
    const router = makeRouter('/inicio')
    await router.isReady()

    const wrapper = mount(InicioPortalNav, { global: { plugins: [router] } })
    await flushPromises()

    // Visão Geral: 3 abas no 1º nível, sem 2º nível
    expect(wrapper.get('[data-testid="inicio-subtab-visao-geral"]').text()).toBe('Visão Geral')
    expect(wrapper.get('[data-testid="inicio-subtab-pesquisa"]').text()).toBe('Pesquisa e Produção')
    expect(wrapper.get('[data-testid="inicio-subtab-extensao"]').text()).toBe('Extensão e Comunidade')
    expect(wrapper.find('[data-testid="inicio-portal-subtabs"]').exists()).toBe(false)

    // Pesquisa e Produção: 8 sub-abas no 2º nível
    await router.push('/inicio/pesquisa')
    await flushPromises()
    expect(wrapper.find('[data-testid="inicio-portal-subtabs"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid="inicio-portal-subtabs"] a')).toHaveLength(8)

    // Extensão e Comunidade: 7 sub-abas no 2º nível
    await router.push('/inicio/extensao')
    await flushPromises()
    expect(wrapper.findAll('[data-testid="inicio-portal-subtabs"] a')).toHaveLength(7)
    expect(wrapper.get('[data-testid="portal-tab-ext-extensionistas"]').text()).toBe('Extensionistas')
    expect(wrapper.get('[data-testid="portal-tab-ext-pendencias"]').text()).toBe('Pendências')
  })

  it('renderiza 2 gráficos e lista paginada no catálogo com transparência de estimativa', async () => {
    callMock.mockResolvedValueOnce({
      tipo: 'bolsas',
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
      filtros_disponiveis: { programas: ['PIBIC'], modalidades: ['Bolsista'], agencias: ['CNPq'], anos: [2024] },
      kpis: [
        { key: 'cat-bol-total', title: 'Orientações e bolsas', value: 653, subtitle: 'No recorte', format: 'int' },
        { key: 'cat-bol-bols', title: 'Bolsistas', value: 400, subtitle: 'Com bolsa', format: 'int' },
        { key: 'cat-bol-vol', title: 'Voluntários', value: 253, subtitle: 'Voluntárias', format: 'int' },
        { key: 'cat-bol-fomento', title: 'Fomento estimado', value: 8400, subtitle: 'Estimativa', format: 'currency' },
      ],
      graficos: [
        {
          id: 'bolsas-ano',
          title: 'Orientações por ano',
          subtitle: 'Campus Serra',
          default_type: 'line',
          categories: ['2024'],
          series: [{ name: 'Orientações', data: [42] }],
        },
        {
          id: 'bolsas-programa',
          title: 'Orientações por programa de fomento',
          subtitle: 'Top 8',
          default_type: 'horizontal_bar',
          categories: ['PIBIC'],
          series: [{ name: 'Orientações', data: [42] }],
        },
      ],
      items: [
        {
          id: '200',
          ano: 2024,
          programa: 'PIBIC',
          modalidade: 'Bolsista',
          titulo_plano: 'Classificação de Imagens',
          orientador: 'João Silva',
          estudante: 'Ana Estudante',
          investimento_estimado: 8400,
        },
      ],
    })
    const router = makeRouter('/inicio/bolsas')
    await router.isReady()

    const wrapper = mount(InicioCatalogoView, {
      props: { tipo: 'bolsas' },
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(wrapper.get('[data-testid="catalogo-kpis"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="kpi-cat-bol-total"]').text()).toBe('653')
    expect(wrapper.get('[data-testid="catalogo-graficos"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid^="catalogo-chart-"]')).toHaveLength(2)
    expect(wrapper.get('[data-testid="catalogo-item-200"]').text()).toContain('Classificação de Imagens')
    expect(wrapper.get('[data-testid="catalogo-item-200"]').text()).toContain('Estimativa:')
  })

  it('exibe estado 404 amigável quando detalhe retorna status 404', async () => {
    callMock.mockRejectedValueOnce({ status: 404, message: 'Não encontrado' })
    const router = makeRouter('/inicio/projetos/999999')
    await router.isReady()

    const wrapper = mount(InicioDetalheView, {
      props: { tipo: 'projeto', id: '999999' },
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(wrapper.get('[data-testid="detalhe-nao-encontrado"]').text()).toContain(
      'Registro não encontrado no Campus Serra',
    )
  })

  it('exibe badge de bolsa de produtividade sem duplicar prefixo PQ (PQ / DT)', async () => {
    callMock.mockResolvedValueOnce({
      tipo: 'pesquisadores',
      total: 2,
      page: 1,
      page_size: 20,
      total_pages: 1,
      filtros_disponiveis: { titulacoes: ['Doutorado'], grandes_areas: [] },
      kpis: [],
      graficos: [],
      items: [
        { id: '10', nome: 'Pesq PQ', titulacao: 'Doutorado', bolsista_pq: true, categoria_pq: 'PQ', grandes_areas: [] },
        { id: '11', nome: 'Pesq DT', titulacao: 'Doutorado', bolsista_pq: true, categoria_pq: 'DT', grandes_areas: [] },
      ],
    })
    const router = makeRouter('/inicio/pesquisadores')
    await router.isReady()

    const cat = mount(InicioCatalogoView, {
      props: { tipo: 'pesquisadores' },
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(cat.get('[data-testid="catalogo-item-10"]').text()).not.toContain('PQ PQ')
    expect(cat.get('[data-testid="catalogo-item-11"]').text()).not.toContain('PQ DT')
    expect(cat.get('[data-testid="catalogo-item-11"]').text()).toContain('DT')

    callMock.mockResolvedValueOnce({
      tipo: 'pesquisador',
      id: '11',
      nome: 'Pesq DT',
      bolsista_pq: true,
      categoria_pq: 'DT',
      resumo: { projetos: 0, orientacoes: 0, grupos: 0, producoes: 0, extensao: 0 },
    })
    const det = mount(InicioDetalheView, {
      props: { tipo: 'pesquisador', id: '11' },
      global: { plugins: [router] },
    })
    await flushPromises()

    expect(det.get('[data-testid="detalhe-cabecalho"]').text()).toContain('Bolsista DT')
    expect(det.get('[data-testid="detalhe-cabecalho"]').text()).not.toContain('Bolsista PQ DT')
  })

  it('abre links externos da ficha via openExternalUrl para compatibilidade com Tauri/Linux', async () => {
    callMock.mockResolvedValueOnce({
      tipo: 'pesquisador',
      id: '10',
      nome: 'João Silva',
      lattes_url: 'http://lattes.cnpq.br/1234567890123456',
      resumo: { projetos: 0, orientacoes: 0, grupos: 0, producoes: 0, extensao: 0 },
    })
    const router = makeRouter('/inicio/pesquisadores/10')
    await router.isReady()

    const wrapper = mount(InicioDetalheView, {
      props: { tipo: 'pesquisador', id: '10' },
      global: { plugins: [router] },
    })
    await flushPromises()

    const link = wrapper.get('[data-testid="detalhe-link-lattes"]')
    await link.trigger('click')
    expect(openExternalUrlMock).toHaveBeenCalledWith(
      'http://lattes.cnpq.br/1234567890123456',
      link.element,
    )
  })
})
