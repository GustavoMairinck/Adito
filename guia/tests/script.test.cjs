const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function element(init = {}) {
  const attrs = { ...(init.attrs || {}) };
  const classes = new Set();
  const el = {
    hidden: false,
    dataset: {},
    textContent: '',
    classes,
    classList: {
      toggle(name, force) {
        const add = force === undefined ? !classes.has(name) : Boolean(force);
        if (add) classes.add(name);
        else classes.delete(name);
      },
      contains(name) {
        return classes.has(name);
      },
    },
    setAttribute(k, v) {
      attrs[k] = v;
    },
    getAttribute(k) {
      return attrs[k];
    },
    removeAttribute(a) {
      delete this[a];
      delete attrs[a];
    },
    addEventListener(name, fn) {
      this[name] = fn;
    },
    querySelector() {
      return null;
    },
    ...init,
    attrs,
  };
  return el;
}

const scriptPath = path.join(__dirname, '..', 'script.js');
const scriptSource = fs.readFileSync(scriptPath, 'utf8');

const q = (category, label, text) => {
  const button = element({ textContent: 'Copiar' });
  return element({
    dataset: { category },
    querySelector(s) {
      return s === '.copy' ? button : { textContent: s === 'small' ? label : text };
    },
  });
};

const questions = [
  q('extensao', 'Extensão', 'Projetos registrados'),
  q('pesquisa', 'Pesquisa', 'Bolsas e projetos'),
];
const filters = ['todos', 'extensao', 'pesquisa'].map((filter) => element({ dataset: { filter } }));
const osTabs = ['win', 'mac', 'lin'].map((os) => element({ dataset: { os } }));
const osPanels = ['win', 'mac', 'lin'].map((panel) => element({ dataset: { panel }, hidden: panel !== 'win' }));
const links = [
  '_x64-setup.exe',
  '_x64_en-US.msi',
  '_aarch64.dmg',
  '_amd64.AppImage',
  '_amd64.deb',
].map((sufixo) => element({ dataset: { sufixo }, href: 'releases/latest', target: '_blank' }));
const versao = element();
const versaoCallout = element({ textContent: 'v1.0.0' });
const copyEmail = element({ textContent: 'Copiar e-mail', dataset: { copyText: 'smartideaifes@gmail.com' } });
const backToTop = element({ hidden: true });
const toggleLabel = element({ textContent: 'Modo escuro' });
const toggle = element({
  hidden: true,
  querySelector(s) {
    return s === '.theme-label' ? toggleLabel : null;
  },
});
const feedback = element();
const root = element();
const themeColor = element();
const brandImg = element({ tagName: 'IMG', attrs: { src: 'assets/adito-light.png' } });

const release = {
  tag_name: 'v1.0.0',
  assets: [
    'Adito_1.0.0_x64-setup.exe.sig',
    'Adito_1.0.0_x64-setup.exe',
    'Adito_1.0.0_x64_en-US.msi.sig',
    'Adito_1.0.0_x64_en-US.msi',
    'Adito_1.0.0_aarch64.dmg',
    'Adito_1.0.0_amd64.AppImage.sig',
    'Adito_1.0.0_amd64.AppImage',
    'Adito_1.0.0_amd64.deb.sig',
    'Adito_1.0.0_amd64.deb',
  ].map((name) => ({ name, browser_download_url: 'dl/' + name })),
};

let clock = 0;
let seq = 0;
const timers = new Map();
const writes = [];
const pending = [];
let defer = false;
const storage = new Map();
let scrolledTo = null;
let reducedMotion = false;
const winListeners = {};

const winObj = {
  scrollY: 0,
  matchMedia(query) {
    if (query === '(prefers-reduced-motion: reduce)') {
      return element({ matches: reducedMotion });
    }
    // Mesmo que o SO esteja em modo escuro, a primeira abertura do guia deve ser clara.
    return element({ matches: true });
  },
  fetch() {
    return Promise.resolve({ ok: true, json: () => release });
  },
  isSecureContext: true,
  addEventListener(name, fn) {
    winListeners[name] = fn;
  },
  scrollTo(opts) {
    scrolledTo = opts;
  },
};

const ctx = {
  document: {
    documentElement: root,
    querySelector(s) {
      return {
        '.theme-toggle': toggle,
        'meta[name="theme-color"]': themeColor,
        '#feedback': feedback,
        '#versao': versao,
        '#versao-callout': versaoCallout,
        '#copy-email': copyEmail,
        '#back-to-top': backToTop,
      }[s];
    },
    querySelectorAll(s) {
      return (
        {
          '[data-theme-brand]': [brandImg],
          '.filter': filters,
          '.question': questions,
          '.os-tab': osTabs,
          '.os-panel': osPanels,
          '[data-sufixo]': links,
        }[s] || []
      );
    },
    addEventListener(_s, fn) {
      fn();
    },
  },
  window: winObj,
  localStorage: {
    getItem(k) {
      return storage.has(k) ? storage.get(k) : null;
    },
    setItem(k, v) {
      storage.set(k, v);
    },
  },
  navigator: {
    clipboard: {
      writeText(t) {
        writes.push(t);
        return defer ? new Promise((res, rej) => pending.push({ res, rej })) : Promise.resolve();
      },
    },
  },
  setTimeout(fn, ms) {
    timers.set(++seq, { fn, at: clock + ms });
    return seq;
  },
  clearTimeout(id) {
    timers.delete(id);
  },
};

