import { describe, expect, it } from 'vitest'
import { renderMarkdown } from '@/modules/chat/utils/markdown'

describe('modules/chat/utils/markdown', () => {
  it('escapa HTML malicioso para prevenir XSS', () => {
    const html = renderMarkdown('<script>alert("xss")</script>')
    expect(html).toBe('<p>&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;</p>')
    expect(html).not.toContain('<script>')
  })

  it('renderiza headings, separadores e formatação inline', () => {
    const md = [
      '# Panorama IFES',
      '## Resumo',
      '---',
      'Existem **236 projetos** com *bolsas* na view `vfact_projeto_pesquisa_resolved`.',
    ].join('\n')

    const html = renderMarkdown(md)
    expect(html).toContain('<h1>Panorama IFES</h1>')
    expect(html).toContain('<h2>Resumo</h2>')
    expect(html).toContain('<hr>')
    expect(html).toContain(
      '<p>Existem <strong>236 projetos</strong> com <em>bolsas</em> na view <code>vfact_projeto_pesquisa_resolved</code>.</p>',
    )
  })

  it('agrupa listas não ordenadas e ordenadas e fecha tags corretamente', () => {
    const md = [
      '- SRC',
      '- SigPesq',
      '1. Primeiro',
      '2. Segundo',
      'Parágrafo final',
    ].join('\n')

    const html = renderMarkdown(md)
    expect(html).toBe(
      '<ul><li>SRC</li><li>SigPesq</li></ul><ol><li>Primeiro</li><li>Segundo</li></ol><p>Parágrafo final</p>',
    )
  })

  it('renderiza links Markdown e URLs puras clicáveis (Lattes como Link do Lattes) e bloqueia esquemas inseguros', () => {
    const html = renderMarkdown(
      'Currículo ([Lattes](http://lattes.cnpq.br/7036261180355869)). Outro: http://lattes.cnpq.br/9860697624155451 e https://ifes.edu.br/pesquisa.',
    )
    expect(html).not.toContain('[Lattes]')
    expect(html).toContain(
      '<a href="http://lattes.cnpq.br/7036261180355869" data-external-url="http://lattes.cnpq.br/7036261180355869" target="_blank" rel="noopener noreferrer">Link do Lattes</a>)',
    )
    expect(html).toContain(
      '<a href="http://lattes.cnpq.br/9860697624155451" data-external-url="http://lattes.cnpq.br/9860697624155451" target="_blank" rel="noopener noreferrer">Link do Lattes</a>',
    )
    expect(html).toContain(
      '<a href="https://ifes.edu.br/pesquisa" data-external-url="https://ifes.edu.br/pesquisa" target="_blank" rel="noopener noreferrer">https://ifes.edu.br/pesquisa</a>.',
    )

    const unsafe = renderMarkdown('[clique](javascript:alert(1))')
    expect(unsafe).not.toContain('<a ')
  })

  it('não deixa URL pura engolir negrito (**) nem transformar URL dentro de código inline', () => {
    const boldLink = renderMarkdown('Veja **https://lattes.cnpq.br/123** para detalhes.')
    expect(boldLink).toContain(
      '<strong><a href="https://lattes.cnpq.br/123" data-external-url="https://lattes.cnpq.br/123" target="_blank" rel="noopener noreferrer">Link do Lattes</a></strong>',
    )
    expect(boldLink).not.toContain('**')
    expect(boldLink).not.toContain('123**')

    const codeLink = renderMarkdown('Exemplo literal: `https://a.com/x` no texto.')
    expect(codeLink).toContain('<code>https://a.com/x</code>')
    expect(codeLink).not.toContain('<a ')
  })

  it('converte datas ISO (AAAA-MM-DD) no texto corrido para DD/MM/AAAA sem alterar URLs nem código inline', () => {
    const html = renderMarkdown(
      'Atualização em **2026-09-08**. Código `2026-09-08` e link https://ifes.edu.br/2026-09-08/doc.',
    )
    expect(html).toContain('Atualização em <strong>08/09/2026</strong>.')
    expect(html).toContain('<code>2026-09-08</code>')
    expect(html).toContain('href="https://ifes.edu.br/2026-09-08/doc"')
  })
})
