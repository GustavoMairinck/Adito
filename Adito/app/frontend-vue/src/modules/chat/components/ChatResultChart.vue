<script lang="ts">
import type { ChatChart } from '@/modules/chat/types'

export const MIN_CATEGORIES_FOR_PIE_OTHERS = 7

/** Indica se um gráfico de pizza tem categorias suficientes e ao menos 2 fatias pequenas (< 5%) para agrupar em "Outros". */
export function canGroupPieOthers(chart: ChatChart | null | undefined): boolean {
  if (!chart || chart.isTemporal || !chart.series || chart.series.length === 0) return false
  const data = chart.series[0].data.map(v => {
    const n = Number.parseFloat(String(v))
    return Number.isNaN(n) ? 0 : n
  })
  if (data.length < MIN_CATEGORIES_FOR_PIE_OTHERS) return false
  const maxVal = Math.max(...data)
  if (maxVal <= 0) return false
  const threshold = maxVal * 0.05
  const smallCount = data.filter(v => v < threshold).length
  const largeCount = data.length - smallCount
  return smallCount >= 2 && largeCount >= 1
}
</script>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import VueApexCharts from 'vue3-apexcharts'
import { Maximize2, Minimize2 } from 'lucide-vue-next'
import type { ApexOptions } from 'apexcharts'
import { apexChartType, type ChatChartType } from '@/modules/chat/utils/chartType'
import { escapeTooltipHtml, fmt, formatNumber, formatSeriesLabel } from '@/modules/chat/utils/format'
import { useFontScale } from '@/common/composables/useFontScale'

/**
 * Gráfico de uma resposta: agrupamento opcional em "Outros" na pizza, limite de linhas, formatação e tema.
 * Usado pela resposta do chat, pelo relatório no chat e pela página de impressão do relatório.
 */
const props = withDefaults(defineProps<{
  chart: ChatChart
  type: ChatChartType
  rowLimit?: number | 'all'
  /** Página de impressão: tema claro, sem animação, sem controles interativos. */
  print?: boolean
  /** Barras empilhadas (construtor de gráficos do Explorar, com mais de uma série). */
  stacked?: boolean
  /** Estado controlado pelo pai para agrupar fatias menores em "Outros" na pizza. */
  groupOthers?: boolean
  /** Oculta o botão interno quando o pai renderiza o botão na mesma linha da barra superior. */
  hideOthersToggle?: boolean
  /** Paleta própria (o Explorar usa tons bem diferentes para comparar séries). */
  colors?: string[]
  /** Desliga a animação (o Explorar redesenha a cada ajuste e a animação atrasa hover e clique). */
  noAnimation?: boolean
}>(), {
  rowLimit: 10,
  print: false,
  stacked: false,
  groupOthers: undefined,
  hideOthersToggle: false,
  colors: undefined,
  noAnimation: false
})

const emit = defineEmits<{
  (e: 'update:group-others', value: boolean): void
}>()

const darkClass = ref(false)
const isDark = computed(() => !props.print && darkClass.value)
let observer: MutationObserver | null = null

onMounted(() => {
  if (typeof document === 'undefined') return
  darkClass.value = document.documentElement.classList.contains('dark')
  observer = new MutationObserver(() => {
    darkClass.value = document.documentElement.classList.contains('dark')
  })
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
})

onBeforeUnmount(() => {
  observer?.disconnect()
})

const { fontScale, chartFontScale, scaleChartPx } = useFontScale()
const chartPx = (basePx: number) => (props.print ? `${basePx}px` : scaleChartPx(basePx, fontScale.value))

const internalGroupSmallIntoOthers = ref(true)
watch(
  () => props.chart,
  () => {
    internalGroupSmallIntoOthers.value = true
  },
)
const groupSmallIntoOthers = computed({
  get: () => (props.groupOthers !== undefined ? props.groupOthers : internalGroupSmallIntoOthers.value),
  set: (value: boolean) => {
    internalGroupSmallIntoOthers.value = value
    emit('update:group-others', value)
  },
})
const displayedRowLimit = computed(() => (props.rowLimit === 'all' ? props.chart.categories.length : props.rowLimit))

