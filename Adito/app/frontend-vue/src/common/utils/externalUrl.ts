import { invoke } from '@tauri-apps/api/core'

const HTTP_URL_RE = /^https?:\/\/\S+$/i

let activeTooltip: HTMLDivElement | null = null
let activeTimer: ReturnType<typeof setTimeout> | null = null

function clearFloatingTooltip() {
  if (activeTimer) {
    clearTimeout(activeTimer)
    activeTimer = null
  }
  if (activeTooltip) {
    activeTooltip.remove()
    activeTooltip = null
  }
}

function showFloatingLinkTooltip(anchorEl: HTMLElement | null | undefined, browser: string | null) {
  if (typeof document === 'undefined' || typeof window === 'undefined' || !anchorEl) return
  clearFloatingTooltip()

  const rect = anchorEl.getBoundingClientRect()
  if (rect.width === 0 && rect.height === 0) return

  const label = browser ? `Abrindo no ${browser}...` : 'Abrindo no navegador...'
  const tip = document.createElement('div')
  tip.setAttribute('role', 'status')
  tip.dataset.testid = 'external-link-tooltip'
  tip.textContent = `↗ ${label}`

  const centerX = rect.left + rect.width / 2
  const clampedX = Math.max(110, Math.min(centerX, window.innerWidth - 110))
  const aboveY = rect.top - 38
  const topY = aboveY >= 10 ? aboveY : rect.bottom + 8

  Object.assign(tip.style, {
    position: 'fixed',
    left: `${clampedX}px`,
    top: `${topY}px`,
    transform: 'translate(-50%, 4px)',
    opacity: '0',
    transition: 'opacity 150ms ease-out, transform 150ms ease-out',
    zIndex: '90',
    pointerEvents: 'none',
    backgroundColor: '#173F35',
    color: '#ffffff',
    fontSize: '12px',
    fontWeight: '500',
    lineHeight: '1.2',
    padding: '6px 12px',
    borderRadius: '8px',
    boxShadow: '0 8px 20px rgba(0, 0, 0, 0.22)',
    whiteSpace: 'nowrap',
  })

  document.body.appendChild(tip)
  activeTooltip = tip

  // Anima entrada suave no próximo frame
  requestAnimationFrame(() => {
    if (activeTooltip !== tip) return
    tip.style.opacity = '1'
    tip.style.transform = 'translate(-50%, 0)'
  })

  activeTimer = setTimeout(() => {
    if (activeTooltip !== tip) return
    tip.style.opacity = '0'
    tip.style.transform = 'translate(-50%, -2px)'
    activeTimer = setTimeout(() => {
      if (activeTooltip === tip) clearFloatingTooltip()
    }, 160)
  }, 2100)
}

/**
 * Abre um link externo HTTP(S) no navegador padrão do sistema (quando rodando no desktop Tauri)
 * ou em nova aba quando executado direto no navegador, exibindo um balão flutuante discreto
 * acima do elemento clicado (Opção A).
 */
export async function openExternalUrl(
  rawUrl: string,
  anchorEl?: HTMLElement | null,
): Promise<void> {
  const url = String(rawUrl || '').trim()
  if (!HTTP_URL_RE.test(url)) return

  let browser: string | null = null
  const isTauri = typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window
  if (isTauri) {
    try {
      browser = (await invoke<string | null>('abrir_url_externa', { url })) || null
      showFloatingLinkTooltip(anchorEl, browser)
      return
    } catch {
      // Fallback para window.open caso o comando não esteja disponível
    }
  }

  if (typeof window !== 'undefined') {
    window.open(url, '_blank', 'noopener,noreferrer')
    showFloatingLinkTooltip(anchorEl, browser)
  }
}
