import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import { DEFAULT_LLM_PROVIDERS, type LlmConfigStatus } from '@/common/api/llmKey'

const listProvidersMock = vi.fn()
const llmConfigStatusMock = vi.fn()
const testAndSaveConfigMock = vi.fn()
const clearKeyMock = vi.fn()
const loadLocalUserMock = vi.fn()
const callMock = vi.fn()
const getVersionMock = vi.fn()

const userRef = ref<Record<string, unknown> | null>({
  username: 'local',
  llm_configured: false,
  llm_provider: 'gemini',
  llm_provider_label: 'Gemini',
  llm_model: 'gemini-3.5-flash-lite',
  llm_is_local: false,
})

vi.mock('@tauri-apps/api/app', () => ({
  getVersion: (...args: unknown[]) => getVersionMock(...args),
}))

vi.mock('@/common/api/core', () => ({
  call: (...args: unknown[]) => callMock(...args),
}))

vi.mock('@/common/api/llmKey', async () => {
  const actual = await vi.importActual<typeof import('@/common/api/llmKey')>('@/common/api/llmKey')
  return {
    ...actual,
    listProviders: (...args: unknown[]) => listProvidersMock(...args),
    llmConfigStatus: (...args: unknown[]) => llmConfigStatusMock(...args),
    testAndSaveConfig: (...args: unknown[]) => testAndSaveConfigMock(...args),
    clearKey: (...args: unknown[]) => clearKeyMock(...args),
  }
})

vi.mock('@/modules/auth/composables/useAuth', () => ({
  useAuth: () => ({
    user: userRef,
    loadLocalUser: loadLocalUserMock,
  }),
}))

const verificarAtualizacoesMock = vi.fn()
const baseStatusRef = ref<{ instalado: boolean; versao: string | null; desenvolvimento: boolean; chave_configurada: boolean } | null>({
  instalado: true,
  versao: '2026-11-20',
  desenvolvimento: false,
  chave_configurada: true,
})
const appUpdateRef = ref<{ version: string } | null>(null)
const erroVerificacaoRef = ref<string | null>(null)

vi.mock('@/common/composables/useAtualizacoes', async () => {
  const actual = await vi.importActual<typeof import('@/common/composables/useAtualizacoes')>(
    '@/common/composables/useAtualizacoes',
  )
  return {
    ...actual,
    useAtualizacoes: () => {
      const real = actual.useAtualizacoes()
      return {
        ...real,
        status: baseStatusRef,
        app: appUpdateRef,
        dadosNovos: ref(null),
        verificando: ref(false),
        erroVerificacao: erroVerificacaoRef,
        verificar: (...args: unknown[]) => verificarAtualizacoesMock(...args),
      }
    },
  }
})

import ConfiguracoesView from '@/modules/settings/views/ConfiguracoesView.vue'
import { _resetAtualizacoes, AUTO_UPDATE_STORAGE_KEY } from '@/common/composables/useAtualizacoes'
import { FONT_SCALE_STORAGE_KEY } from '@/common/composables/useFontScale'

function makeStatus(overrides: Partial<LlmConfigStatus> = {}): LlmConfigStatus {
  return {
    provider: 'gemini',
    model: 'gemini-3.5-flash-lite',
    base_url: null,
    configured: false,
    store_available: true,
    has_key_by_provider: {
      gemini: false,
      openai: false,
      openrouter: false,
      mistral: false,
      zai: false,
      together: false,
      fireworks: false,
      ollama: false,
    },
    error: null,
    ...overrides,
  }
}

async function selectProviderOption(wrapper: VueWrapper, label: string) {
  await wrapper.get('#llm-provider').trigger('click')
  const option = wrapper.findAll('[role="option"]').find((el) => el.text().includes(label))
  expect(option, `opção ${label} deveria existir no dropdown`).toBeDefined()
  await option!.trigger('mousedown')
}

function findDialogButton(text: string): HTMLButtonElement | undefined {
  const dialogs = Array.from(document.body.querySelectorAll('[role="dialog"]'))
  for (const dialog of dialogs) {
    const btn = Array.from(dialog.querySelectorAll('button')).find((b) => b.textContent?.trim() === text)
    if (btn) return btn
  }
  return undefined
}

