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
      return () => {
        capturedOptions.push(props.options)
        return null
      }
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

  it('em séries temporais com limite (rowLimit), mantém os períodos mais recentes em ordem cronológica sem agrupar em Outros', () => {
    capturedOptions.length = 0
    const chart = {
      categories: ['2020', '2021', '2022', '2023', '2024', '2025', '2026'],
      series: [{ name: 'total', data: [1, 100, 110, 120, 130, 140, 150] }],
      isTemporal: true,
    }

    const wrapper = mount(ChatResultChart, {
      props: { chart, type: 'line', rowLimit: 5 },
    })
    const opts = capturedOptions.at(-1)
    expect(opts.xaxis.categories).toEqual(['2022', '2023', '2024', '2025', '2026'])
    wrapper.unmount()

    const withNote = mount(ChatResultChart, {
      props: {
        chart: {
          ...chart,
          excludedTemporalNote: 'Registros sem ano informado foram mantidos apenas na tabela abaixo.',
        },
        type: 'line',
      },
    })
    expect(withNote.get('[data-testid="chart-excluded-temporal-note"]').text()).toContain('sem ano informado')
    withNote.unmount()
  })

  it('mantém gráficos limpos sem títulos extras nos eixos, preservando rótulos em 1 linha e nome da métrica no tooltip', () => {
    capturedOptions.length = 0

    const singleChart = {
      categories: ['Karin Satie Komati', 'Pablo Rodrigues Muniz'],
      series: [{ name: 'Quantidade de produções', data: [405, 261] }],
      xAxisLabel: 'Pesquisador',
    }

    const vertical = mount(ChatResultChart, { props: { chart: singleChart, type: 'bar' } })
    const optsVertical = capturedOptions.at(-1)
    expect(vertical.find('[data-testid="chart-yaxis-title"]').exists()).toBe(false)
    expect(vertical.find('[data-testid="chart-xaxis-title"]').exists()).toBe(false)
    expect(optsVertical.xaxis.title).toBeUndefined()
    expect(optsVertical.yaxis.title).toBeUndefined()
    expect(optsVertical.xaxis.labels.rotate).toBe(0)
    expect(optsVertical.xaxis.labels.trim).toBe(true)

    const htmlSingle = optsVertical.tooltip.custom({
      series: [[405, 261]],
      dataPointIndex: 0,
      w: { globals: { labels: singleChart.categories, seriesNames: ['Quantidade de produções'] } },
    })
    expect(htmlSingle).toContain('Quantidade de produções')
    expect(htmlSingle).toContain('405')
    vertical.unmount()
  })

  it('agrupa menores em "Outros" por padrão apenas em pizza com >= 7 categorias e >= 2 fatias pequenas, com botão compacto para expandir/reagrupar', async () => {
    capturedOptions.length = 0

    const manyWithSmall = {
      categories: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
      series: [{ name: 'Total', data: [200, 150, 100, 80, 50, 4, 3, 2] }],
    }

    // Em barras, nunca exibe botão nem agrupa em "Outros"
    const bar = mount(ChatResultChart, { props: { chart: manyWithSmall, type: 'bar', rowLimit: 5 } })
    expect(bar.find('[data-testid="chart-toggle-others"]').exists()).toBe(false)
    expect(capturedOptions.at(-1).xaxis.categories).toEqual(['A', 'B', 'C', 'D', 'E'])
    bar.unmount()

    // Em pizza com >= 7 categorias e >= 2 fatias pequenas (rowLimit='all', como no Chat): abre agrupado por padrão com % na legenda
    const pieMany = mount(ChatResultChart, { props: { chart: manyWithSmall, type: 'pie', rowLimit: 'all' } })
    const initialPieOpts = capturedOptions.at(-1)
    expect(initialPieOpts.labels).toEqual(['A', 'B', 'C', 'D', 'E', 'Outros'])
    expect(initialPieOpts.legend.formatter('A', { seriesIndex: 0 })).toBe('A (34%)')
    const toggleBtn = pieMany.get('[data-testid="chart-toggle-others"]')
    expect(toggleBtn.text()).toContain('Mostrar todas (8)')
    expect(toggleBtn.classes()).toContain('text-xs')

    await toggleBtn.trigger('click')
    expect(capturedOptions.at(-1).labels).toEqual(['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'])
    expect(toggleBtn.text()).toContain('Agrupar menores em "Outros"')

    await toggleBtn.trigger('click')
    expect(capturedOptions.at(-1).labels).toEqual(['A', 'B', 'C', 'D', 'E', 'Outros'])
    pieMany.unmount()

    // Em pizza com poucas categorias (6) ou apenas 1 fatia pequena, NÃO exibe o botão
    const fewCats = {
      categories: ['A', 'B', 'C', 'D', 'E', 'F'],
      series: [{ name: 'Total', data: [200, 150, 100, 80, 3, 2] }],
    }
    const pieFew = mount(ChatResultChart, { props: { chart: fewCats, type: 'pie', rowLimit: 5 } })
    expect(pieFew.find('[data-testid="chart-toggle-others"]').exists()).toBe(false)
    pieFew.unmount()

    const singleSmall = {
      categories: ['A', 'B', 'C', 'D', 'E', 'F', 'G'],
      series: [{ name: 'Total', data: [200, 150, 100, 80, 50, 40, 2] }],
    }
    const pieOneSmall = mount(ChatResultChart, { props: { chart: singleSmall, type: 'pie', rowLimit: 5 } })
    expect(pieOneSmall.find('[data-testid="chart-toggle-others"]').exists()).toBe(false)
    pieOneSmall.unmount()
  })
})