const isChartAxisSwapped = computed(() => props.type === 'horizontal_bar')
const isPieChart = computed(() => props.type === 'pie')
const isLineLikeChart = computed(() => props.type === 'line' || props.type === 'area')

const expandOthersIfClicked = (label: unknown) => {
  if (label === 'Outros') {
    groupSmallIntoOthers.value = false
  }
}

const hasOthersOption = computed(() => {
  if (!isPieChart.value) return false
  return canGroupPieOthers(props.chart)
})

const displayedChart = computed(() => {
  if (!props.chart) return null

  const original = props.chart
  if (!groupSmallIntoOthers.value || !hasOthersOption.value) {
    // Em séries temporais limitadas (ex.: 5 ou 10), mostra os períodos mais recentes mantendo ordem cronológica (antigo -> recente).
    const takeRecent = original.isTemporal && displayedRowLimit.value < original.categories.length
    return {
      categories: takeRecent
        ? original.categories.slice(-displayedRowLimit.value)
        : original.categories.slice(0, displayedRowLimit.value),
      series: original.series.map(series => ({
        ...series,
        data: takeRecent
          ? series.data.slice(-displayedRowLimit.value)
          : series.data.slice(0, displayedRowLimit.value)
      }))
    }
  }

  // Agrupar fatias pequenas (< 5% do máximo) em "Outros" na pizza (sempre 100% do total)
  const categories = original.categories
  const seriesList = original.series

  const categoryTotals = categories.map((_, i) => {
    return seriesList.reduce((sum, series) => {
      const val = Number.parseFloat(String(series.data[i]))
      return sum + (Number.isNaN(val) ? 0 : val)
    }, 0)
  })

  const maxTotal = Math.max(...categoryTotals)
  const threshold = maxTotal * 0.05

  let largeIndices: number[] = []
  let smallIndices: number[] = []

  categoryTotals.forEach((val, i) => {
    if (val >= threshold) {
      largeIndices.push(i)
    } else {
      smallIndices.push(i)
    }
  })

  if (smallIndices.length < 2 || largeIndices.length === 0) {
    return {
      categories: categories.slice(0, displayedRowLimit.value),
      series: seriesList.map(series => ({
        ...series,
        data: series.data.slice(0, displayedRowLimit.value)
      }))
    }
  }

  // Quando o chamador passa um teto explícito (ex.: ChartBuilder PIE_MAX=8 ou PDF=10), limita as fatias
  // principais mantendo o restante somado em "Outros" para preservar 100% do total.
  if (typeof props.rowLimit === 'number') {
    const maxLarge = Math.max(1, displayedRowLimit.value - 1)
    if (largeIndices.length > maxLarge) {
      smallIndices = [...largeIndices.slice(maxLarge), ...smallIndices]
      largeIndices = largeIndices.slice(0, maxLarge)
    }
  }

  const newCategories = largeIndices.map(i => categories[i])
  newCategories.push('Outros')

  const newSeries = seriesList.map(series => {
    const newData: Array<number | null> = largeIndices.map(i => {
      if (series.data[i] == null) return null
      const val = Number.parseFloat(String(series.data[i]))
      return Number.isNaN(val) ? 0 : val
    })
    const smallSum = smallIndices.reduce((sum, i) => {
      const val = Number.parseFloat(String(series.data[i]))
      return sum + (Number.isNaN(val) ? 0 : val)
    }, 0)
    newData.push(smallSum)
    return {
      ...series,
      data: newData
    }
  })

  return {
    categories: newCategories,
    series: newSeries
  }
})


const defaultColors = ['#2B7A42', '#749E30', '#1E5E3A', '#0d9488', '#d97706', '#C50707', '#4f46e5', '#0284c7']
const chartColors = computed(() => props.colors ?? defaultColors)