async function clickTab(wrapper: VueWrapper, label: string) {
  const tab = wrapper.findAll('[role="tab"]').find((el) => el.text().includes(label))
  expect(tab, `aba ${label} deveria existir`).toBeDefined()
  await tab!.trigger('click')
  await flushPromises()
}

function createTestRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/configuracoes', name: 'Configuracoes', component: ConfiguracoesView },
      { path: '/admin', redirect: '/configuracoes' },
      { path: '/chat', name: 'Chat', component: { template: '<div>Chat</div>' } },
    ],
  })
}

const activeWrappers: VueWrapper[] = []

function trackMount<T extends VueWrapper>(wrapper: T): T {
  activeWrappers.push(wrapper)
  return wrapper
}

describe('ConfiguracoesView.vue', () => {
  beforeEach(() => {
    _resetAtualizacoes()
    localStorage.clear()
    listProvidersMock.mockReset().mockResolvedValue(DEFAULT_LLM_PROVIDERS)
    llmConfigStatusMock.mockReset().mockResolvedValue(makeStatus())
    testAndSaveConfigMock.mockReset()
    clearKeyMock.mockReset().mockResolvedValue(undefined)
    loadLocalUserMock.mockReset().mockResolvedValue(userRef.value)
    verificarAtualizacoesMock.mockReset().mockResolvedValue(undefined)
    getVersionMock.mockReset().mockResolvedValue('0.4.2')
    callMock.mockReset().mockImplementation((method: string) => {
      if (method === 'admin.contextos') {
        return Promise.resolve([
          {
            id: 'ctx-1',
            slug: 'pesquisa-extensao-ifes',
            nome: 'Pesquisa e Extensão IFES',
            descricao: 'Base consolidada',
            ativo: true,
            tabelas: ['vfact_projeto_pesquisa_resolved'],
            rag_itens: 12,
            valores: 340,
            atualizado_em: '2026-11-20T10:00:00Z',
            erros: [],
          },
        ])
      }
      if (method === 'admin.query_executions') {
        return Promise.resolve([
          {
            id: 'q-1',
            question_original: 'Quantos projetos ativos?',
            generated_sql: 'SELECT COUNT(*) FROM vfact_projeto_pesquisa_resolved',
            is_valid: true,
            error_message: null,
            execution_time_ms: 14,
            created_at: '2026-11-20T10:00:00Z',
          },
        ])
      }
      if (method === 'admin.system_status') {
        return Promise.resolve({
          services: [
            { name: 'app.db', status: 'online', latency_ms: 1, url: '/local/app.db' },
            { name: 'dados.db', status: 'online', latency_ms: 2, url: '/local/dados.db' },
          ],
          systemStats: { version: '0.1.1' },
          embeddings: {
            modelo: 'e5-small-int8',
            modelo_pronto: true,
            modelo_erro: null,
            valores_disponiveis: true,
            valores: 1200,
            motivo: null,
          },
        })
      }
      return Promise.resolve({})
    })
    userRef.value = {
      username: 'local',
      llm_configured: false,
      llm_provider: 'gemini',
      llm_provider_label: 'Gemini',
      llm_model: 'gemini-3.5-flash-lite',
      llm_is_local: false,
    }
    baseStatusRef.value = {
      instalado: true,
      versao: '2026-11-20',
      desenvolvimento: false,
      chave_configurada: true,
    }
    appUpdateRef.value = null
    erroVerificacaoRef.value = null
  })

  afterEach(() => {
    while (activeWrappers.length > 0) {
      activeWrappers.pop()?.unmount()
    }
    document.body.innerHTML = ''
  })

  it('exibe as 5 abas unificadas sem Base de conhecimento e abre Provedor de IA por padrão', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    const tabLabels = wrapper.findAll('[role="tab"]').map((t) => t.text().trim())
    expect(tabLabels).toEqual(['Provedor de IA', 'Contextos de dados', 'Auditoria SQL', 'Aparência', 'Sistema'])
    expect(wrapper.text()).not.toContain('Base de conhecimento')
    expect(wrapper.text()).not.toContain('Wipe & Retrain')

    const iaTab = wrapper.get('[data-testid="settings-ia-tab"]')
    expect(iaTab.classes()).not.toContain('max-w-3xl')
    expect(iaTab.classes()).toContain('space-y-6')
  })

  it('troca de provedor no dropdown customizado preenche modelo padrão e atualiza texto de privacidade para Mistral AI', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    await selectProviderOption(wrapper, 'Mistral AI')

    const modelInput = wrapper.get<HTMLInputElement>('#llm-model')
    expect(modelInput.element.value).toBe('ministral-8b-latest')
    expect(wrapper.text()).toContain('envia para Mistral AI')
    expect(wrapper.text()).not.toContain('funciona em modo só-chat')
  })

  it('permite abrir Opções avançadas (Base URL) em provedores com URL customizável como Z.AI', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    await selectProviderOption(wrapper, 'Z.AI (GLM)')
    expect(wrapper.find('#llm-base-url').exists()).toBe(false)
    const advBtn = wrapper.findAll('button').find((b) => b.text().includes('Opções avançadas'))
    expect(advBtn).toBeDefined()
    await advBtn!.trigger('click')
    expect(wrapper.find('#llm-base-url').exists()).toBe(true)
  })

  it('permite salvar Ollama local sem chave e exibe privacidade 100% local', async () => {
    testAndSaveConfigMock.mockResolvedValueOnce({ ok: true })
    llmConfigStatusMock
      .mockResolvedValueOnce(makeStatus())
      .mockResolvedValueOnce(makeStatus({ provider: 'ollama', model: 'qwen2.5:7b', configured: true }))

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    await selectProviderOption(wrapper, 'Ollama (Local)')
    expect(wrapper.text()).toContain('100% local — nenhum dado sai do seu computador')

    const submit = wrapper.get<HTMLButtonElement>('button[type="submit"]')
    expect(submit.element.disabled).toBe(false)

    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(testAndSaveConfigMock).toHaveBeenCalledWith({
      provider: 'ollama',
      model: 'qwen2.5:7b',
      baseUrl: undefined,
      key: undefined,
      useSavedKey: false,
    })
    expect(wrapper.text()).toContain('provedor local (Ollama (Local)) ativado')
  })

  it('reutiliza chave já salva no cofre sem exigir redigitação e remove apenas o provedor selecionado', async () => {
    llmConfigStatusMock
      .mockResolvedValueOnce(
        makeStatus({
          provider: 'openai',
          model: 'gpt-4o-mini',
          configured: true,
          has_key_by_provider: { gemini: true, openai: true },
        }),
      )
      .mockResolvedValue(
        makeStatus({
          provider: 'gemini',
          model: 'gemini-3.5-flash-lite',
          configured: true,
          has_key_by_provider: { gemini: true, openai: true },
        }),
      )
    testAndSaveConfigMock.mockResolvedValueOnce({ ok: true })

    const wrapper = trackMount(mount(ConfiguracoesView, { attachTo: document.body }))
    await flushPromises()

    await selectProviderOption(wrapper, 'Gemini')
    expect(wrapper.text()).toContain('Já existe uma chave salva no cofre para Gemini')

    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(testAndSaveConfigMock).toHaveBeenCalledWith({
      provider: 'gemini',
      model: 'gemini-3.5-flash-lite',
      baseUrl: undefined,
      key: undefined,
      useSavedKey: true,
    })

    const removeBtn = wrapper.findAll('button').find((b) => b.text().includes('Remover'))
    expect(removeBtn).toBeDefined()
    await removeBtn!.trigger('click')
    await flushPromises()

    expect(clearKeyMock).not.toHaveBeenCalled()
    const confirmBtn = findDialogButton('Remover chave')
    expect(confirmBtn).toBeDefined()
    confirmBtn!.click()
    await flushPromises()
    expect(clearKeyMock).toHaveBeenCalledWith('gemini')
  })

  it('alterna visibilidade da chave API e verifica atualizações da base local na aba Contextos de dados', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    const keyInput = wrapper.get<HTMLInputElement>('#llm-api-key')
    expect(keyInput.attributes('type')).toBe('password')

    const toggleBtn = wrapper.get('button[aria-label="Mostrar valor da chave"]')
    await toggleBtn.trigger('click')
    expect(keyInput.attributes('type')).toBe('text')

    await clickTab(wrapper, 'Contextos de dados')

    expect(wrapper.text()).toContain('Base de dados local')
    expect(wrapper.text()).toContain('20/11/2026')
    const checkBtn = wrapper.findAll('button').find((b) => b.text().includes('Verificar atualizações agora'))
    expect(checkBtn).toBeDefined()
    await checkBtn!.trigger('click')
    await flushPromises()
    expect(verificarAtualizacoesMock).toHaveBeenCalledWith({ forcar: true })
  })

  it('exibe erro amigável quando a validação falha', async () => {
    testAndSaveConfigMock.mockResolvedValueOnce({ ok: false, reason: 'Chave inválida para OpenAI.' })

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    await selectProviderOption(wrapper, 'OpenAI')
    await wrapper.get('#llm-api-key').setValue('sk-errada')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.text()).toContain('Chave inválida para OpenAI.')
  })

  it('exibe indicador "Em uso" apenas para o provedor realmente ativo no núcleo enquanto outros exibem "Chave salva"', async () => {
    userRef.value = {
      username: 'local',
      llm_configured: true,
      llm_provider: 'mistral',
      llm_provider_label: 'Mistral AI',
      llm_model: 'ministral-8b-latest',
      llm_is_local: false,
    }
    llmConfigStatusMock.mockResolvedValue(
      makeStatus({
        provider: 'mistral',
        model: 'ministral-8b-latest',
        configured: true,
        has_key_by_provider: { gemini: true, mistral: true },
      }),
    )

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    expect(wrapper.text()).toContain('Em uso')
    expect(wrapper.text()).toContain('Mistral AI')
    expect(wrapper.text()).toContain('ministral-8b-latest')

    await wrapper.get('#llm-provider').trigger('click')
    const options = wrapper.findAll('[role="option"]')
    const mistralOpt = options.find((el) => el.text().includes('Mistral AI'))!
    const geminiOpt = options.find((el) => el.text().includes('Gemini'))!
    expect(mistralOpt.text()).toContain('Em uso')
    expect(geminiOpt.text()).not.toContain('Em uso')
    expect(geminiOpt.text()).toContain('Chave salva')
  })

  it('abre direto a aba correta via deep-link ?aba=contextos e redireciona /admin para /configuracoes', async () => {
    const router = createTestRouter()
    await router.push('/admin')
    await router.isReady()
    expect(router.currentRoute.value.path).toBe('/configuracoes')

    await router.push('/configuracoes?aba=contextos')
    const wrapper = trackMount(mount(ConfiguracoesView, { global: { plugins: [router] } }))
    await flushPromises()

    expect(wrapper.text()).toContain('Contextos carregados')
    expect(wrapper.text()).toContain('pesquisa-extensao-ifes')
  })

  it('diferencia erro de rede, modo dev e atualização de aplicativo ao verificar atualizações em Contextos de dados', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Contextos de dados')

    const checkBtn = () => wrapper.findAll('button').find((b) => b.text().includes('Verificar atualizações agora'))!

    erroVerificacaoRef.value = 'sem rede'
    await checkBtn().trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Não foi possível verificar atualizações agora')
    expect(wrapper.text()).not.toContain('já estão na versão mais recente')

    erroVerificacaoRef.value = null
    appUpdateRef.value = { version: '0.2.0' }
    await checkBtn().trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Nova versão do aplicativo disponível (0.2.0)')

    appUpdateRef.value = null
    baseStatusRef.value = { instalado: true, versao: null, desenvolvimento: true, chave_configurada: false }
    await checkBtn().trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Modo desenvolvimento')
  })

  it('exige confirmação prévia e permite cancelamento cooperativo ($cancel) em Carregar e indexar contextos', async () => {
    let capturedSignal: AbortSignal | undefined
    callMock.mockImplementation((method: string, _params?: unknown, opts?: { signal?: AbortSignal }) => {
      if (method === 'admin.contextos') return Promise.resolve([])
      if (method === 'admin.bootstrap') {
        capturedSignal = opts?.signal
        return new Promise((_resolve, reject) => {
          opts?.signal?.addEventListener('abort', () => {
            const err = Object.assign(new Error('Cancelado'), { name: 'CanceledError', status: 499 })
            reject(err)
          })
        })
      }
      return Promise.resolve({})
    })

    const wrapper = trackMount(mount(ConfiguracoesView, { attachTo: document.body }))
    await flushPromises()
    await clickTab(wrapper, 'Contextos de dados')

    const syncBtn = wrapper.findAll('button').find((b) => b.text().includes('Carregar e indexar contextos'))!
    await syncBtn.trigger('click')
    await flushPromises()

    // Ainda não disparou sem confirmar
    expect(callMock.mock.calls.filter(([m]) => m === 'admin.bootstrap')).toHaveLength(0)

    const confirmStart = findDialogButton('Carregar e indexar')
    expect(confirmStart).toBeDefined()
    confirmStart!.click()
    await flushPromises()

    expect(callMock.mock.calls.filter(([m]) => m === 'admin.bootstrap')).toHaveLength(1)
    expect(capturedSignal?.aborted).toBe(false)

    // Clica em Cancelar -> abre ConfirmModal de confirmação
    const cancelBtn = wrapper.findAll('button').find((b) => b.text().trim() === 'Cancelar')
    expect(cancelBtn).toBeDefined()
    await cancelBtn!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('Cancelar carregamento de contextos')
    expect(capturedSignal?.aborted).toBe(false)

    // Confirma cancelamento -> dispara AbortSignal e grava status Cancelado
    findDialogButton('Sim, cancelar')!.click()
    await flushPromises()

    expect(capturedSignal?.aborted).toBe(true)
    expect(wrapper.text()).toContain('Operação cancelada pelo usuário')
    expect(wrapper.text()).toContain('Cancelado')
  })

  it('protege saída de rota durante indexação e dispara $cancel ao confirmar "Sair e cancelar"', async () => {
    let capturedSignal: AbortSignal | undefined
    callMock.mockImplementation((method: string, _params?: unknown, opts?: { signal?: AbortSignal }) => {
      if (method === 'admin.contextos') return Promise.resolve([])
      if (method === 'admin.bootstrap') {
        capturedSignal = opts?.signal
        return new Promise((_resolve, reject) => {
          opts?.signal?.addEventListener('abort', () => {
            reject(Object.assign(new Error('Cancelado'), { name: 'CanceledError', status: 499 }))
          })
        })
      }
      return Promise.resolve({})
    })

    const router = createTestRouter()
    await router.push('/configuracoes?aba=contextos')
    await router.isReady()

    const Host = { template: '<RouterView />' }
    const wrapper = trackMount(mount(Host, { attachTo: document.body, global: { plugins: [router] } }))
    await flushPromises()

    const syncBtn = wrapper.findAll('button').find((b) => b.text().includes('Carregar e indexar contextos'))!
    await syncBtn.trigger('click')
    await flushPromises()
    findDialogButton('Carregar e indexar')!.click()
    await flushPromises()

    // Tenta navegar para /chat -> modal de saída bloqueia
    const navPromise = router.push('/chat')
    await flushPromises()
    expect(document.body.textContent).toContain('Indexação em andamento')
    expect(router.currentRoute.value.path).toBe('/configuracoes')

    // Clica em "Permanecer aqui"
    findDialogButton('Permanecer aqui')!.click()
    await navPromise
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/configuracoes')
    expect(capturedSignal?.aborted).toBe(false)

    // Tenta navegar novamente e confirma "Sair e cancelar"
    const navConfirm = router.push('/chat')
    await flushPromises()
    findDialogButton('Sair e cancelar')!.click()
    await navConfirm
    await flushPromises()
    expect(capturedSignal?.aborted).toBe(true)
    expect(router.currentRoute.value.path).toBe('/chat')
  })

  it('exibe Auditoria SQL com expansão de consulta e sem botão "Promover para Treinamento"', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Auditoria SQL')

    expect(wrapper.text()).toContain('Total de Consultas')
    expect(wrapper.text()).toContain('Quantos projetos ativos?')

    const rowBtn = wrapper.findAll('button').find((b) => b.text().includes('Quantos projetos ativos?'))!
    await rowBtn.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('SELECT COUNT(*) FROM vfact_projeto_pesquisa_resolved')
    expect(wrapper.text()).not.toContain('Promover para Treinamento')
  })

  it('exibe aba Sistema sem SQLite Vec, com versão real via Tauri, status real da IA e toggle de atualização automática', async () => {
    userRef.value = {
      username: 'local',
      llm_configured: true,
      llm_provider: 'ollama',
      llm_provider_label: 'Ollama (Local)',
      llm_model: 'qwen2.5:7b',
      llm_is_local: true,
    }

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Sistema')

    const text = wrapper.text()
    expect(text).toContain('Status do Ecossistema')
    expect(text).toContain('app.db')
    expect(text).toContain('dados.db')
    expect(text).toContain('v0.4.2')
    expect(text).toContain('20/11/2026')
    expect(text).toContain('Atualizado')
    expect(text).toContain('IA em Operação')
    expect(text).toContain('Configurada')
    expect(text).toContain('Ollama (Local)')
    expect(text).toContain('qwen2.5:7b')
    expect(text).toContain('Local')

    // Itens removidos da aba Sistema
    expect(text).not.toContain('SQLite Vec')
    expect(text).not.toContain('Último Treino')
    expect(text).not.toContain('Vector Store')
    expect(text).not.toContain('Tempo de Atividade')

    // Toggle de atualização automática persiste no localStorage
    const toggle = wrapper.get<HTMLInputElement>('#auto-update-toggle')
    expect(toggle.element.checked).toBe(false)
    expect(toggle.attributes('role')).toBe('switch')
    await toggle.setValue(true)
    expect(toggle.element.checked).toBe(true)
    expect(localStorage.getItem(AUTO_UPDATE_STORAGE_KEY)).toBe('true')
  })

  it('exibe "Não configurada" no card IA em Operação quando nenhuma IA está configurada e usa fallback de versão do backend', async () => {
    getVersionMock.mockRejectedValueOnce(new Error('fora do Tauri'))
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Sistema')

    expect(wrapper.text()).toContain('v0.1.1')
    expect(wrapper.text()).toContain('IA em Operação')
    expect(wrapper.text()).toContain('Não configurada')
  })

  it('permite alterar e persistir os 5 níveis de tamanho da fonte via régua e botões A-/A+ na aba Aparência', async () => {
    localStorage.removeItem(FONT_SCALE_STORAGE_KEY)
    delete document.documentElement.dataset.fontScale

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Aparência')

    expect(wrapper.text()).toContain('Tamanho da fonte')
    expect(wrapper.get('[data-testid="font-scale-preview"]').text()).toContain('Pré-visualização ao vivo')
    expect(wrapper.get('[data-testid="font-scale-current-label"]').text()).toBe('Médio')
    expect(wrapper.find('[data-testid="font-scale-reset"]').exists()).toBe(false)

    const muitoPequenoBtn = wrapper.get('[data-testid="font-scale-muito-pequeno"]')
    const pequenoBtn = wrapper.get('[data-testid="font-scale-pequeno"]')
    const padraoBtn = wrapper.get('[data-testid="font-scale-padrao"]')
    const grandeBtn = wrapper.get('[data-testid="font-scale-grande"]')
    const muitoGrandeBtn = wrapper.get('[data-testid="font-scale-muito-grande"]')
    const decBtn = wrapper.get<HTMLButtonElement>('[data-testid="font-scale-decrease"]')
    const incBtn = wrapper.get<HTMLButtonElement>('[data-testid="font-scale-increase"]')

    expect(padraoBtn.attributes('aria-checked')).toBe('true')
    expect(decBtn.element.disabled).toBe(false)
    expect(incBtn.element.disabled).toBe(false)

    // Diminui até Pequeno (tamanho original) e Muito pequeno via A-
    await decBtn.trigger('click')
    expect(pequenoBtn.attributes('aria-checked')).toBe('true')
    expect(document.documentElement.dataset.fontScale).toBe('pequeno')
    expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe('pequeno')
    expect(wrapper.find('[data-testid="font-scale-reset"]').exists()).toBe(true)

    await decBtn.trigger('click')
    expect(muitoPequenoBtn.attributes('aria-checked')).toBe('true')
    expect(decBtn.element.disabled).toBe(true)
    expect(document.documentElement.dataset.fontScale).toBe('muito-pequeno')

    // Seleciona Grande e avança até Muito grande via A+
    await grandeBtn.trigger('click')
    expect(grandeBtn.attributes('aria-checked')).toBe('true')
    expect(document.documentElement.dataset.fontScale).toBe('grande')

    await incBtn.trigger('click')
    expect(muitoGrandeBtn.attributes('aria-checked')).toBe('true')
    expect(incBtn.element.disabled).toBe(true)
    expect(document.documentElement.dataset.fontScale).toBe('muito-grande')
    expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe('muito-grande')

    // Restaura para o padrão
    await wrapper.get('[data-testid="font-scale-reset"]').trigger('click')
    expect(padraoBtn.attributes('aria-checked')).toBe('true')
    expect(document.documentElement.dataset.fontScale).toBe('padrao')
    expect(localStorage.getItem(FONT_SCALE_STORAGE_KEY)).toBe('padrao')
    expect(wrapper.find('[data-testid="font-scale-reset"]').exists()).toBe(false)
  })

  it('exibe avisos de busca semântica desligada e modelo local indisponível no card IA em Operação', async () => {
    getVersionMock.mockRejectedValueOnce(new Error('fora do Tauri'))
    callMock.mockImplementation((method: string) => {
      if (method === 'admin.system_status') {
        return Promise.resolve({
          services: [
            { name: 'app.db', status: 'online', latency_ms: 1, url: '/local/app.db' },
            { name: 'dados.db', status: 'online', latency_ms: 2, url: '/local/dados.db' },
          ],
          systemStats: { version: 'desconhecida' },
          embeddings: {
            modelo: 'e5-small-int8',
            modelo_pronto: false,
            modelo_erro: 'ONNX runtime ausente',
            valores_disponiveis: false,
            valores: 0,
            motivo: 'O dados.db não tem vetores de busca.',
          },
        })
      }
      return Promise.resolve([])
    })

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Sistema')

    expect(wrapper.text()).toContain('desconhecida')
    expect(wrapper.text()).not.toContain('vdesconhecida')
    expect(wrapper.text()).toContain('Busca semântica de valores desligada')
    expect(wrapper.text()).toContain('O dados.db não tem vetores de busca.')
    expect(wrapper.text()).toContain('Modelo de embedding local indisponível: ONNX runtime ausente')
  })

  it('normaliza log legado "running" em localStorage sem travar o botão Carregar e indexar contextos', async () => {
    localStorage.setItem(
      'adito_etl_logs',
      JSON.stringify([
        {
          id: 1,
          timestamp: '2026-11-20T10:00:00Z',
          message: 'Carga antiga interrompida',
          status: 'running',
          totalRecords: 0,
          changedRecords: 0,
          runs: [],
        },
      ]),
    )

    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()
    await clickTab(wrapper, 'Contextos de dados')

    const syncBtn = wrapper.findAll('button').find((b) => b.text().includes('Carregar e indexar contextos'))
    expect(syncBtn).toBeDefined()
    expect((syncBtn!.element as HTMLButtonElement).disabled).toBe(false)
  })

  it('mantém Gemini e Mistral AI no topo sem tag Beta e exibe Alpha com aviso ao selecionar provedor Alpha', async () => {
    const wrapper = trackMount(mount(ConfiguracoesView))
    await flushPromises()

    // Gemini (padrão) não exibe tag Beta nem aviso Alpha
    expect(wrapper.find('[data-testid="provider-maturity-selected-gemini"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="provider-alpha-aviso"]').exists()).toBe(false)

    // Abre dropdown: Gemini e Mistral AI aparecem no topo sem tag Beta; OpenAI e demais como Alpha
    await wrapper.get('#llm-provider').trigger('click')
    const options = wrapper.findAll('[role="option"]')
    expect(options[0].text()).toContain('Gemini')
    expect(options[1].text()).toContain('Mistral AI')
    expect(wrapper.find('[data-testid="provider-maturity-gemini"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="provider-maturity-mistral"]').exists()).toBe(false)
    expect(wrapper.get('[data-testid="provider-maturity-openai"]').text()).toBe('Alpha')
    expect(wrapper.get('[data-testid="provider-maturity-ollama"]').text()).toBe('Alpha')

    // Seleciona Mistral AI: sem tag Beta e sem aviso Alpha
    await options[1].trigger('mousedown')
    await flushPromises()
    expect(wrapper.find('[data-testid="provider-maturity-selected-mistral"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="provider-alpha-aviso"]').exists()).toBe(false)

    // Seleciona OpenAI (Alpha): exibe badge Alpha e aviso discreto sem mencionar (Beta)
    await selectProviderOption(wrapper, 'OpenAI')
    await flushPromises()
    expect(wrapper.get('[data-testid="provider-maturity-selected-openai"]').text()).toBe('Alpha')
    const avisoText = wrapper.get('[data-testid="provider-alpha-aviso"]').text()
    expect(avisoText).toContain('Provedor em fase Alpha')
    expect(avisoText).toContain('Gemini')
    expect(avisoText).not.toContain('(Beta)')
  })
})
