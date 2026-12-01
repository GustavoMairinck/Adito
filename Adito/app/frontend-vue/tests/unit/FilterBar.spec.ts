import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import FilterBar from '@/modules/dashboard/components/FilterBar.vue'
import type { Filters } from '@/modules/dashboard/composables/useDashboardData'

const baseProps = {
  filtros: { ano: '', area: '', modalidade: '', status: '', projeto: '' } as Filters,
  anosDisponiveis: [2024, 2023],
  areasDisponiveis: ['Engenharias', 'Ciências Exatas'],
  modalidadesDisponiveis: ['PIBIC', 'PIBITI'],
  statusDisponiveis: ['BOLSISTA', 'VOLUNTARIO'],
}

function mountFilterBar(filtrosOverride: Partial<Filters> = {}) {
  return mount(FilterBar, {
    props: {
      ...baseProps,
      filtros: { ...baseProps.filtros, ...filtrosOverride },
    },
    global: {
      directives: {
        motion: {},
      },
    },
  })
}

describe('modules/dashboard/components/FilterBar.vue', () => {
  it('emite update:filtros ao selecionar ano e não exibe botão Limpar quando filtros estão vazios', async () => {
    const wrapper = mountFilterBar()
    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Limpar'))
    expect(clearBtn).toBeUndefined()

    const anoSelect = wrapper.get('#dashboard-filter-ano')
    await anoSelect.trigger('click')
    const opt2024 = Array.from(document.body.querySelectorAll('li[role="option"]')).find(
      (el) => el.textContent?.trim() === '2024'
    )
    expect(opt2024).toBeTruthy()
    opt2024!.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))

    const emitted = wrapper.emitted('update:filtros')
    expect(emitted).toBeTruthy()
    expect(emitted![0][0]).toMatchObject({ ano: '2024' })

    // Simula o pai aplicando o filtro emitido ('2024') sobre anosDisponiveis numéricos ([2024, 2023])
    await wrapper.setProps({
      filtros: emitted![0][0] as Filters,
    })
    expect(anoSelect.text()).toContain('2024')
    expect(anoSelect.text()).not.toContain('Selecione')
    wrapper.unmount()
  })

  it('emite busca direta ao pressionar Enter e evita emissão redundante quando texto não muda', async () => {
    const wrapper = mountFilterBar({ projeto: 'Robótica' })
    const input = wrapper.find('input[placeholder="Projeto ou orientador..."]')

    await input.trigger('keydown.enter')
    expect(wrapper.emitted('update:filtros')).toBeFalsy()

    await input.setValue('Visão Computacional')
    await input.trigger('keydown.enter')
    expect(wrapper.emitted('update:filtros')![0][0]).toMatchObject({ projeto: 'Visão Computacional' })
  })

  it('exibe botão Limpar quando há filtro ativo e emite evento clear ao clicar', async () => {
    const wrapper = mountFilterBar({ ano: '2023' })
    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Limpar'))
    expect(clearBtn).toBeDefined()
    expect(clearBtn!.text()).toContain('Limpar')

    await clearBtn!.trigger('click')
    expect(wrapper.emitted('clear')).toHaveLength(1)
  })
})
