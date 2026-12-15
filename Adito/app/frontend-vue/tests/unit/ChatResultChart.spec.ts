import { defineComponent } from 'vue'
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { escapeTooltipHtml, formatSeriesLabel } from '@/modules/chat/utils/format'
import { resetFontScale, setFontScale } from '@/common/composables/useFontScale'

const capturedOptions: any[] = []

vi.mock('vue3-apexcharts', () => ({
  default: defineComponent({
    name: 'VueApexCharts',
    props: {
      type: { type: String, required: true },
      options: { type: Object, required: true },
      series: { type: Array, required: true },
    },
    setup(props) {
      capturedOptions.push(props.options)
      return () => null
    },
  }),
}))

import ChatResultChart from '@/modules/chat/components/ChatResultChart.vue'

describe('modules/chat/components/ChatResultChart', () => {
  it('desativa accessibility nativo (evita <title> estranho no SVG) e axis tooltips em barras verticais e horizontais', () => {
    capturedOptions.length = 0

    const chart = {
      categories: ['Serra', 'Vitória'],
      series: [{ name: 'total_producoes', data: [42, 18] }],
    }

    const vertical = mount(ChatResultChart, {
      props: { chart, type: 'bar' },
    })
    const optsVertical = capturedOptions.at(-1)
    expect(optsVertical.chart.accessibility).toEqual({ enabled: false })
    expect(optsVertical.tooltip.followCursor).toBe(true)
    expect(optsVertical.xaxis.tooltip).toEqual({ enabled: false })
    expect(optsVertical.yaxis.tooltip).toEqual({ enabled: false })

    // Tooltip de 1 série não exibe alias técnico SQL nem cabeçalho genérico "Categoria"
    const htmlSingle = optsVertical.tooltip.custom({
      series: [[42, 18]],
      dataPointIndex: 0,
      w: { globals: { labels: ['Serra', 'Vitória'], seriesNames: ['total_producoes'] } },
    })
    expect(htmlSingle).toContain('Serra')
    expect(htmlSingle).toContain('42')
    expect(htmlSingle).not.toContain('total_producoes')
    expect(htmlSingle).not.toContain('Categoria')
    vertical.unmount()

    const horizontal = mount(ChatResultChart, {
      props: { chart, type: 'horizontal_bar' },
    })
    const optsHorizontal = capturedOptions.at(-1)
    expect(optsHorizontal.chart.accessibility).toEqual({ enabled: false })
    expect(optsHorizontal.tooltip.followCursor).toBe(true)
    expect(optsHorizontal.xaxis.tooltip).toEqual({ enabled: false })
    expect(optsHorizontal.yaxis.tooltip).toEqual({ enabled: false })
    horizontal.unmount()
  })

  it('formata rótulos de séries em gráficos multissérie e escapa HTML no tooltip', () => {
    capturedOptions.length = 0

    const chart = {
      categories: ['<Serra>'],
      series: [
        { name: 'total_projetos', data: [10] },
        { name: 'series-2', data: [5] },
      ],
    }

    const wrapper = mount(ChatResultChart, {
      props: { chart, type: 'bar' },
    })
    const opts = capturedOptions.at(-1)
    const htmlMulti = opts.tooltip.custom({
      series: [[10], [5]],
      dataPointIndex: 0,
      w: { globals: { labels: ['<Serra>'], seriesNames: ['total_projetos', 'series-2'] } },
    })
    expect(htmlMulti).toContain('&lt;Serra&gt;')
    expect(htmlMulti).toContain('Total projetos')
    expect(htmlMulti).toContain('Série 2')
    expect(htmlMulti).not.toContain('total_projetos')
    expect(htmlMulti).not.toContain('series-2')
    wrapper.unmount()
  })

  it('formatSeriesLabel e escapeTooltipHtml tratam aliases técnicos e caracteres especiais', () => {
    expect(formatSeriesLabel('total_producoes')).toBe('Total producoes')
    expect(formatSeriesLabel('qtdAcoes')).toBe('Qtd Acoes')
    expect(formatSeriesLabel('series-1')).toBe('Série 1')
    expect(escapeTooltipHtml('<script>"x"</script>')).toBe('&lt;script&gt;&quot;x&quot;&lt;/script&gt;')
  })

  it('ajusta fontes de legendas e eixos conforme a escala global sem afetar modo impressão', () => {
    capturedOptions.length = 0
    const chart = {
      categories: ['Serra', 'Vitória'],
      series: [{ name: 'total_projetos', data: [12, 8] }],
    }

    setFontScale('pequeno')
    const wSmall = mount(ChatResultChart, { props: { chart, type: 'pie' } })
    const optsSmall = capturedOptions.at(-1)
    expect(optsSmall.legend.fontSize).toBe('12px')
    expect(optsSmall.dataLabels.style.fontSize).toBe('11px')
    wSmall.unmount()

    setFontScale('muito-grande')
    const wLarge = mount(ChatResultChart, { props: { chart, type: 'pie' } })
    const optsLarge = capturedOptions.at(-1)
    expect(optsLarge.legend.fontSize).toBe('15.6px')
    expect(optsLarge.dataLabels.style.fontSize).toBe('14.3px')
    wLarge.unmount()

    const wPrint = mount(ChatResultChart, { props: { chart, type: 'pie', print: true } })
    const optsPrint = capturedOptions.at(-1)
    expect(optsPrint.legend.fontSize).toBe('12px')
    expect(optsPrint.dataLabels.style.fontSize).toBe('11px')
    wPrint.unmount()

    resetFontScale()
  })
})