const chartTooltipHtml = (label: string, rows: Array<{ name: string; value: number | null; color: string }>) => {
  const background = isDark.value ? '#1A221D' : '#ffffff'
  const border = isDark.value ? 'rgba(54,146,81,0.25)' : '#E2E8DF'
  const textColor = isDark.value ? '#F0F4F1' : '#241920'
  const muted = isDark.value ? 'rgba(255,255,255,0.72)' : '#465249'
  const safeLabel = escapeTooltipHtml(label)

  if (rows.length === 1) {
    const [{ name, value, color }] = rows
    const metricLabel = formatSeriesLabel(name)
    const valueHtml = value == null
      ? `<span class="text-xs italic shrink-0" style="color:${muted}">Sem registro</span>`
      : `<span class="font-bold text-sm shrink-0" style="color:${color}">${formatNumber(value)}</span>`
    return `
          <div style="background:${background}; border:1px solid ${border}; color:${textColor}; box-shadow:rgba(0,0,0,0.16) 0px 6px 16px; min-width:150px; max-width:280px; white-space:normal; word-break:break-word; padding:10px 14px; border-radius:10px;">
            <div style="font-weight:600; font-size:13px; line-height:1.3; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid ${border};">${safeLabel}</div>
            <div class="flex items-center justify-between gap-3">
              <div class="flex items-center gap-1.5 min-w-0">
                <span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${color};flex-shrink:0;"></span>
                ${metricLabel ? `<span style="color:${muted};" class="text-xs font-medium">${escapeTooltipHtml(metricLabel)}</span>` : ''}
              </div>
              ${valueHtml}
            </div>
          </div>
        `
  }

  const seriesRows = rows
    .map(({ name, value, color }) => {
      const valueHtml = value == null
        ? `<span class="text-xs italic shrink-0" style="color:${muted}">Sem registro</span>`
        : `<span class="font-bold text-sm shrink-0" style="color:${color}">${formatNumber(value)}</span>`
      return `
              <div class="flex items-center justify-between gap-4 mt-1.5">
                <div class="flex items-center gap-1.5 min-w-0">
                  <span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${color};flex-shrink:0;"></span>
                  <span style="color:${muted};" class="text-xs font-medium">${escapeTooltipHtml(formatSeriesLabel(name))}</span>
                </div>
                ${valueHtml}
              </div>
            `
    })
    .join('')

  return `
          <div style="background:${background}; border:1px solid ${border}; color:${textColor}; box-shadow:rgba(0,0,0,0.16) 0px 6px 16px; min-width:180px; max-width:280px; white-space:normal; word-break:break-word; padding:10px 14px; border-radius:10px;">
            <div style="font-weight:600; font-size:13px; line-height:1.3; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid ${border};">${safeLabel}</div>
            ${seriesRows}
          </div>
        `
}

