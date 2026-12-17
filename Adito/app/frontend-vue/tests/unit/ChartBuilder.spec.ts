import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import ChartBuilder from '@/modules/dataExplorer/components/ChartBuilder.vue'

const callMock = vi.fn()
vi.mock('@/common/api/core', () => ({
  call: (...args: unknown[]) => callMock(...args),
  CoreError: class extends Error {},
}))
vi.mock('vue3-apexcharts', () => ({ default: { name: 'VueApexCharts', template: '<div />' } }))

const P = 'vfact_projeto_pesquisa_resolved'
const A = 'vfact_extensao_acao_resolved'
const column = (name: string) => ({ name, type: 'TEXT', description: '' })
const tables = [
  { name: P, label: 'Projetos', kind: 'fact', available: true, columns: [column('id_projeto'), column('grande_area'), column('parecer_diretoria')] },
  { name: A, label: 'Ações', kind: 'fact', available: true, columns: [column('id_acao'), column('grande_area')] },
]

describe('ChartBuilder', () => {
  it('filtro padrão editado continua só da tabela dele quando outra medida não alcança a coluna', async () => {
    vi.useFakeTimers()
    callMock.mockImplementation((method: string) => Promise.resolve(method === 'explorer.values'
      ? { values: [{ value: 'APROVADO', count: 2 }, { value: 'RECUSADO', count: 1 }] }
      : { columns: [], rows: [], truncated: false, sql: '' }))
    const wrapper = mount(ChartBuilder, { props: { contextoId: 'c1', tables, links: [] } })
    await wrapper.findAll('button').find(button => button.text() === 'Pesquisa e extensão por grande área')!.trigger('click')
    await flushPromises()
    // O filtro padrão chega fechado: abre pelo nome.
    await wrapper.find('[aria-label="Abrir filtro de Parecer diretoria"]').trigger('click')
    await wrapper.find('#builder-step-filters').findAll('label').find(label => label.text() === 'RECUSADO')!.find('input').setValue(true)
    vi.advanceTimersByTime(400)
    await flushPromises()
    const params = callMock.mock.calls.filter(([method]) => method === 'explorer.chart').at(-1)![1]
    expect(params.filters).toEqual([expect.objectContaining({ column: 'parecer_diretoria', values: ['APROVADO', 'RECUSADO'], own: true })])
    vi.useRealTimers()
  })

  it('atalho Período vira um filtro por tabela medida, cada um na data dela, e conta quem estava ativo', async () => {
    vi.useFakeTimers()
    callMock.mockImplementation((method: string) => Promise.resolve(method === 'explorer.values'
      ? { values: [] }
      : { columns: [], rows: [], truncated: false, sql: '' }))
    const dated = [
      { ...tables[0], columns: [...tables[0].columns, column('data_inicio'), column('data_fim')] },
      { ...tables[1], columns: [...tables[1].columns, column('data_cadastro')] },
    ]
    const wrapper = mount(ChartBuilder, { props: { contextoId: 'c1', tables: dated, links: [] } })
    await wrapper.findAll('button').find(button => button.text() === 'Pesquisa e extensão por grande área')!.trigger('click')
    await flushPromises()
    await wrapper.findAll('button').find(button => button.text() === '+ Período')!.trigger('click')
    await wrapper.findAll('button').find(button => button.text() === 'Últimos 5 anos')!.trigger('click')
    await wrapper.findAll('button').find(button => button.text() === 'Estava ativo')!.trigger('click')
    vi.advanceTimersByTime(400)
    await flushPromises()
    const params = callMock.mock.calls.filter(([method]) => method === 'explorer.chart').at(-1)![1]
    expect(params.filters.filter((item: { op: string }) => item.op === 'period')).toEqual([
      expect.objectContaining({ view: P, column: 'data_inicio', period: 'last', n: 5, unit: 'year', end_column: 'data_fim', own: true }),
      expect.objectContaining({ view: A, column: 'data_cadastro', end_column: '', own: true }),
    ])
    expect(wrapper.text()).toContain('Período nos últimos 5 anos (ativos no período)')
    // Apagar o número para digitar outro não manda um "últimos N" inválido ao núcleo.
    await wrapper.find('[aria-label="Quantos, no filtro de Período"]').setValue('')
    vi.advanceTimersByTime(400)
    await flushPromises()
    const cleared = callMock.mock.calls.filter(([method]) => method === 'explorer.chart').at(-1)![1]
    expect(cleared.filters.some((item: { op: string }) => item.op === 'period')).toBe(false)
    vi.useRealTimers()
  })

  it('atalho Período em Produção Científica usa a coluna ano e só oferece anos', async () => {
    callMock.mockImplementation((method: string) => Promise.resolve(method === 'explorer.values'
      ? { values: [] }
      : { columns: [], rows: [], truncated: false, sql: '' }))
    const PC = 'vfact_producao_cientifica_resolved'
    const PE = 'vfact_pesquisador_curriculo_resolved'
    const wrapper = mount(ChartBuilder, { props: { contextoId: 'c1', links: [[PC, PE]], tables: [
      { name: PC, label: 'Produções', kind: 'fact', available: true, columns: [column('id_producao'), column('ano')] },
      { name: PE, label: 'Currículos', kind: 'fact', available: true, columns: [column('titulacao')] },
    ] } })
    await wrapper.findAll('button').find(button => button.text() === 'Produções por titulação do pesquisador')!.trigger('click')
    await flushPromises()
    await wrapper.findAll('button').find(button => button.text() === '+ Período')!.trigger('click')
    const presets = wrapper.find('[aria-label="Período de Período"]').findAll('button').map(button => button.text())
    expect(presets).toEqual(['Este ano', 'Ano passado', 'Últimos 5 anos', 'Escolher anos'])
  })
})
