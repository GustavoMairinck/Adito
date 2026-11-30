<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./Adito/app/frontend-vue/public/brand/adito-dark.png">
    <img src="./Adito/app/frontend-vue/public/brand/adito-light.png" alt="Logo oficial do Adito" width="100">
  </picture>
  <h1>Adito</h1>
  <p><strong>Assistente de pesquisa e extensão do IFES</strong></p>
  <p>Dados acadêmicos em um só lugar. Respostas em linguagem natural.</p>
  <p>
    <a href="https://github.com/SmartIdea-ifes-serra/Adito/releases/latest"><img alt="Baixar Adito" src="https://img.shields.io/badge/Baixar_Adito-246B45?style=for-the-badge&amp;logo=github&amp;logoColor=white"></a>
  </p>
</div>

---

## Sobre o Adito

> **Adito** — do grego *ádyton*, o recinto interno onde o oráculo falava.

O Adito é um aplicativo desktop com inteligência artificial que reúne informações de pesquisa e extensão do **IFES Campus Serra**. Seu objetivo é tornar os dados acadêmicos mais acessíveis, permitindo que qualquer pessoa com acesso à base institucional consulte informações sem precisar conhecer SQL ou navegar por diferentes sistemas.

<table>
  <tr>
    <td width="33%" align="center"><strong>01 · Consulte</strong><br><sub>Faça perguntas em português.</sub></td>
    <td width="33%" align="center"><strong>02 · Visualize</strong><br><sub>Explore respostas, tabelas e gráficos.</sub></td>
    <td width="33%" align="center"><strong>03 · Organize</strong><br><sub>Reúna resultados no seu painel.</sub></td>
  </tr>
</table>

## Funcionalidades

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>Chat com IA</strong><br><br>
      Faça perguntas em linguagem natural e receba respostas baseadas nos dados acadêmicos, com tabelas e gráficos quando apropriado.
    </td>
    <td width="50%" valign="top">
      <strong>Meu painel</strong> · Personalizado<br><br>
      Salve resultados do chat, como gráficos, tabelas e indicadores, e organize ou redimensione os cartões conforme suas necessidades.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <strong>Explorar dados</strong><br><br>
      Escolha uma tabela acadêmica, pesquise registros, selecione as colunas exibidas, visualize gráficos por agrupamento ou escreva consultas SQL (<code>SELECT</code>) em abas, sem utilizar a IA. As consultas SQL retornam até 1.000 linhas, com visualização em tabela ou gráfico, quando aplicável, e opção de fixar os resultados no Meu painel.
    </td>
    <td valign="top">
      <strong>Relatórios em PDF</strong><br><br>
      Monte relatórios a partir das respostas do chat, organize suas seções e exporte o resultado em PDF.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <strong>Exportação CSV/Excel</strong><br><br>
      Exporte os dados das tabelas e dos gráficos gerados no chat em CSV ou Excel (.xlsx), para utilizar em planilhas e outras análises.
    </td>
    <td valign="top">
      <strong>Histórico de conversas</strong><br><br>
      Retome consultas anteriores e acompanhe suas análises a partir das conversas armazenadas localmente.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <strong>Configurações</strong><br><br>
      Gerencie o aplicativo em quatro abas: Provedor de IA, Contextos de dados, Auditoria SQL e Sistema. Configure o provedor e o modelo de IA, gerencie a chave de API quando necessária, acompanhe a auditoria SQL e consulte o estado do sistema e suas atualizações.
    </td>
    <td valign="top">
      <strong>Atualizações</strong><br><br>
      Receba avisos sobre novas versões do aplicativo e da base acadêmica, sem precisar acompanhar as releases manualmente.
    </td>
  </tr>
</table>

> As funcionalidades acima refletem a branch `development`. A versão disponível na página de releases pode não incluir todos os recursos mais recentes.

## Download e instalação