const baseChartOptions = computed<ApexOptions>(() => {
  const categories = displayedChart.value?.categories || []
  const isHorizontal = isChartAxisSwapped.value
  const seriesCount = displayedChart.value?.series.length || 0
  const labelColor = isDark.value ? 'rgba(255,255,255,0.72)' : '#465249'
  const activeScale = props.print ? 1 : chartFontScale.value
  const baseChart = {
    type: apexChartType(props.type),
    toolbar: { show: false },
    stacked: props.stacked,
    background: 'transparent',
    accessibility: { enabled: false },
    animations: {
      enabled: !props.print && !props.noAnimation,
      easing: 'easeinout',
      speed: 700
    }
  }

  // Pizza: série plana, uma fatia por categoria, com legenda exibindo nome e porcentagem.
  if (isPieChart.value) {
    const seriesName = chartSeries.value[0]?.name || 'Total'
    const pieValues = (chartSeries.value[0]?.data || []).map(value => Number(value) || 0)
    const pieTotal = pieValues.reduce((sum, value) => sum + value, 0)
    return {
      chart: {
        ...baseChart,
        events: {
          dataPointSelection: (_event: any, _chartContext: any, config?: any) => {
            expandOthersIfClicked(categories[config?.dataPointIndex ?? -1])
          },
          legendClick: (_chartContext: any, seriesIndex?: number) => {
            expandOthersIfClicked(categories[seriesIndex ?? -1])
          }
        }
      },
      labels: categories,
      plotOptions: {
        pie: {
          dataLabels: {
            minAngleToShowLabel: 5
          }
        }
      },
      dataLabels: {
        enabled: true,
        formatter: (value: number) => `${fmt(Number(value), 1)}%`,
        style: { fontSize: chartPx(11), fontWeight: 600 },
        dropShadow: { enabled: false }
      },
      stroke: {
        width: 2,
        colors: [isDark.value ? '#1A221D' : '#ffffff']
      },
      tooltip: {
        enabled: true,
        followCursor: true,
        theme: isDark.value ? 'dark' : 'light',
        custom: ({ series, seriesIndex, w }: any) => chartTooltipHtml(w.globals.labels[seriesIndex], [
          { name: seriesName, value: series[seriesIndex], color: w.globals.colors[seriesIndex] }
        ])
      },
      legend: {
        show: true,
        position: 'bottom',
        horizontalAlign: 'center',
        fontSize: chartPx(12),
        formatter: (legendName: string, opts?: { seriesIndex?: number }) => {
          const idx = opts?.seriesIndex ?? -1
          if (pieTotal <= 0 || idx < 0 || idx >= pieValues.length) return legendName
          const pct = (pieValues[idx] / pieTotal) * 100
          return `${legendName} (${fmt(pct, 1)}%)`
        },
        markers: {
          size: Math.round(4 * activeScale),
          offsetX: 0,
          offsetY: 0
        },
        itemMargin: {
          horizontal: 10,
          vertical: 4
        },
        labels: { colors: labelColor }
      },
      colors: chartColors.value
    }
  }

  return {
    chart: {
      ...baseChart,
      events: {
        dataPointSelection: (_event: any, _chartContext: any, config?: any) => {
          expandOthersIfClicked(config?.w?.globals?.labels?.[config.dataPointIndex])
        },
        click: (_event: any, _chartContext: any, config?: any) => {
          if (config && config.dataPointIndex !== undefined && config.dataPointIndex !== -1) {
            expandOthersIfClicked(config?.w?.globals?.labels?.[config.dataPointIndex])
          }
        },
        xAxisLabelClick: (_event: any, _chartContext: any, config?: any) => {
          if (config && config.labelIndex !== undefined) {
            expandOthersIfClicked(config?.w?.globals?.labels?.[config.labelIndex] || config?.config?.xaxis?.categories?.[config.labelIndex])
          }
        }
      }
    },
    dataLabels: { enabled: false },
    grid: {
      borderColor: isDark.value ? 'rgba(255,255,255,0.08)' : 'rgba(22,70,43,0.08)',
      strokeDashArray: 3,
      xaxis: { lines: { show: false } },
      padding: { left: isHorizontal ? Math.round(14 * activeScale) : 0 }
    },
    xaxis: isHorizontal
      ? {
          categories,
          tooltip: { enabled: false },
          labels: {
            show: true,
            formatter: (value: number) => formatNumber(Number(value)),
            style: {
              fontSize: chartPx(11),
              fontWeight: 600,
              colors: labelColor
            }
          },
          axisBorder: { show: false },
          axisTicks: { show: false }
        }
      : {
          categories,
          tooltip: { enabled: false },
          // Linha e área com os pontos no meio de cada categoria, como as colunas: assim o
          // rótulo da primeira e da última categoria não fica cortado na borda.
          tickPlacement: 'between',
          labels: {
            show: categories.length <= 50,
            // Rótulo sempre deitado em 1 linha; o que não cabe recebe reticências e aparece completo no tooltip.
            rotate: 0,
            hideOverlappingLabels: true,
            trim: true,
            maxHeight: 100,
            style: {
              fontSize: chartPx(10),
              fontWeight: 600,
              colors: labelColor
            }
          },
          axisBorder: { show: false },
          axisTicks: { show: categories.length <= 50 }
        },
    yaxis: isHorizontal
      ? {
          tooltip: { enabled: false },
          labels: {
            maxWidth: Math.round(220 * activeScale),
            formatter: (value: unknown) => String(value ?? ''),
            style: {
              fontSize: chartPx(10),
              fontWeight: 600,
              colors: labelColor
            }
          }
        }
      : {
          tooltip: { enabled: false },
          // Área começa do zero quando não há negativos, para o tamanho da área não enganar.
          min: props.type === 'area' && chartSeries.value.every(serie => serie.data.every(value => value == null || Number(value) >= 0))
            ? 0
            : undefined,
          labels: {
            formatter: (value: number) => formatNumber(value),
            style: {
              fontSize: chartPx(11),
              fontWeight: 600,
              colors: labelColor
            }
          }
        },
    tooltip: {
      enabled: true,
      shared: true,
      intersect: false,
      followCursor: true,
      theme: isDark.value ? 'dark' : 'light',
      custom: ({ series, dataPointIndex, w }: any) => chartTooltipHtml(
        w.globals.labels[dataPointIndex],
        series.map((serieData: Array<number | null>, i: number) => ({
          name: w.globals.seriesNames[i],
          value: serieData[dataPointIndex] ?? null,
          color: chartColors.value[i % chartColors.value.length]
        }))
      )
    },
    // Linha e área: traço suave com marcadores nos pontos.
    ...(isLineLikeChart.value
      ? {
          stroke: { curve: 'smooth' as const, width: 3 },
          markers: { size: 4, strokeWidth: 0, hover: { size: 6 } },
          fill: props.type === 'area'
            ? { type: 'gradient', gradient: { shadeIntensity: 1, opacityFrom: 0.55, opacityTo: 0.12, stops: [0, 90, 100] } }
            : { type: 'solid' }
        }
      : {}),
    plotOptions: {
      bar: {
        borderRadius: 6,
        borderRadiusApplication: 'end',
        columnWidth: '58%',
        barHeight: isHorizontal ? '58%' : undefined,
        horizontal: isHorizontal,
        // Uma cor só: cor por barra sugeria uma diferença entre categorias que não existe.
        distributed: false
      }
    },
    legend: {
      show: seriesCount > 1,
      position: 'top',
      horizontalAlign: 'left',
      fontSize: chartPx(12),
      markers: {
        size: Math.round(4 * activeScale),
        offsetX: 0,
        offsetY: 0
      },
      itemMargin: {
        horizontal: 10,
        vertical: 4
      },
      formatter: (seriesName: string) => formatSeriesLabel(seriesName),
      labels: {
        colors: labelColor
      }
    },
    colors: chartColors.value
  }
})

