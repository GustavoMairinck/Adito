import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import ChatMessageBubble from '@/modules/chat/components/ChatMessageBubble.vue'
import type { ChatMessage } from '@/modules/chat/types'

const mountBubble = (message: ChatMessage) =>
  mount(ChatMessageBubble, {
    props: { message },
    attachTo: document.body,
    global: {
      stubs: {
        ChatResultChart: { template: '<div data-testid="chart-stub" />' },
        VueApexCharts: { template: '<div data-testid="apex-stub" />' },
      },
    },
  })

const findExportMenu = () => document.body.querySelector<HTMLElement>('[data-testid="chat-export-menu"]')

function makeTableRows(count: number) {
  return Array.from({ length: count }, (_, i) => ({
    grande_area: `Área ${i + 1}`,
    total: (i + 1) * 10,
  }))
}

describe('modules/chat/components/ChatMessageBubble', () => {
  it('alinha <th> e <td> à direita em coluna numérica mesmo quando a linha 0 está vazia/nula', () => {
    const message: ChatMessage = {
      id: 'm-align',
      type: 'ai',
      text: 'Tabela com célula nula na primeira linha.',
      timestamp: '2026-11-25T14:00:00Z',
      table: [
        { area: 'Engenharias', total: null, investimento: '' },
        { area: 'Exatas', total: 42, investimento: 1500.5 },
      ],
    }

    const wrapper = mountBubble(message)

    const ths = wrapper.findAll('thead th')
    expect(ths[0].classes()).toContain('text-left')
    expect(ths[1].classes()).toContain('text-right')
    expect(ths[2].classes()).toContain('text-right')

    const firstRowTds = wrapper.findAll('tbody tr')[0].findAll('td')
    expect(firstRowTds[0].classes()).toContain('text-left')
    expect(firstRowTds[1].classes()).toContain('text-right')
    expect(firstRowTds[2].classes()).toContain('text-right')
    wrapper.unmount()
  })

  it('renderiza AditoReasoningTrace sem exibir card vazio enquanto carrega e usa fallback loading sem trace', () => {
    const withTrace: ChatMessage = {
      id: 'm-trace-load',
      type: 'ai',
      text: '',
      timestamp: '2026-11-25T14:00:00Z',
      isLoading: true,
      trace: {
        steps: [
          {
            id: 'routing',
            title: 'Orquestrador',
            subtitle: 'Analisando...',
            status: 'running',
            headerStatus: 'Analisando contexto...',
            details: [],
          },
        ],
      },
    }

    const traceWrapper = mountBubble(withTrace)
    expect(traceWrapper.find('[data-testid="adito-reasoning-trace"]').exists()).toBe(true)
    expect(traceWrapper.find('.chat-loading-container').exists()).toBe(false)
    traceWrapper.unmount()

    const withoutTrace: ChatMessage = {
      id: 'm-legacy-load',
      type: 'ai',
      text: '',
      timestamp: '2026-11-25T14:00:00Z',
      isLoading: true,
      loadingStatus: 'Consultando base...',
    }
    const legacyWrapper = mountBubble(withoutTrace)
    expect(legacyWrapper.find('.chat-loading-container').exists()).toBe(true)
    expect(legacyWrapper.text()).toContain('Consultando base...')
    legacyWrapper.unmount()
  })

  it('expande respostas da IA para a largura útil com proteção contra overflow horizontal', () => {
    const wrapper = mountBubble({
      id: 'm-wide-ai',
      type: 'ai',
      text: 'Resposta textual sem tabela que deve aproveitar a largura do container sem estourar horizontalmente.',
      timestamp: '2026-11-30T14:00:00Z',
    })

    const root = wrapper.element as HTMLElement
    const inner = root.firstElementChild as HTMLElement
    expect(root.className).toContain('min-w-0')
    expect(inner.className).toContain('w-full')
    expect(inner.className).toContain('min-w-0')
    expect(inner.className).not.toContain('md:max-w-3xl')
    expect(inner.className).not.toContain('mr-4')
    wrapper.unmount()
  })

  it('renderiza ficha vertical limpa para resultado de 1 linha × múltiplas colunas (sem CAPSLOCK em formações, data DD/MM/AAAA) e alterna para Tabela', async () => {
    const wrapper = mountBubble({
      id: 'm-curriculo',
      type: 'ai',
      text: 'Currículo Lattes de **Moisés Omena**.',
      timestamp: '2026-12-15T14:00:00Z',
      sql: 'SELECT nome_pesquisador AS pesquisador, titulacao, campus, categoria_bolsa_produtividade, bolsa_produtividade, formacoes_academicas, areas_atuacao, data_atualizacao_cv, link_lattes FROM vfact_pesquisador_curriculo_resolved',
      table: [
        {
          pesquisador: 'Moisés Omena',
          titulacao: 'Mestrado',
          campus: 'Serra',
          categoria_bolsa_produtividade: 'Sem Bolsa',
          bolsa_produtividade: 'Sem Bolsa de Produtividade',
          formacoes_academicas: 'CURSO_TECNICO_PROFISSIONALIZANTE: Técnico em Eletrotécnica (ETFES); ESPECIALIZACAO: Ciências da Religião (FTU); GRADUACAO: Sistemas de Informação (FVT)',
          areas_atuacao: 'Ciência da Computação; Inteligência Artificial',
          data_atualizacao_cv: '2026-02-24',
          link_lattes: 'http://lattes.cnpq.br/1234567890123456',
        },
      ],
    })

    const card = wrapper.get('[data-testid="chat-single-record-card"]')
    expect(card.find('h3').text()).toBe('Moisés Omena')
    expect(card.text()).toContain('Mestrado')
    expect(card.text()).toContain('24/02/2026')
    expect(card.text()).toContain('Curso Técnico Profissionalizante:')
    expect(card.text()).toContain('Especialização:')
    expect(card.text()).toContain('Graduação:')
    expect(card.text()).not.toContain('CURSO_TECNICO_PROFISSIONALIZANTE:')
    expect(card.text()).not.toContain('ESPECIALIZACAO:')
    expect(card.text()).not.toContain('GRADUACAO:')
    expect(card.text()).not.toContain('Categoria da bolsa')
    expect(card.text()).toContain('Abrir Currículo Lattes')
    expect(card.find('a[href="http://lattes.cnpq.br/1234567890123456"]').exists()).toBe(true)
    expect(wrapper.find('table').exists()).toBe(false)

    await wrapper.get('[data-testid="single-record-view-table"]').trigger('click')
    expect(wrapper.find('[data-testid="chat-single-record-card"]').exists()).toBe(false)
    expect(wrapper.find('table').exists()).toBe(true)
    expect(wrapper.findAll('thead th')[0].text()).toBe('Pesquisador')

    await wrapper.get('[data-testid="single-record-view-card"]').trigger('click')
    expect(wrapper.find('[data-testid="chat-single-record-card"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('mostra só tabela para 1 linha com 2–3 colunas, e abre em Ficha por padrão (com toggle Tabela) para qualquer 1 linha com 4+ colunas', async () => {
    // 1 linha × 2 colunas -> sem toggle de Ficha
    const twoCols = mountBubble({
      id: 'm-1x2',
      type: 'ai',
      text: 'Serra lidera com 200 projetos.',
      timestamp: '2026-12-15T14:00:00Z',
      sql: 'SELECT campus, COUNT(*) AS total FROM vfact_projeto_pesquisa_resolved GROUP BY campus LIMIT 1',
      table: [{ campus: 'Serra', total: 200 }],
    })
    expect(twoCols.find('table').exists()).toBe(true)
    expect(twoCols.find('[data-testid="single-record-view-card"]').exists()).toBe(false)
    twoCols.unmount()

    // 1 linha × 4+ colunas (bolsa, não currículo) -> abre em Ficha por padrão, com toggle para Tabela
    const bolsa = mountBubble({
      id: 'm-bolsa',
      type: 'ai',
      text: 'Valor da bolsa mensal é R$ 900,00.',
      timestamp: '2026-12-15T14:00:00Z',
      sql: 'SELECT titulo_projeto, modalidade, agencia_financiadora, valor_bolsa_mensal FROM vfact_orientacao_bolsa_resolved LIMIT 1',
      table: [
        {
          titulo_projeto: 'Projeto IA',
          modalidade: 'BOLSISTA',
          agencia_financiadora: 'FAPES',
          valor_bolsa_mensal: 900,
        },
      ],
    })
    expect(bolsa.find('[data-testid="chat-single-record-card"]').exists()).toBe(true)
    expect(bolsa.find('table').exists()).toBe(false)
    expect(bolsa.find('[data-testid="single-record-view-table"]').exists()).toBe(true)

    await bolsa.get('[data-testid="single-record-view-table"]').trigger('click')
    expect(bolsa.find('[data-testid="chat-single-record-card"]').exists()).toBe(false)
    expect(bolsa.find('table').exists()).toBe(true)
    bolsa.unmount()
  })

  it('quebra linha na visualização da query SQL sem rolagem lateral', () => {
    const wrapper = mountBubble({
      id: 'm-sql-wrap',
      type: 'ai',
      text: 'Consulta executada.',
      timestamp: '2026-12-15T14:00:00Z',
      sql: 'SELECT titulo_acao, tipo_acao, coordenador_nome FROM vfact_extensao_acao_resolved WHERE campus LIKE "%Serra%"',
      showSQL: true,
    })

    const pre = wrapper.get('pre')
    expect(pre.classes()).toContain('whitespace-pre-wrap')
    expect(pre.classes()).toContain('break-words')
    wrapper.unmount()
  })

  it('renderiza callout discreto de Nota da base quando a mensagem traz caveats estruturados', () => {
    const wrapper = mountBubble({
      id: 'm-caveats',
      type: 'ai',
      text: 'Foram encontrados 12 projetos.',
      timestamp: '2026-12-15T14:00:00Z',
      caveats: ['Projetos inferidos a partir de orientações possuem datas ausentes.'],
    })

    const callout = wrapper.get('[data-testid="chat-caveats-callout"]')
    expect(callout.text()).toContain('Nota da base:')
    expect(callout.text()).toContain('Projetos inferidos a partir de orientações possuem datas ausentes.')
    wrapper.unmount()
  })

  it('adapta opções de "Exibir" do gráfico ao total de registros (sem opções >= total) e oculta na Pizza', async () => {
    const makeChartMsg = (count: number): ChatMessage => {
      const rows = makeTableRows(count)
      return {
        id: `m-limit-${count}`,
        type: 'ai',
        text: 'Resumo.',
        timestamp: '2026-12-16T10:00:00Z',
        table: rows,
        chart: {
          categories: rows.map((r) => r.grande_area),
          series: [{ name: 'Total', data: rows.map((r) => r.total) }],
        },
      }
    }

    const extractLimitButtons = (wrapper: ReturnType<typeof mountBubble>) =>
      wrapper
        .findAll('button')
        .map((b) => b.text().trim())
        .filter((t) => /^(5|10|15|Todos \(\d+\))$/.test(t))

    // 8 itens -> mostra apenas 5 e Todos (8)
    const w8 = mountBubble(makeChartMsg(8))
    expect(w8.text()).toContain('Exibir')
    expect(w8.text()).not.toContain('Mostrar no gráfico:')
    expect(extractLimitButtons(w8)).toEqual(['5', 'Todos (8)'])
    w8.unmount()

    // 15 itens -> mostra 5, 10 e Todos (15) (sem duplicar 15)
    const w15 = mountBubble(makeChartMsg(15))
    expect(extractLimitButtons(w15)).toEqual(['5', '10', 'Todos (15)'])
    w15.unmount()

    // 20 itens -> mostra 5, 10, 15 e Todos (20); ao trocar para Pizza, oculta "Exibir"
    const w20 = mountBubble(makeChartMsg(20))
    expect(extractLimitButtons(w20)).toEqual(['5', '10', '15', 'Todos (20)'])
    await w20.get('button[data-chart-type="pie"]').trigger('click')
    expect(extractLimitButtons(w20)).toEqual([])
    expect(w20.text()).not.toContain('Exibir')
    w20.unmount()
  })

  it('posiciona o botão de copiar resposta abaixo do card e unifica a tipografia com o botão de copiar pergunta', () => {
    const aiWrapper = mountBubble({
      id: 'm-copy-ai',
      type: 'ai',
      text: 'Resposta de teste.',
      timestamp: '2026-12-16T12:00:00Z',
    })
    const aiCopy = aiWrapper.get('[data-testid="chat-copy-ai-btn"]')
    expect(aiCopy.classes()).toContain('font-medium')
    expect(aiCopy.classes()).not.toContain('uppercase')
    // Fica no rodapé, após o card da resposta
    const innerChildren = Array.from(aiWrapper.element.firstElementChild!.children)
    expect(innerChildren.at(-1)!.contains(aiCopy.element)).toBe(true)
    aiWrapper.unmount()

    const userWrapper = mountBubble({
      id: 'm-copy-user',
      type: 'user',
      text: 'Pergunta de teste?',
      timestamp: '2026-12-16T12:00:00Z',
    })
    const userCopy = userWrapper.get('[data-testid="chat-copy-user-btn"]')
    expect(userCopy.classes()).toContain('font-medium')
    expect(userCopy.classes()).not.toContain('uppercase')
    expect(userCopy.classes()).not.toContain('font-bold')
    userWrapper.unmount()
  })
})

describe('ChatMessageBubble.vue — exportação CSV e Excel', () => {
  it('oculta botão Exportar em mensagens puramente textuais ou resultados escalares', () => {
    const textOnly = mountBubble({
      id: 'm-text',
      type: 'ai',
      text: 'Olá! Como posso ajudar?',
      timestamp: '2026-11-26T14:00:00Z',
    })
    expect(textOnly.find('[data-testid="chat-export-btn"]').exists()).toBe(false)
    textOnly.unmount()

    const scalar = mountBubble({
      id: 'm-scalar',
      type: 'ai',
      text: 'Existem 236 projetos.',
      timestamp: '2026-11-26T14:00:00Z',
      sql: 'SELECT COUNT(*) AS total FROM vfact_projeto_pesquisa_resolved',
      table: [{ total: 236 }],
      isScalarResult: true,
    })
    expect(scalar.find('[data-testid="chat-export-btn"]').exists()).toBe(false)
    scalar.unmount()
  })

  it('exibe botão Exportar em respostas com tabela/gráfico e emite todos os registros (ignorando rowLimit=10)', async () => {
    const rows = makeTableRows(20)
    const wrapper = mountBubble({
      id: 'm-table',
      type: 'ai',
      text: 'Projetos por área.',
      timestamp: '2026-11-26T14:00:00Z',
      sql: 'SELECT grande_area, COUNT(*) AS total FROM vfact_projeto_pesquisa_resolved GROUP BY grande_area',
      table: rows,
    })

    // Na tela, a tabela exibe todos os 20 registros com rolagem (sem paginação)
    expect(wrapper.text()).toContain('20 registros')
    expect(wrapper.findAll('tbody tr')).toHaveLength(20)

    const exportBtn = wrapper.get('[data-testid="chat-export-btn"]')
    expect(exportBtn.attributes('aria-haspopup')).toBe('menu')
    expect(exportBtn.attributes('aria-expanded')).toBe('false')

    await exportBtn.trigger('click')
    expect(exportBtn.attributes('aria-expanded')).toBe('true')
    const menu = findExportMenu()
    expect(menu).not.toBeNull()
    expect(menu!.getAttribute('role')).toBe('menu')

    menu!.querySelector<HTMLButtonElement>('button[role="menuitem"]:first-child')!.click()
    await wrapper.vm.$nextTick()
    expect(findExportMenu()).toBeNull()

    const emittedCsv = wrapper.emitted('export')
    expect(emittedCsv).toHaveLength(1)
    expect(emittedCsv![0][0]).toMatchObject({ format: 'csv' })
    expect((emittedCsv![0][0] as { message: ChatMessage }).message.table).toHaveLength(20)

    await exportBtn.trigger('click')
    findExportMenu()!.querySelector<HTMLButtonElement>('button[role="menuitem"]:last-child')!.click()
    await wrapper.vm.$nextTick()
    const emittedAll = wrapper.emitted('export')
    expect(emittedAll).toHaveLength(2)
    expect(emittedAll![1][0]).toMatchObject({ format: 'xlsx' })
    expect((emittedAll![1][0] as { message: ChatMessage }).message.table).toHaveLength(20)

    wrapper.unmount()
  })

  it('fecha menu Exportar com Esc bloqueando propagação para o listener global do chat', async () => {
    const wrapper = mountBubble({
      id: 'm-esc',
      type: 'ai',
      text: 'Tabela.',
      timestamp: '2026-11-26T14:00:00Z',
      sql: 'SELECT 1',
      table: makeTableRows(3),
    })

    const windowEscSpy = vi.fn()
    window.addEventListener('keydown', windowEscSpy)
    try {
      await wrapper.get('[data-testid="chat-export-btn"]').trigger('click')
      expect(findExportMenu()).not.toBeNull()

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
      await wrapper.vm.$nextTick()

      expect(findExportMenu()).toBeNull()
      expect(windowEscSpy).not.toHaveBeenCalled()
    } finally {
      window.removeEventListener('keydown', windowEscSpy)
      wrapper.unmount()
    }
  })

  it('fecha menu Exportar ao clicar fora', async () => {
    const wrapper = mountBubble({
      id: 'm-outside',
      type: 'ai',
      text: 'Tabela.',
      timestamp: '2026-11-26T14:00:00Z',
      sql: 'SELECT 1',
      table: makeTableRows(3),
    })

    await wrapper.get('[data-testid="chat-export-btn"]').trigger('click')
    expect(findExportMenu()).not.toBeNull()

    document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))
    await wrapper.vm.$nextTick()
    expect(findExportMenu()).toBeNull()

    wrapper.unmount()
  })
})
