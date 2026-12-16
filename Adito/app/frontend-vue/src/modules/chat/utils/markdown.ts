function escapeHtml(value: string) {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}

function buildExternalLink(url: string, label?: string) {
  const safeUrl = escapeHtml(url)
  const isLattes = /lattes\.cnpq\.br/i.test(url)
  const finalLabel = label ? escapeHtml(label) : (isLattes ? 'Link do Lattes' : safeUrl)
  return `<a href="${safeUrl}" data-external-url="${safeUrl}" target="_blank" rel="noopener noreferrer">${finalLabel}</a>`
}

function renderInlineMarkdown(value: string) {
  const linkPlaceholders: string[] = []
  const stashLink = (html: string) => {
    const token = `\u0000LINK${linkPlaceholders.length}\u0000`
    linkPlaceholders.push(html)
    return token
  }

  // 1. Links Markdown [rótulo](http(s)://...) -> preserva rótulo amigável (normalizando "Lattes" -> "Link do Lattes")
  let text = value.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/gi,
    (_match, rawLabel: string, url: string) => {
      const cleanLabel = rawLabel.trim()
      const label = /^lattes$/i.test(cleanLabel) ? 'Link do Lattes' : cleanLabel
      return stashLink(buildExternalLink(url, label))
    },
  )

  // 2. URLs puras http(s)://... -> clicáveis (Lattes vira "Link do Lattes")
  text = text.replace(
    /(https?:\/\/[^\s<>"')]+?)([.,;:!?)]*(?=\s|$))/gi,
    (_match, url: string, trailing: string) => `${stashLink(buildExternalLink(url))}${trailing}`,
  )

  let html = escapeHtml(text)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')

  for (let i = 0; i < linkPlaceholders.length; i += 1) {
    html = html.replace(`\u0000LINK${i}\u0000`, linkPlaceholders[i])
  }

  return html
}

export function renderMarkdown(value: string) {
  const lines = value.split(/\r?\n/)
  const html: string[] = []
  let activeList: 'ul' | 'ol' | null = null

  const closeList = (type?: 'ul' | 'ol') => {
    if (activeList && (!type || type !== activeList)) {
      html.push(`</${activeList}>`)
      activeList = null
    }
  }

  const openList = (type: 'ul' | 'ol') => {
    if (activeList === type) return
    closeList()
    html.push(`<${type}>`)
    activeList = type
  }

  for (const line of lines) {
    const trimmed = line.trim()

    if (!trimmed) {
      closeList()
      continue
    }

    if (/^---+$/.test(trimmed)) {
      closeList()
      html.push('<hr>')
      continue
    }

    const heading = trimmed.match(/^(#{1,3})\s+(.+)$/)
    if (heading) {
      closeList()
      const level = heading[1].length
      html.push(`<h${level}>${renderInlineMarkdown(heading[2])}</h${level}>`)
      continue
    }

    const bullet = trimmed.match(/^[-*]\s+(.+)$/)
    if (bullet) {
      openList('ul')
      html.push(`<li>${renderInlineMarkdown(bullet[1])}</li>`)
      continue
    }

    const numbered = trimmed.match(/^\d+\.\s+(.+)$/)
    if (numbered) {
      openList('ol')
      html.push(`<li>${renderInlineMarkdown(numbered[1])}</li>`)
      continue
    }

    closeList()
    html.push(`<p>${renderInlineMarkdown(trimmed)}</p>`)
  }

  closeList()
  return html.join('')
}