/** Cores e tipografia do PDF do relatório: tons de verde sóbrios, valores escritos no gráfico, sem arredondamento. */
const printColors = ['#1F5F3A', '#6B9F7C', '#A9C7B2', '#3D7F57', '#8FB89C', '#2E4A3A', '#C9DCCF', '#557A63']
const PRINT_FONT = 'Arial, "Liberation Sans", Helvetica, sans-serif'

const withPrintStyle = (options: ApexOptions): ApexOptions => {
  const isPie = isPieChart.value
  const isHorizontal = isChartAxisSwapped.value
  const textColor = '#222222'
  const printed: ApexOptions = {
    ...options,
    chart: { ...options.chart, fontFamily: PRINT_FONT, foreColor: textColor },
    colors: printColors,
    legend: { ...options.legend, labels: { colors: textColor } }
  }
  if (isPie) return printed
  return {
    ...printed,
    grid: {
      ...options.grid,
      borderColor: '#DDDDDD',
      strokeDashArray: 0,
      padding: {
        top: 18,
        right: 12,
        left: options.grid?.padding?.left ?? 0,
        bottom: options.grid?.padding?.bottom ?? 0
      }
    },
    fill: { type: 'solid', opacity: 1 },
    states: { hover: { filter: { type: 'none' } }, active: { filter: { type: 'none' } } },
    dataLabels: {
      enabled: true,
      formatter: (value: unknown) => (value == null || value === '' ? '' : formatNumber(Number(value))),
      offsetY: isLineLikeChart.value ? -6 : (isHorizontal ? 0 : -18),
      offsetX: isHorizontal ? 22 : 0,
      style: { fontSize: '10px', fontWeight: 700, colors: [textColor] },
      background: { enabled: false },
      dropShadow: { enabled: false }
    },
    ...(isLineLikeChart.value
      ? { stroke: { curve: 'straight' as const, width: 2 }, markers: { size: 4, strokeWidth: 0 } }
      : {}),
    plotOptions: {
      ...options.plotOptions,
      bar: {
        ...options.plotOptions?.bar,
        borderRadius: 0,
        distributed: false,
        dataLabels: { position: 'top' }
      }
    }
  }
}

