import { describe, expect, it } from 'vitest'
import { nextTick } from 'vue'
import { mount } from '@vue/test-utils'
import ChatResultTable from '@/modules/chat/components/ChatResultTable.vue'
import { resetFontScale, setFontScale } from '@/common/composables/useFontScale'

describe('modules/chat/components/ChatResultTable', () => {
  it('monta as linhas pelas colunas do cabeçalho, mesmo com chaves fora de ordem ou ausentes', () => {
    const wrapper = mount(ChatResultTable, {
      props: { rows: [{ area: 'Engenharias', total: 120 }, { total: 80, area: 'Humanas' }, { area: 'Biológicas' }] },
    })
    const cells = wrapper.findAll('tbody tr').map((tr) => tr.findAll('td').map((td) => td.text()))
    expect(cells).toEqual([['Engenharias', '120'], ['Humanas', '80'], ['Biológicas', '—']])
  })

  it('alinha à direita só quantidades e formata datas ISO automaticamente para DD/MM/AAAA', () => {
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { ano: 2024, codigo: '0042', inicio: '2024-03-01', total: null },
          { ano: 2023, codigo: '0043', inicio: '2023-03-01', total: 45 },
        ],
        fieldFormats: { codigo: 'text', inicio: 'text' },
      },
    })
    const align = wrapper.findAll('th').map((th) => (th.classes().includes('text-right') ? 'right' : 'left'))
    expect(align).toEqual(['left', 'left', 'left', 'right'])
    const firstRow = wrapper.find('tbody tr').findAll('td')
    expect(firstRow.map((td) => (td.classes().includes('text-right') ? 'right' : 'left'))).toEqual(align)
    expect(firstRow[2].text()).toBe('01/03/2024')

    const enumsWrapper = mount(ChatResultTable, {
      props: {
        rows: [{ origem_registro: 'INFERIDO_DE_ORIENTACAO', natureza_projeto: 'PESQUISA_APLICADA' }],
      },
    })
    expect(enumsWrapper.findAll('tbody td').map((td) => td.text())).toEqual([
      'Inferido de orientação',
      'Pesquisa aplicada',
    ])
  })

  it('exibe cabeçalhos amigáveis acentuados preservando a ordem exata das colunas', () => {
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { pesquisador: 'Ana', titulacao: 'Doutorado', qtd_bolsas: 4, areas_atuacao: 'Computação' },
          { pesquisador: 'Bruno', titulacao: 'Mestrado', qtd_bolsas: 2, areas_atuacao: 'Física' },
        ],
      },
    })
    const headers = wrapper.findAll('thead th').map((th) => th.text())
    expect(headers).toEqual(['Pesquisador', 'Titulação', 'Quantidade de bolsas', 'Áreas de atuação'])
  })

  it('ordena em crescente, decrescente e volta à ordem original ao clicar no cabeçalho, mantendo nulos no fim', async () => {
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { campus: 'Vitória', bolsas: 96 },
          { campus: 'Alegre', bolsas: null },
          { campus: 'Serra', bolsas: 184 },
          { campus: 'Colatina', bolsas: 12 },
        ],
        fieldFormats: { bolsas: 'integer' },
      },
    })

    const bolsasBtn = wrapper.get('button[data-sort-column="bolsas"]')
    const bolsasTh = wrapper.findAll('thead th')[1]
    expect(bolsasTh.attributes('aria-sort')).toBe('none')

    // 1º clique: crescente (12, 96, 184, nulo no fim) + link discreto "Redefinir" no rodapé
    await bolsasBtn.trigger('click')
    expect(bolsasTh.attributes('aria-sort')).toBe('ascending')
    expect(wrapper.findAll('tbody tr').map((tr) => tr.findAll('td')[0].text())).toEqual([
      'Colatina', 'Vitória', 'Serra', 'Alegre',
    ])
    const resetLink = wrapper.get('[data-testid="chat-table-clear-sort"]')
    expect(resetLink.text()).toBe('Redefinir')

    // 2º clique: decrescente (184, 96, 12, nulo no fim)
    await bolsasBtn.trigger('click')
    expect(bolsasTh.attributes('aria-sort')).toBe('descending')
    expect(wrapper.findAll('tbody tr').map((tr) => tr.findAll('td')[0].text())).toEqual([
      'Serra', 'Vitória', 'Colatina', 'Alegre',
    ])

    // Clicar em "Redefinir" no rodapé volta à ordem original
    await resetLink.trigger('click')
    expect(bolsasTh.attributes('aria-sort')).toBe('none')
    expect(wrapper.find('[data-testid="chat-table-clear-sort"]').exists()).toBe(false)
    expect(wrapper.findAll('tbody tr').map((tr) => tr.findAll('td')[0].text())).toEqual([
      'Vitória', 'Alegre', 'Serra', 'Colatina',
    ])
  })

  it('expande e recolhe célula truncada ao clicar e não cria botão de expansão em células curtas', async () => {
    const longText = 'Sistema Inteligente de Monitoramento Preditivo para Linhas Industriais com Visão Computacional'
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { titulo_projeto: longText, campus: 'Serra' },
          { titulo_projeto: 'Curto', campus: 'Vitória' },
        ],
      },
    })

    const expandBtn = wrapper.get('button[data-expand-cell="0:titulo_projeto"]')
    expect(expandBtn.attributes('aria-expanded')).toBe('false')
    expect(expandBtn.find('span').classes()).toContain('truncate')
    expect(expandBtn.find('svg').exists()).toBe(true)
    expect(wrapper.find('button[data-expand-cell="0:campus"]').exists()).toBe(false)
    expect(wrapper.find('button[data-expand-cell="1:titulo_projeto"]').exists()).toBe(false)

    await expandBtn.find('svg').trigger('click')
    expect(expandBtn.attributes('aria-expanded')).toBe('true')
    expect(expandBtn.find('span').classes()).toContain('whitespace-normal')
    expect(wrapper.find('tbody tr td').text()).toContain(longText)
    // Exibe ícone de recolher (Minimize2) no mesmo botão, sem botão Copiar
    expect(expandBtn.find('svg').exists()).toBe(true)
    expect(wrapper.find('button[aria-label^="Copiar valor"]').exists()).toBe(false)

    await expandBtn.find('svg').trigger('click')
    expect(expandBtn.attributes('aria-expanded')).toBe('false')
  })

  it('exibe todos os registros com scroll (sem paginação) e filtra localmente com input type=text', async () => {
    const rows = Array.from({ length: 15 }, (_, i) => ({
      titulo: i === 12 ? 'Projeto Especial IA' : `Projeto ${i + 1}`,
      campus: i % 2 === 0 ? 'Serra' : 'Vitória',
    }))
    const wrapper = mount(ChatResultTable, {
      props: { rows, enableSearch: true, showCounter: true },
    })

    expect(wrapper.findAll('tbody tr')).toHaveLength(15)
    expect(wrapper.text()).toContain('15 registros')

    const searchInput = wrapper.get('[data-testid="chat-table-search"]')
    expect(searchInput.attributes('type')).toBe('text')

    await searchInput.setValue('Especial IA')
    expect(wrapper.findAll('tbody tr')).toHaveLength(1)
    expect(wrapper.text()).toContain('1 de 15 registros')
  })

  it('desabilita ordenação e expansão no modo impressão (print=true)', () => {
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { titulo: 'Texto muito longo que normalmente seria truncado na interface interativa do chat', total: 10 },
          { titulo: 'Outro projeto', total: 5 },
        ],
        print: true,
      },
    })
    expect(wrapper.find('button[data-sort-column]').exists()).toBe(false)
    expect(wrapper.find('button[data-expand-cell]').exists()).toBe(false)
  })

  it('habilita botão de expandir quando uma célula média sofre truncamento visual (overflow) após aumentar a escala de fonte', async () => {
    const wrapper = mount(ChatResultTable, {
      props: {
        rows: [
          { instituicao_vinculo: 'Instituto Federal do Espírito Santo', campus: 'Serra' },
        ],
      },
    })

    // 35 caracteres (<= 36): inicialmente sem overflow no DOM de teste, não cria botão
    expect(wrapper.find('button[data-expand-cell="0:instituicao_vinculo"]').exists()).toBe(false)

    // Simula overflow real (scrollWidth > clientWidth) e troca de escala de fonte
    const span = wrapper.get('[data-cell-measure-id$=":instituicao_vinculo"]').element as HTMLElement
    Object.defineProperty(span, 'clientWidth', { configurable: true, value: 220 })
    Object.defineProperty(span, 'scrollWidth', { configurable: true, value: 310 })

    setFontScale('muito-grande')
    await nextTick()
    await nextTick()

    const expandBtn = wrapper.get('button[data-expand-cell="0:instituicao_vinculo"]')
    expect(expandBtn.attributes('aria-expanded')).toBe('false')
    await expandBtn.trigger('click')
    expect(expandBtn.attributes('aria-expanded')).toBe('true')

    resetFontScale()
    wrapper.unmount()
  })
})