**[Acessar a versão mais recente do Adito](https://github.com/SmartIdea-ifes-serra/Adito/releases/latest)**

Na página da release, localize a seção **Assets** e baixe o arquivo correspondente ao seu sistema operacional.

| Sistema operacional | Arquivo | Instalação |
| :--- | :--- | :--- |
| Windows (64 bits) | `*-setup.exe` | Instalador recomendado para uso pessoal. |
| Windows (64 bits) | `*.msi` | Instalador alternativo. |
| Linux (64 bits) | `*.AppImage` | Executável que não exige instalação convencional. |
| Debian / Ubuntu (64 bits) | `*.deb` | Pacote para instalação no sistema. |

Não é necessário instalar Python, Node.js ou Rust para utilizar o aplicativo distribuído nas releases. Os arquivos `.sig`, `latest.json` e os pacotes **Source code** não são instaladores.

### Windows

1. Baixe o arquivo `*-setup.exe`.
2. Abra o instalador e siga as instruções exibidas.
3. Ao finalizar, abra o Adito pelo menu Iniciar.

### Linux

**AppImage:** baixe o arquivo `.AppImage`, abra suas propriedades, permita a execução como programa e execute-o.

**DEB:** em distribuições compatíveis, como Ubuntu e Debian, abra o arquivo `.deb` com o instalador de pacotes do sistema. Também é possível instalá-lo pelo terminal. Substitua `<versão>` pela versão do arquivo baixado e execute o comando na pasta onde ele foi salvo:

```bash
sudo apt install "./Adito_<versão>_amd64.deb"
```

> Atualmente, os instaladores publicados são destinados a Windows e Linux de 64 bits. Não há instalador oficial para macOS na release disponível.

### Primeiro acesso

1. Abra o Adito e informe a **chave institucional dos dados** fornecida pela equipe responsável. Selecione **Baixar os dados** e aguarde a conclusão.
2. Para utilizar o chat, abra **Configurações** (aba **Provedor de IA**, nas versões com a nova organização), selecione um provedor disponível na sua versão, escolha o modelo e informe a chave de API, quando exigida. Teste e salve a configuração.
3. Acesse o chat ou explore os dados disponíveis no aplicativo.

**Provedores de IA suportados:** Gemini, OpenAI, OpenRouter, Mistral AI, Z.AI (GLM), Together AI, Fireworks AI e Ollama. O catálogo corresponde à implementação da branch `development`; versões anteriores podem oferecer menos opções.

O **Ollama** permite executar modelos de IA localmente, sem chave de API quando configurado em um servidor local. Para utilizá-lo, é necessário ter o Ollama instalado e o modelo desejado disponível no computador.

> [!IMPORTANT]
> A chave institucional da base de dados e a chave de API da IA (quando exigida pelo provedor) são diferentes. O instalador é público, mas a base acadêmica é distribuída separadamente e protegida por criptografia. Solicite a chave dos dados à equipe responsável por um canal autorizado.

### Atualizações

O aplicativo verifica novas versões do programa e da base de dados. Por padrão, um aviso é exibido na barra lateral quando há uma atualização disponível.

Na organização atual da `development`, é possível habilitar a opção **Atualização automática (app e dados)** em **Configurações → Sistema**. A opção é desativada por padrão (opt-in). Quando ativada, o aplicativo pode baixar atualizações em segundo plano, aguardar a conclusão de consultas no chat e avisar antes de reiniciar, com a opção de adiar. A base acadêmica também pode ser atualizada automaticamente quando não for necessária uma nova chave institucional.

Para os pacotes `.deb` e `.msi`, quando o atualizador não oferecer suporte ao formato instalado, baixe e instale a nova versão pela [página de releases](https://github.com/SmartIdea-ifes-serra/Adito/releases/latest).

## Fontes de dados

Os dados são extraídos pelo ETL do próprio Adito ([`Adito/etl`](Adito/etl/)) a partir de quatro fontes acadêmicas. O processo de extração, transformação e carga integra os registros em uma base SQLite.

### Fontes originais dos dados

| Fonte | Informações disponíveis na base |
| :--- | :--- |
| [SRC — Consulta de ações de extensão](https://src.ifes.edu.br/src/public/consulta-acao.xhtml) | Ações de extensão, atividades e registros de participação. |
| [SigPesq](https://sigpesq.ifes.edu.br/) | Projetos de pesquisa, grupos, orientações e registros relacionados a bolsas. |
| [Plataforma Lattes](https://lattes.cnpq.br/) | Informações acadêmicas selecionadas e produção científica. |
| [CNPq — Diretório dos Grupos de Pesquisa (DGP)](https://lattes.cnpq.br/web/dgp) | Grupos de pesquisa, membros e vínculos registrados. |

O ETL também realiza cruzamentos entre as fontes para relacionar registros acadêmicos e apoiar análises integradas. As consultas analíticas utilizam seis visões de dados no SQLite, dedicadas a ações e participações em extensão, projetos de pesquisa, orientações e bolsas, produção científica e grupos de pesquisa.

## Tecnologias utilizadas

<p align="center">
  <a href="https://vuejs.org/"><img alt="Vue.js" src="https://img.shields.io/badge/Vue.js-35495E?style=flat-square&amp;logo=vuedotjs&amp;logoColor=4FC08D"></a>
  <a href="https://www.typescriptlang.org/"><img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&amp;logo=typescript&amp;logoColor=white"></a>
  <a href="https://tauri.app/"><img alt="Tauri" src="https://img.shields.io/badge/Tauri-24C8DB?style=flat-square&amp;logo=tauri&amp;logoColor=black"></a>
  <a href="https://www.rust-lang.org/"><img alt="Rust" src="https://img.shields.io/badge/Rust-333333?style=flat-square&amp;logo=rust&amp;logoColor=white"></a>
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white"></a>
  <a href="https://www.sqlite.org/"><img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&amp;logo=sqlite&amp;logoColor=white"></a>
</p>

| Camada | Tecnologias |
| :--- | :--- |
| Interface | [Vue 3](https://vuejs.org/), [TypeScript](https://www.typescriptlang.org/), [Vite](https://vite.dev/) e [Tailwind CSS](https://tailwindcss.com/) |
| Aplicação desktop | [Tauri](https://tauri.app/) e [Rust](https://www.rust-lang.org/) |
| Núcleo de IA | [Python](https://www.python.org/) e [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) |
| Dados e ETL | [Python](https://www.python.org/) e [SQLite](https://www.sqlite.org/) |
| Testes | [Pytest](https://docs.pytest.org/), [unittest](https://docs.python.org/3/library/unittest.html), [Vitest](https://vitest.dev/) e [Playwright](https://playwright.dev/) |
| Distribuição e automação | [PyInstaller](https://pyinstaller.org/), [Make](https://www.gnu.org/software/make/) e [GitHub Actions](https://docs.github.com/actions) |

## Arquitetura

O funcionamento do Adito é dividido em dois fluxos independentes: a utilização do aplicativo no computador do usuário e a preparação e publicação da base acadêmica pela equipe de dados.

### Aplicação desktop — computador do usuário

```text
Usuário
   ↕
Interface Vue / TypeScript
   ↕
Tauri / Rust
   ↕  STDIO
Núcleo Python / LangGraph
   ├──→ dados.db (somente leitura)
   ├──↔ app.db (histórico, painéis e vetores locais complementares)
   ├──→ Modelo local de embeddings (busca semântica)
   └──↔ Provedor de IA (chat)
```

A interface desktop se comunica com o núcleo Python por meio do Tauri, utilizando STDIO (entrada e saída padrão), sem depender de um servidor HTTP local. O núcleo consulta a base acadêmica (`dados.db`) em modo somente leitura e utiliza o `app.db` para armazenar informações da aplicação, como histórico de conversas e painéis personalizados. A busca semântica usa um modelo de embeddings local, sem consumir a API do provedor de IA para gerar vetores. Quando a base e o modelo são compatíveis, o núcleo pode complementar os vetores na máquina do usuário e guardar apenas os novos vetores no `app.db`.

### Preparação e distribuição da base — equipe de dados

```text
SRC · SigPesq · CNPq/DGP · Lattes
   ↓
adito-etl: extração e transformação (brutos/)
   ↓
Cruzamento de pessoas por nome (trabalho/pessoas.json)
   ↓
popular_banco.py: geração do dados.db
   ↓
Tabelas relacionais e 6 views analíticas
   ↓
publicar_dados.sh: prepara uma cópia do dados.db
   ↓
gerar_embeddings_dados.py: gera vetores locais de busca
na cópia do banco, sem API
   ↓
Criptografia AES-256-GCM e geração do manifest.json
   ↓
GitHub Releases: release dados
   ├── Base cifrada + manifest.json
   └── modelo.json + modelo-<chave>-<sha12>.tar.gz
       (modelo local, sem criptografia; publicado quando muda)
   ↓
Aplicativo: baixa e verifica os arquivos por SHA-256,
decifra a base com a chave institucional e carrega o modelo local
```

A equipe de dados executa `make etl` para extrair, transformar, cruzar e carregar as informações no SQLite. O script de carga popula as tabelas relacionais conforme os registros disponíveis; a quantidade de tabelas com dados pode variar entre cargas. As seis views analíticas organizam as consultas.

Com `make publicar-dados`, o script `publicar_dados.sh` prepara uma cópia do banco e executa `gerar_embeddings_dados.py` para gerar os vetores de busca semântica com o modelo local, sem chamadas à API de IA. Em seguida, cifra a cópia com AES-256-GCM e gera o `manifest.json`. O banco original não é alterado.

A [release de dados](https://github.com/SmartIdea-ifes-serra/Adito/releases/tag/dados) recebe o pacote cifrado e seu manifesto, além do modelo local de embeddings (`modelo.json` e `modelo-<chave>-<sha12>.tar.gz`), publicado sem criptografia quando a chave do modelo muda.

Conforme o [ADR-0007](Docs/ADR/ADR-0007-distribuicao-criptografada-dados-db.md) e o [ADR-0009](Docs/ADR/ADR-0009-embeddings-locais-no-dados-db.md), o instalador não inclui a base acadêmica nem o modelo local. O aplicativo baixa os arquivos necessários, confere sua integridade por SHA-256, decifra a base com a chave institucional e utiliza o modelo local para a busca semântica.

**O usuário final não precisa executar o ETL, montar o banco ou publicar os dados.** Esses procedimentos são de responsabilidade da equipe de dados.

## Desenvolvimento

Os comandos abaixo devem ser executados na raiz do repositório, em um ambiente compatível com o Makefile (Linux ou WSL, por exemplo). Consulte os [pré-requisitos da aplicação desktop](Adito/app/README.md) e a [configuração do ETL](Adito/etl/README.md) antes de começar.

| Comando | Finalidade |
| :--- | :--- |
| `make setup` | Configura os ambientes virtuais Python e instala as dependências do aplicativo, frontend e ETL. |
| `make dev` | Reconstrói a base a partir dos dados brutos existentes e inicia o aplicativo desktop. |
| `make desktop` | Inicia o aplicativo desktop utilizando a base existente. |
| `make db` | Reconstrói o `dados.db` e as seis views analíticas a partir dos dados brutos do ETL. |
| `make etl` | Executa o ciclo completo de extração, cruzamento e carga; exige as credenciais das fontes autenticadas. |

Após `make setup`, se os dados brutos já estiverem disponíveis, execute `make dev`. Caso contrário, obtenha os dados com a equipe ou, se tiver as credenciais autorizadas, configure e execute `make etl` antes de iniciar o aplicativo.

Use `make help` para consultar todos os comandos disponíveis.

## Testes

```bash
make test
```

O `make test` executa sequencialmente as quatro suítes rápidas/offline abaixo, que também podem ser executadas separadamente:

| Comando | Finalidade |
| :--- | :--- |
| `make test-etl` | Testes automatizados do ETL (Pytest). |
| `make test-core` | Testes unitários e de regressão do núcleo Python. |
| `make test-mcp` | Testes de contrato e integração STDIO/MCP. |
| `make test-front` | Testes unitários do frontend Vue (Vitest). |

Outras verificações, não incluídas em `make test`:

| Comando | Finalidade |
| :--- | :--- |
| `make test-e2e` | Testes de interface com Playwright e IPC simulado. |
| `make test-e2e-live` | Testes de integração com o núcleo Python e a base local. |
| `make test-tauri` | Testes da camada Rust/Tauri. |
| `make test-perf` | Avaliação de desempenho do núcleo local. |
| `make test-eval` | Avaliação de acurácia das respostas da IA. |

Os testes E2E exigem o Chromium do Playwright. A avaliação de acurácia com LLM Judge requer configuração da API do Gemini. Consulte `make help` e a documentação técnica para opções e requisitos adicionais.

## Documentação

| Documento | Descrição |
| :--- | :--- |
| [Aplicação desktop](Adito/app/README.md) | Ambiente, execução e estrutura do aplicativo. |
| [ETL](Adito/etl/README.md) | Extração e integração das fontes acadêmicas. |
| [Distribuição e atualizações](Adito/docs/DISTRIBUICAO.md) | Empacotamento, instaladores e distribuição da base. |
| [Documentação técnica](Adito/docs/) | Requisitos, especificações e decisões do projeto. |
| [Arquitetura local](Adito/docs/NUCLEO_LOCAL_SEM_HTTP.md) | Comunicação entre o desktop e o núcleo Python. |
| [Decisões arquiteturais (ADRs)](Docs/ADR/) | Registro das decisões de arquitetura. |
| [Modelos de classes](Docs/ModelosClasses/) | Modelagem das informações acadêmicas. |
| [Identidade visual](Adito/docs/design/Identidade-visual-Adito.md) | Diretrizes visuais da aplicação. |

<div align="center">
  <p>Desenvolvido no <strong>IFES — Campus Serra</strong>.</p>
  <a href="https://serra.ifes.edu.br/">IFES Campus Serra</a> · <a href="https://github.com/SmartIdea-ifes-serra">SmartIdea</a> · <a href="https://github.com/ifesserra-lab">IFES Serra Lab</a>
</div>