const chartOptions = computed<ApexOptions>(() => props.print ? withPrintStyle(baseChartOptions.value) : baseChartOptions.value)

// Filtra séries com escalas incompatíveis para evitar gráficos ilegíveis.
// Mantém apenas séries cujo valor máximo é >= 0.1% do maior valor entre todas.
const chartSeries = computed(() => {
  const series = displayedChart.value?.series || []
  if (series.length <= 1) return [...series]

  const seriesMaxes = series.map(s =>
    Math.max(...s.data.map(v => Math.abs(Number(v) || 0)))
  )
  const overallMax = Math.max(...seriesMaxes)
  if (overallMax === 0) return [...series]

  const threshold = overallMax * 0.001
  return series.filter((_, i) => seriesMaxes[i] >= threshold)
})

// A pizza recebe uma lista plana de números (uma fatia por categoria).
const apexSeries = computed(() => {
  if (isPieChart.value) return (chartSeries.value[0]?.data || []).map(value => Number(value) || 0)
  return chartSeries.value
})
</script>

<template>
  <div class="min-w-0 max-w-full">
    <div v-if="!print && !hideOthersToggle && hasOthersOption" class="mt-2 flex items-center justify-start px-1">
      <button
        type="button"
        data-testid="chart-toggle-others"
        class="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface-elevated/70 px-2.5 py-1 text-xs font-medium text-text-secondary transition-colors hover:border-[var(--brand-primary)]/40 hover:text-[var(--brand-primary)] cursor-pointer dark:border-white/10 dark:hover:text-[#68d388]"
        @click="groupSmallIntoOthers = !groupSmallIntoOthers"
      >
        <Maximize2 v-if="groupSmallIntoOthers" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <Minimize2 v-else class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>{{ groupSmallIntoOthers ? `Mostrar todas (${chart.categories.length})` : 'Agrupar menores em "Outros"' }}</span>
      </button>
    </div>

    <div
      role="img"
      aria-label="Gráfico de resultados"
      :class="print
        ? 'report-print-chart h-[260px]'
        : 'mt-4 h-[320px] min-w-0 max-w-full overflow-visible rounded-lg border border-border-subtle bg-surface-elevated/50 p-3 dark:border-white/[0.06] dark:bg-surface-elevated md:h-[360px] md:p-4'"
    >
      <VueApexCharts :key="`chart-${type}-${stacked ? 's' : 'g'}-${apexSeries.length}`" :type="apexChartType(type)" height="100%" :options="chartOptions" :series="apexSeries" />
    </div>

    <p
      v-if="!print && chart.excludedTemporalNote"
      data-testid="chart-excluded-temporal-note"
      class="mt-1.5 px-1 text-[11px] text-text-muted"
    >
      {{ chart.excludedTemporalNote }}
    </p>
  </div>
</template>

<style scoped>
:deep(.apexcharts-tooltip) {
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  overflow: visible !important;
  white-space: normal !important;
}

:deep(.apexcharts-legend-series) {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px;
}

:deep(.apexcharts-legend-marker) {
  top: 0 !important;
  margin-right: 0 !important;
  flex-shrink: 0;
}

:deep(.apexcharts-legend-text) {
  line-height: 1.2 !important;
}
</style>
