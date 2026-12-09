import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import InicioEntityTable from '@/modules/inicio/components/InicioEntityTable.vue'

const callMock = vi.fn()
const exportarTabelaMock = vi.fn()

vi.mock('@/common/api/core', () => ({
  call: (...args: unknown[]) => callMock(...args),
}))

vi.mock('@/common/api/export', () => ({
  exportarTabela: (...args: unknown[]) => exportarTabelaMock(...args),
}))

describe('modules/inicio/components/InicioEntityTable.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    exportarTabelaMock.mockResolvedValue({ nome: 'inicio_pesquisadores.xlsx', caminho: null, modo: 'browser' })
    callMock.mockImplementation((_method: string, params: Record<string, unknown>) => {
      if (params.entidade === 'pesquisadores') {
        return Promise.resolve({
          entidade: 'pesquisadores',
          columns: [
            { key: 'nome_pesquisador', label: 'Pesquisador' },
            { key: 'link_lattes', label: 'Currículo Lattes' },
          ],
          field_formats: {},
          rows: [
            { nome_pesquisador: 'Ana Silva', link_lattes: 'http://lattes.cnpq.br/1234567890123456' },
          ],
          total: 1,
          page: 1,
          page_size: 10,
          truncated: false,
          export_limit: 5000,
        })
      }
      return Promise.resolve({
        entidade: 'projetos',
        columns: [
          { key: 'titulo_projeto', label: 'Título do projeto' },
          { key: 'ano_inicio', label: 'Ano' },
        ],
        field_formats: { ano_inicio: 'text' },
        rows: [{ titulo_projeto: 'IA na Indústria', ano_inicio: 2024 }],
        total: 1,
        page: 1,
        page_size: 10,
        truncated: false,
        export_limit: 5000,
      })
    })
  })

  it('alterna entidade, renderiza link Lattes seguro e exporta Excel reutilizando exportarTabela', async () => {
    const wrapper = mount(InicioEntityTable, {
      props: {
        title: 'Diretório',
        entities: [
          { key: 'projetos', label: 'Projetos', searchPlaceholder: 'Buscar projetos' },
          { key: 'pesquisadores', label: 'Pesquisadores', searchPlaceholder: 'Buscar pesquisadores' },
        ],
        filterParams: { campus: 'Serra', ano: null },
      },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('IA na Indústria')
    // Ano nunca deve ser exibido com separador de milhar ("2.024")
    expect(wrapper.text()).toContain('2024')
    expect(wrapper.text()).not.toContain('2.024')

    await wrapper.find('[data-testid="inicio-entidade-pesquisadores"]').trigger('click')
    await flushPromises()

    const link = wrapper.find('a[href="http://lattes.cnpq.br/1234567890123456"]')
    expect(link.exists()).toBe(true)
    expect(link.attributes('rel')).toBe('noopener noreferrer')

    await wrapper.find('[data-testid="inicio-exportar-btn"]').trigger('click')
    await wrapper.find('[data-testid="inicio-exportar-xlsx"]').trigger('click')
    await flushPromises()

    expect(callMock).toHaveBeenCalledWith(
      'inicio.lista',
      expect.objectContaining({ entidade: 'pesquisadores', export: true }),
    )
    expect(exportarTabelaMock).toHaveBeenCalledWith(
      [{ Pesquisador: 'Ana Silva', 'Currículo Lattes': 'http://lattes.cnpq.br/1234567890123456' }],
      'xlsx',
      expect.objectContaining({ label: 'inicio_pesquisadores' }),
    )
  })
})
