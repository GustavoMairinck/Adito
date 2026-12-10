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
  { name: P, label: 'Projetos', kind: 'fact', available: true, columns: [column('id_projeto'), column('campus'), column('parecer_diretoria')] },
  { name: A, label: 'Ações', kind: 'fact', available: true, columns: [column('id_acao'), column('campus')] },
]

describe('ChartBuilder', () => {
  it('filtro padrão editado continua só da tabela dele quando outra medida não alcança a coluna', async () => {
    vi.useFakeTimers()
    callMock.mockImplementation((method: string) => Promise.resolve(method === 'explorer.values'
      ? { values: [{ value: 'APROVADO', count: 2 }, { value: 'RECUSADO', count: 1 }] }
      : { columns: [], rows: [], truncated: false, sql: '' }))
    const wrapper = mount(ChartBuilder, { props: { contextoId: 'c1', tables, links: [] } })
    await wrapper.findAll('button').find(button => button.text() === 'Pesquisa e extensão por campus')!.trigger('click')
    await flushPromises()
    await wrapper.find('#builder-step-filters').findAll('label').find(label => label.text() === 'RECUSADO')!.find('input').setValue(true)
    vi.advanceTimersByTime(400)
    await flushPromises()
    const params = callMock.mock.calls.filter(([method]) => method === 'explorer.chart').at(-1)![1]
    expect(params.filters).toEqual([expect.objectContaining({ column: 'parecer_diretoria', values: ['APROVADO', 'RECUSADO'], own: true })])
    vi.useRealTimers()
  })
})
