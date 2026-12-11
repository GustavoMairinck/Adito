const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
function element(init={}) {return {hidden:false,dataset:{},classList:{toggle(){}},setAttribute(){},removeAttribute(a){delete this[a]},addEventListener(name,fn){this[name]=fn},...init}}
const q = (category,label,text) => { const button=element({textContent:'Copiar'});return element({dataset:{category},textContent:label+' '+text+' Copiar',querySelector(s){return s==='.copy'?button: {textContent:s==='small'?label:text}}})};
const questions=[q('extensao','Extensão','Projetos registrados'),q('pesquisa','Pesquisa','Bolsas e projetos')];
const filters=['todos','extensao','pesquisa'].map(filter=>element({dataset:{filter}}));
const links=['_x64-setup.exe','_aarch64.dmg','_amd64.AppImage'].map(sufixo=>element({dataset:{sufixo},href:'releases/latest',target:'_blank'}));const versao=element();
const release={tag_name:'v1.0.0',assets:['Adito_1.0.0_x64-setup.exe.sig','Adito_1.0.0_x64-setup.exe','Adito_1.0.0_aarch64.dmg','Adito_1.0.0_amd64.AppImage.sig','Adito_1.0.0_amd64.AppImage'].map(name=>({name,browser_download_url:'dl/'+name}))};
const search=element({value:''}),feedback=element(),empty=element(),root=element(),toggle=element(),themeColor=element();
let clock=0, seq=0;const timers=new Map();let writes=[];let pending=[];let defer=false;
const c={document:{documentElement:root,querySelector(s){return {'.theme-toggle':toggle,'meta[name="theme-color"]':themeColor,'#search':search,'#feedback':feedback,'#empty':empty,'#versao':versao}[s]},querySelectorAll(s){return {'.filter':filters,'.question':questions,'[data-sufixo]':links}[s]||[]},addEventListener(s,fn){fn()}},window:{matchMedia(){return element({matches:false})},fetch(){return Promise.resolve({ok:true,json:()=>release})},isSecureContext:true},localStorage:{getItem(){return null},setItem(){}},navigator:{clipboard:{writeText(t){writes.push(t);return defer?new Promise((res,rej)=>pending.push({res,rej})):Promise.resolve()}}},setTimeout(fn,ms){timers.set(++seq,{fn,at:clock+ms});return seq},clearTimeout(id){timers.delete(id)}};
const advance=(ms)=>{clock+=ms;for(const [id,t] of [...timers])if(t.at<=clock){timers.delete(id);t.fn()}};
vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname, '..', 'script.js'), 'utf8'),c);
(async()=>{
await new Promise(r=>setImmediate(r));assert.equal(versao.textContent,'· v1.0.0');assert.deepEqual(links.map(l=>l.href),['dl/Adito_1.0.0_x64-setup.exe','dl/Adito_1.0.0_aarch64.dmg','dl/Adito_1.0.0_amd64.AppImage']);assert(links.every(l=>l.target===undefined));
search.value='copiar';search.input();assert(questions.every(x=>x.hidden));assert(!empty.hidden);
search.value='extensao';search.input();assert(!questions[0].hidden&&questions[1].hidden);
search.value='projetos';search.input();filters[2].click();assert(questions[0].hidden&&!questions[1].hidden);
const b=questions[0].querySelector('.copy');await b.click();assert.equal(b.textContent,'Copiado!');advance(800);await b.click();advance(900);assert.equal(b.textContent,'Copiado!');advance(800);assert.equal(b.textContent,'Copiar');
const b2=questions[1].querySelector('.copy');await b.click();advance(500);await b2.click();advance(1200);assert.equal(b.textContent,'Copiar');assert.equal(b2.textContent,'Copiado!');advance(500);assert.equal(b2.textContent,'Copiar');
defer=true;const first=b.click();const second=b.click();pending[1].res();await second;pending[0].rej(Error('late error'));await first;assert.equal(b.textContent,'Copiado!');advance(1700);assert.equal(b.textContent,'Copiar');
// Fallback: resposta sem assets (ou API fora) mantém os botões na página da release, em nova aba.
for (const res of [{ok:true,json:()=>({message:'API rate limit exceeded'})},{ok:false}]){const l=element({dataset:{sufixo:'_aarch64.dmg'},href:'releases/latest',target:'_blank'});const v=element({textContent:''});vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname,'..','script.js'),'utf8'),{...c,document:{...c.document,querySelector(s){return s==='#versao'?v:c.document.querySelector(s)},querySelectorAll(s){return s==='[data-sufixo]'?[l]:[]},addEventListener(s,fn){fn()}},window:{...c.window,fetch:()=>Promise.resolve(res)}});await new Promise(r=>setImmediate(r));assert.equal(l.href,'releases/latest');assert.equal(l.target,'_blank');assert.equal(v.textContent,'');}
console.log('OK: links da última release, fallback da API, busca, acentos, filtro combinado, timer de cliques repetidos, botões independentes e resultado assíncrono atrasado');
})().catch(e=>{console.error(e);process.exitCode=1});
