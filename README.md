# Sentinel · AI Code Auditor

![Banner](docs/portfolio-banner.svg)

[English](README.en.md) · [API](http://127.0.0.1:8103/docs) · [Measured benchmark](docs/benchmark.json) · [Validation](docs/VALIDATION.md)

Plataforma local para revisão de código com análise determinística, AST Python e explicações opcionais por modelo local. Projeto independente de portfólio, desenvolvido com assistência de IA; não representa uma auditoria certificada nem substitui revisão humana.

## O que funciona

- Análise de código enviado pela interface: Python AST, aliases de imports, execução dinâmica, shell, deserialização, tratamento amplo de exceções, funções extensas e módulos grandes.
- Heurísticas de possíveis credenciais e HTML injection em JS/TS. Valores e código-fonte não são retornados nos achados nem persistidos.
- Importação de repositórios públicos pelo GitHub REST, somente leitura, limitada a 50 arquivos suportados / 1 MB. Caminhos e entradas são validados; código desconhecido nunca é executado.
- Consulta **opt-in** ao OSV de pins PyPI (`nome==versão`). Envia somente nomes/versões, retorna IDs de advisories com origem e data. Não resolve transitivas.
- Severidade, índice ponderado de qualidade, recomendações fundamentadas em regras, filtros, histórico SQLite, comparação visual e exportação JSON.
- Explicação determinística gratuita por padrão. Integração real opcional com Ollama, usando somente achados redigidos, sem enviar código-fonte.
- Interface React/TypeScript responsiva, temas claro/escuro e estados de erro/vazio. API FastAPI/OpenAPI.

## Execução reproduzível

Requisitos: Python 3.12, Node 24+ e npm. Nenhum serviço pago.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.lock
cd frontend
npm ci
npm run build
cd ..
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8103
```

Abra **http://127.0.0.1:8103**. O backend serve o build real. Linux: substitua `py -3.12` por `python3.12` e `.venv\Scripts\python` por `.venv/bin/python`. Desenvolvimento: rode `npm run dev` em `frontend` (porta 5103; proxy para 8103).

Docker: `docker compose up --build` usa porta local 8103, volume próprio e usuário sem privilégios. Os arquivos estão fornecidos; container não foi validado neste ambiente, onde Docker não está instalado.

As variáveis de `.env.example` são referências: exporte no shell ou use o Compose; a aplicação não carrega `.env` automaticamente. `API_KEY` habilita chave compartilhada via `X-API-Key`. Sem chave, apenas demonstração em loopback. Não exponha à Internet sem autenticação multiusuário, TLS, quotas e rate limiting. Para Ollama, configure `OLLAMA_MODEL` com modelo já instalado e `OLLAMA_URL` (padrão localhost:11434). Não é baixado nenhum modelo automaticamente.

## Exemplo

Cole `eval(user_input)` como `service.py` e execute a auditoria. Expanda o achado `PY001` para ver localização e recomendação. Para OSV, substitua o editor por `requests==2.19.1` e clique em **Consultar pins no OSV**: os resultados dependem da disponibilidade e do estado atual do serviço externo.

```mermaid
flowchart LR
  UI[React / TypeScript] --> API[FastAPI / limites / API key]
  API --> AST[AST + regex / somente leitura]
  API --> GH[GitHub público / escopo limitado]
  API --> OSV[OSV / consentimento explícito na UI]
  AST --> DB[(SQLite / somente achados)]
  API --> LLM[Ollama opcional / achados sem código]
```

## Qualidade e evidências

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python scripts/benchmark.py
cd frontend
npm run build
npm audit
```

Resultados locais em [test-results.txt](docs/test-results.txt) e [benchmark.json](docs/benchmark.json). O benchmark analisa 100 arquivos sintéticos, 3.000 linhas, em 20 repetições; mede somente AST/regex, sem API/banco/rede. CI executa testes, benchmark, typecheck/build e auditoria npm. Logs estruturados possuem request ID e duração, sem corpo/código/credenciais.

## Decisões e limites conhecidos

SQLite e worker local evitam PostgreSQL/Redis em uma demonstração individual: schema versão 1 inicializado idempotentemente; não há migrations incrementais além dessa versão. Não há RBAC, organizações ou isolamento de múltiplos usuários. Análise AST é Python; JS usa heurística textual, sem AST/dataflow/taint. Score é regra de apresentação, não probabilidade de segurança. Heurísticas têm falsos positivos e negativos. Importação GitHub pode omitir arquivos e sofrer rate limit. Ollama precisa ser configurado e não foi validado com modelo carregado nesta máquina. Não há criação automática de comentários/PRs: o relatório pode ser revisado e usado manualmente; integração de escrita em PR permanece pendente. Não há alegação de backend público hospedado.

Credenciais podem estar em nomes de arquivos/comentários/formatos não detectados; a regra de detecção não equivale a um secret scanner exaustivo. A aplicação não armazena conteúdo bruto, mas o usuário deve fornecer somente material que pode analisar. Arquivos de imagem, vídeo e dados de clientes não são usados.

Código autoral MIT; fontes e dados de demonstração sintéticos. Dependências mantêm suas próprias licenças. Confira [THIRD_PARTY.md](docs/THIRD_PARTY.md). Custo efetivo de serviços contratados: R$ 0.


## Demonstração visual / Visual demonstration

![Recorded local API results, rendered offline](docs/site/demo.gif)

Visualização offline de chamadas reais à API local, não captura de tela nem backend público. / Offline rendering of recorded local API calls, not a frontend screenshot or hosted backend. See [coordinator review](docs/coordinator-review.md).
