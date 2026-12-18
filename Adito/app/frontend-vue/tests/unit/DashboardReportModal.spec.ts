import { afterEach, describe, expect, it } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import DashboardReportModal from '@/modules/dashboard/components/DashboardReportModal.vue'
import { reportToMarkdown } from '@/modules/chat/utils/report'
import type { ChatReport } from '@/modules/chat/types'

let wrapper: VueWrapper | null = null
afterEach(() => {
  wrapper?.unmount()
  wrapper = null
})

describe('modules/dashboard/components/DashboardReportModal', () => {
  it('infere fieldFormats de dinheiro e percentual a partir das colunas dos cards no relatório', async () => {
    let capturedReport: ChatReport | null = null

    wrapper = mount(DashboardReportModal, {
      props: {
        isOpen: true,
        contextoNome: 'Pesquisa e Extensão IFES',
        widgets: [
          {
            id: 'w-financeiro',
            title: 'Investimento por área',
            chartType: 'bar',
            sql: 'SELECT area, valor_total, percentual FROM v',
            rows: [
              { area: 'Engenharias', valor_total: 1500, percentual: 12.5 },
              { area: 'Humanas', valor_total: 800, percentual: 6.25 },
            ],
          },
        ],
      },
      global: {
        stubs: {
          Teleport: true,
          ChatReportMessage: {
            props: ['report'],
            setup(props: { report: ChatReport }) {
              capturedReport = props.report
              return {}
            },
            template: '<div data-testid="report-message-stub" />',
          },
        },
      },
    })

    const generateBtn = wrapper.findAll('button').find(btn => btn.text().includes('Gerar relatório'))
    expect(generateBtn).toBeDefined()
    await generateBtn!.trigger('click')

    expect(capturedReport).not.toBeNull()
    expect(capturedReport!.sections[0].fieldFormats).toEqual({
      valor_total: 'currency',
      percentual: 'percent',
    })

    const markdown = reportToMarkdown(capturedReport!, '2026-12-10')
    expect(markdown).toMatch(/R\$\s*1\.500,00/)
    expect(markdown).toContain('12,50%')
    expect(markdown).toContain('Versão dos dados: 10/12/2026')
  })
})