const advance = (ms) => {
  clock += ms;
  for (const [id, t] of [...timers]) {
    if (t.at <= clock) {
      timers.delete(id);
      t.fn();
    }
  }
};

vm.runInNewContext(scriptSource, ctx);

(async () => {
  // 1. Tema padrão claro na primeira abertura + alternância e rótulo oposto
  assert.equal(root.dataset.theme, 'light');
  assert.equal(toggle.hidden, false);
  assert.equal(toggleLabel.textContent, 'Modo escuro');
  assert.equal(brandImg.getAttribute('src'), 'assets/adito-light.png');

  toggle.click();
  assert.equal(root.dataset.theme, 'dark');
  assert.equal(toggleLabel.textContent, 'Modo claro');
  assert.equal(brandImg.getAttribute('src'), 'assets/adito-dark.png');
  assert.equal(storage.get('adito-guia-tema'), 'dark');

  toggle.click();
  assert.equal(root.dataset.theme, 'light');
  assert.equal(toggleLabel.textContent, 'Modo escuro');

  // 2. Links de download direto dos 5 instaladores + versão
  await new Promise((r) => setImmediate(r));
  assert.equal(versao.textContent, '· v1.0.0');
  assert.equal(versaoCallout.textContent, 'v1.0.0');
  assert.deepEqual(
    links.map((l) => l.href),
    [
      'dl/Adito_1.0.0_x64-setup.exe',
      'dl/Adito_1.0.0_x64_en-US.msi',
      'dl/Adito_1.0.0_aarch64.dmg',
      'dl/Adito_1.0.0_amd64.AppImage',
      'dl/Adito_1.0.0_amd64.deb',
    ]
  );
  assert(links.every((l) => l.target === undefined));

  // 3. Abas de instalação por sistema operacional
  osTabs[1].click();
  assert(osPanels[0].hidden && !osPanels[1].hidden && osPanels[2].hidden);
  assert.equal(osTabs[1].attrs['aria-selected'], 'true');
  osTabs[2].click();
  assert(osPanels[0].hidden && osPanels[1].hidden && !osPanels[2].hidden);

  // 4. Filtros por categoria das perguntas
  filters[2].click();
  assert(questions[0].hidden && !questions[1].hidden);
  filters[0].click();
  assert(!questions[0].hidden && !questions[1].hidden);

  // 5. Botões de copiar (cliques repetidos, independentes, assíncrono atrasado e e-mail)
  const b = questions[0].querySelector('.copy');
  await b.click();
  assert.equal(b.textContent, 'Copiado!');
  advance(800);
  await b.click();
  advance(900);
  assert.equal(b.textContent, 'Copiado!');
  advance(800);
  assert.equal(b.textContent, 'Copiar');

  const b2 = questions[1].querySelector('.copy');
  await b.click();
  advance(500);
  await b2.click();
  advance(1200);
  assert.equal(b.textContent, 'Copiar');
  assert.equal(b2.textContent, 'Copiado!');
  advance(500);
  assert.equal(b2.textContent, 'Copiar');

  defer = true;
  const first = b.click();
  const second = b.click();
  pending[1].res();
  await second;
  pending[0].rej(Error('late error'));
  await first;
  assert.equal(b.textContent, 'Copiado!');
  advance(1700);
  assert.equal(b.textContent, 'Copiar');
  defer = false;

  await copyEmail.click();
  assert.equal(copyEmail.textContent, 'Copiado!');
  assert.equal(writes[writes.length - 1], 'smartideaifes@gmail.com');
  advance(1700);
  assert.equal(copyEmail.textContent, 'Copiar e-mail');

  // 6. Botão flutuante voltar ao topo (respeitando prefers-reduced-motion)
  assert.equal(backToTop.hidden, false);
  assert.equal(backToTop.classList.contains('visible'), false);
  winObj.scrollY = 400;
  winListeners.scroll();
  assert.equal(backToTop.classList.contains('visible'), true);
  backToTop.click();
  assert.equal(scrolledTo.top, 0);
  assert.equal(scrolledTo.behavior, 'smooth');
  reducedMotion = true;
  backToTop.click();
  assert.equal(scrolledTo.top, 0);
  assert.equal(scrolledTo.behavior, 'auto');
  reducedMotion = false;

  // 7. Fallback: resposta sem assets ou API indisponível mantém os botões na página da release
  for (const res of [{ ok: true, json: () => ({ message: 'API rate limit exceeded' }) }, { ok: false }]) {
    const l = element({ dataset: { sufixo: '_aarch64.dmg' }, href: 'releases/latest', target: '_blank' });
    const v = element({ textContent: '' });
    vm.runInNewContext(scriptSource, {
      ...ctx,
      document: {
        ...ctx.document,
        querySelector(s) {
          return s === '#versao' ? v : ctx.document.querySelector(s);
        },
        querySelectorAll(s) {
          return s === '[data-sufixo]' ? [l] : [];
        },
        addEventListener(_s, fn) {
          fn();
        },
      },
      window: { ...winObj, fetch: () => Promise.resolve(res) },
    });
    await new Promise((r) => setImmediate(r));
    assert.equal(l.href, 'releases/latest');
    assert.equal(l.target, '_blank');
    assert.equal(v.textContent, '');
  }

  console.log(
    'OK: tema claro padrão, rótulo do tema, links da última release, fallback da API, abas de instalação, filtros, cópia de perguntas/e-mail e botão voltar ao topo'
  );
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
