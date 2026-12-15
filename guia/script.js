'use strict';

const themeKey = 'adito-guia-tema';
const root = document.documentElement;

function loadTheme() {
  try {
    const saved = localStorage.getItem(themeKey);
    if (saved === 'dark' || saved === 'light') return saved;
  } catch {
    // O guia também funciona nos navegadores que bloqueiam o armazenamento.
  }
  return 'light';
}

root.dataset.theme = loadTheme();

document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.querySelector('.theme-toggle');
  const toggleLabel = toggle?.querySelector('.theme-label');
  const themeColor = document.querySelector('meta[name="theme-color"]');
  const brandAssets = document.querySelectorAll('[data-theme-brand]');

  function applyTheme(theme) {
    root.dataset.theme = theme;
    const action = theme === 'dark' ? 'Ativar modo claro' : 'Ativar modo escuro';
    const visibleLabel = theme === 'dark' ? 'Modo claro' : 'Modo escuro';
    if (toggle) {
      toggle.setAttribute('aria-label', action);
      toggle.title = action;
    }
    if (toggleLabel) toggleLabel.textContent = visibleLabel;
    if (themeColor) themeColor.content = theme === 'dark' ? '#171B20' : '#173F35';

    brandAssets.forEach((asset) => {
      const attr = asset.tagName === 'LINK' ? 'href' : 'src';
      const url = asset.getAttribute(attr);
      if (url) asset.setAttribute(attr, url.replace(/adito-(light|dark)\.png$/, `adito-${theme}.png`));
    });
  }

  applyTheme(root.dataset.theme);
  if (toggle) {
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      try {
        localStorage.setItem(themeKey, next);
      } catch {
        // A escolha continua válida nesta página.
      }
    });
  }

  // Sem a API (offline ou limite de requisições), os botões mantêm o link para a última release.
  const downloads = document.querySelectorAll('[data-sufixo]');
  if (downloads.length && window.fetch) {
    window.fetch('https://api.github.com/repos/SmartIdea-ifes-serra/Adito/releases/latest')
      .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
      .then((release) => {
        if (!release?.tag_name || !Array.isArray(release.assets)) return;
        const versao = document.querySelector('#versao');
        if (versao) versao.textContent = `· ${release.tag_name}`;
        const versaoCallout = document.querySelector('#versao-callout');
        if (versaoCallout) versaoCallout.textContent = release.tag_name;
        downloads.forEach((link) => {
          const asset = release.assets.find((a) => a.name?.endsWith(link.dataset.sufixo));
          if (!asset) return;
          link.href = asset.browser_download_url;
          link.removeAttribute('target');
        });
      })
      .catch(() => {});
  }

  // Abas de instalação por sistema operacional.
  const osTabs = [...document.querySelectorAll('.os-tab')];
  const osPanels = [...document.querySelectorAll('.os-panel')];
  osTabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      const target = tab.dataset.os;
      osTabs.forEach((candidate) => {
        const active = candidate === tab;
        candidate.classList.toggle('active', active);
        candidate.setAttribute('aria-selected', String(active));
      });
      osPanels.forEach((panel) => {
        panel.hidden = panel.dataset.panel !== target;
      });
    });
  });

  // Filtros por categoria das perguntas de exemplo.
  const filters = [...document.querySelectorAll('.filter')];
  const questions = [...document.querySelectorAll('.question')];
  const feedback = document.querySelector('#feedback');
  let activeFilter = 'todos';

  function applyFilters() {
    let count = 0;
    for (const question of questions) {
      const matchesCategory = activeFilter === 'todos' || question.dataset.category === activeFilter;
      question.hidden = !matchesCategory;
      if (!question.hidden) count++;
    }
    if (feedback) {
      feedback.textContent = count === 1 ? '1 pergunta exibida.' : `${count} perguntas exibidas.`;
    }
  }

  filters.forEach((filter) => {
    filter.addEventListener('click', () => {
      activeFilter = filter.dataset.filter;
      filters.forEach((candidate) => {
        const selected = filter === candidate;
        candidate.classList.toggle('active', selected);
        candidate.setAttribute('aria-pressed', String(selected));
      });
      applyFilters();
    });
  });

  // Cópia de perguntas e do e-mail de suporte.
  const copyStates = new WeakMap();

  async function copyText(text, button, defaultLabel) {
    const previous = copyStates.get(button);
    if (previous?.timer !== undefined) clearTimeout(previous.timer);
    const state = { timer: undefined };
    copyStates.set(button, state);
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const field = document.createElement('textarea');
        field.value = text;
        field.style.position = 'fixed';
        field.style.opacity = '0';
        document.body.append(field);
        try {
          field.select();
          if (!document.execCommand('copy')) throw new Error('Falha ao copiar');
        } finally {
          field.remove();
          button.focus();
        }
      }
      if (copyStates.get(button) !== state) return;
      button.textContent = 'Copiado!';
      if (feedback) feedback.textContent = 'Texto copiado.';
    } catch {
      if (copyStates.get(button) !== state) return;
      button.textContent = 'Selecione o texto';
      if (feedback) feedback.textContent = 'Selecione o texto para copiar.';
    }
    state.timer = setTimeout(() => {
      if (copyStates.get(button) === state) {
        button.textContent = defaultLabel;
        copyStates.delete(button);
      }
    }, 1700);
  }

  questions.forEach((question) => {
    const button = question.querySelector('.copy');
    const text = question.querySelector('p').textContent;
    const defaultLabel = button.textContent || 'Copiar';
    button.setAttribute('aria-label', `Copiar pergunta: ${text}`);
    button.addEventListener('click', () => copyText(text, button, defaultLabel));
  });

  const emailButton = document.querySelector('#copy-email');
  if (emailButton) {
    const emailText = emailButton.dataset.copyText || 'smartideaifes@gmail.com';
    const defaultLabel = emailButton.textContent || 'Copiar e-mail';
    emailButton.setAttribute('aria-label', `Copiar e-mail ${emailText}`);
    emailButton.addEventListener('click', () => copyText(emailText, emailButton, defaultLabel));
  }

  // Botão flutuante para voltar ao topo.
  const backToTop = document.querySelector('#back-to-top');
  if (backToTop) {
    backToTop.hidden = false;
    const updateBackToTop = () => {
      backToTop.classList.toggle('visible', (window.scrollY || 0) > 260);
    };
    if (window.addEventListener) {
      window.addEventListener('scroll', updateBackToTop, { passive: true });
    }
    updateBackToTop();
    backToTop.addEventListener('click', () => {
      if (!window.scrollTo) return;
      const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: reducedMotion ? 'auto' : 'smooth' });
    });
  }

  // Destaque da seção atual na barra lateral.
  if ('IntersectionObserver' in window) {
    const links = [...document.querySelectorAll('.sidebar nav a')];
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        links.forEach((link) => {
          const current = link.hash === `#${entry.target.id}`;
          link.classList.toggle('active', current);
          if (current) link.setAttribute('aria-current', 'location');
          else link.removeAttribute('aria-current');
        });
      }
    }, { rootMargin: '-15% 0px -70% 0px' });
    document.querySelectorAll('main .section').forEach((section) => observer.observe(section));
  }
});
