# Guia do Adito

Site estático em HTML, CSS e JavaScript. Não requer build nem dependências de frontend. A logo e as fontes IBM Plex (com as respectivas licenças OFL) ficam em `assets/`.

## Rodar localmente

Na raiz do repositório, execute:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory guia
```

Abra http://localhost:8000 no navegador. Encerre com Ctrl+C.

## Publicar no GitHub Pages

Após alinhamento com a equipe e autorização da publicação, configure Settings → Pages → Build and deployment → Source → GitHub Actions no repositório oficial. O workflow deve empacotar somente `guia/` com `actions/upload-pages-artifact` e publicar com `actions/deploy-pages`, usando a branch de publicação aprovada pela equipe. Não use a `development` ou a branch do PR como origem pública sem esse alinhamento. A opção de publicação direta por branch aceita apenas a raiz ou `/docs`, não `guia/`.

Antes de publicar, confirme o endereço final, a inclusão do vídeo tutorial oficial (incorporado ou linkado) e a autorização para divulgar resultados da base. Não publique banco de dados, chaves, arquivos internos ou resultados de consultas sem autorização. O guia não exibe contagens ou valores da carga auditada; se a equipe autorizar sua inclusão, registre também a data/versão real da carga usada, e não a data do commit.

## Verificação

Confira a navegação, os temas claro/escuro, os links, a instalação e o primeiro acesso. Teste a busca por `extensao`, `bolsas` e `copiar` (este último deve retornar zero perguntas), combine busca e categoria e clique duas vezes seguidas no botão Copiar. Confira também o layout em telas pequenas e a ausência de requisições externas de fontes.

Com Node.js instalado, execute os testes de regressão (sem dependências adicionais):

```bash
node guia/tests/script.test.cjs
```
