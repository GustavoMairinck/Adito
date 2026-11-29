import { afterEach, describe, expect, it } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import AppSelect, { type AppSelectOption } from '@/common/components/AppSelect.vue'

const sampleOptions: AppSelectOption[] = [
  { value: null, label: 'Todos os contextos' },
  { value: 'c1', label: 'Pesquisa e Extensão' },
  { value: 'c2', label: 'Ensino', disabled: true },
  { value: 25, label: '25 por página' },
]

let mounted: VueWrapper | null = null

afterEach(() => {
  mounted?.unmount()
  mounted = null
  document.body.innerHTML = ''
})

describe('common/components/AppSelect.vue', () => {
  it('renderiza rótulo da opção selecionada e placeholder quando valor não casa', async () => {
    mounted = mount(AppSelect, {
      attachTo: document.body,
      props: {
        id: 'teste-select',
        ariaLabel: 'Seletor de teste',
        modelValue: 'c1',
        options: sampleOptions,
        placeholder: 'Escolha uma opção',
      },
    })

    const trigger = mounted.get('button[role="combobox"]')
    expect(trigger.text()).toContain('Pesquisa e Extensão')
    expect(trigger.attributes('aria-expanded')).toBe('false')

    await mounted.setProps({ modelValue: 'inexistente' })
    expect(trigger.text()).toContain('Escolha uma opção')
  })

  it('abre listbox teleportado no body, seleciona opção (string/number/null) e fecha', async () => {
    mounted = mount(AppSelect, {
      attachTo: document.body,
      props: {
        id: 'teste-teleport',
        ariaLabel: 'Seletor teleport',
        modelValue: null,
        options: sampleOptions,
      },
    })

    const trigger = mounted.get('button[role="combobox"]')
    await trigger.trigger('click')
    await nextTick()

    const listbox = document.body.querySelector('ul[role="listbox"]')
    expect(listbox).not.toBeNull()
    expect(trigger.attributes('aria-expanded')).toBe('true')

    const options = Array.from(document.body.querySelectorAll('li[role="option"]'))
    expect(options).toHaveLength(4)
    expect(options[0].getAttribute('aria-selected')).toBe('true')

    // Seleciona opção numérica
    options[3].dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))
    await nextTick()

    expect(mounted.emitted('update:modelValue')?.[0]).toEqual([25])
    expect(mounted.emitted('change')?.[0]).toEqual([25])
    expect(document.body.querySelector('ul[role="listbox"]')).toBeNull()
  })

  it('ignora opções desabilitadas e navega corretamente por teclado (ArrowDown/Up, Home/End, Enter, Escape)', async () => {
    mounted = mount(AppSelect, {
      attachTo: document.body,
      props: {
        id: 'teste-teclado',
        modelValue: 'c1',
        options: sampleOptions,
      },
    })

    const root = mounted.get('div')
    await root.trigger('keydown', { key: 'ArrowDown' })
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).not.toBeNull()

    // A partir de c1 (idx 1), ArrowDown pula c2 (disabled, idx 2) e vai para 25 (idx 3)
    await root.trigger('keydown', { key: 'ArrowDown' })
    await nextTick()
    const highlighted = document.body.querySelector('li[data-highlighted="true"]')
    expect(highlighted?.textContent).toContain('25 por página')

    // Home volta para idx 0 (null)
    await root.trigger('keydown', { key: 'Home' })
    await nextTick()
    expect(document.body.querySelector('li[data-highlighted="true"]')?.textContent).toContain('Todos os contextos')

    // Enter seleciona null
    await root.trigger('keydown', { key: 'Enter' })
    await nextTick()
    expect(mounted.emitted('update:modelValue')?.[0]).toEqual([null])
    expect(document.body.querySelector('ul[role="listbox"]')).toBeNull()

    // Reabre com Space e fecha com Escape
    await root.trigger('keydown', { key: ' ' })
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).not.toBeNull()
    await root.trigger('keydown', { key: 'Escape' })
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).toBeNull()
  })

  it('fecha ao clicar fora e não abre quando disabled', async () => {
    mounted = mount(AppSelect, {
      attachTo: document.body,
      props: {
        modelValue: 'c1',
        options: sampleOptions,
      },
    })

    await mounted.get('button[role="combobox"]').trigger('click')
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).not.toBeNull()

    document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).toBeNull()

    await mounted.setProps({ disabled: true })
    await mounted.get('button[role="combobox"]').trigger('click')
    await nextTick()
    expect(document.body.querySelector('ul[role="listbox"]')).toBeNull()
  })
})
