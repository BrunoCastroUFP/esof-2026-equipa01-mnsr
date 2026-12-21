# App MNSR DIGITAL - ESOF 2026

[![CI](https://github.com/BrunoCastroUFP/esof-2026-equipa01-mnsr/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BrunoCastroUFP/esof-2026-equipa01-mnsr/actions/workflows/ci.yml)

## Autores - Grupo 01:  
- Bruno Castro 2024118435
- Filipe Silva 2024118471
- Rayssa Santos 2024118083
- Tiago Chousal 2024116801

## Visão do Produto
- **PARA** os jovens, famílias e turistas culturais que visitam a cidade do Porto,
- **QUE** procuram uma experiência museológica dinâmica, personalizada e interativa,
- **A APP MNSR DIGITAL** é uma aplicação móvel inteligente e gamificada,
- **QUE** oferece roteiros personalizados pelo tempo disponível, caça ao tesouro por QR Code e um guia conversacional de IA para responder a dúvidas sobre as obras,
- **AO CONTRÁRIO DOS** guias áudio estáticos e brochuras em papel tradicionais,
- **O NOSSO PRODUTO** aumenta o envolvimento do visitante, promove o regresso do público local e permite gerir eficientemente o fluxo nas salas do museu.

## Tabela de EPICs
| ID EPIC / Issues | Área Funcional | Descrição da EPIC | 
| --- | --- | --- | 
| **EPIC-01** | Roteiros Inteligentes | Gestão e geração de percursos temáticos personalizados em função do tempo e perfil do visitante | 
| **EPIC-02** | Gamificação & QR Codes | Sistema de caça ao tesouro com leitura de QR Codes e atribuição de recompensas virtuais | 
| **EPIC-03** | Assistente IA / RAG | Guia conversacional inteligente para esclarecimento de dúvidas sobre obras do acervo em linguagem natural |
| **EPIC-04** | Afluência em Tempo Real | Indicador de ocupação das salas e sugestões de salas alternativas e de eventos próximos |

## Instruções de instalação e requisitos do sistema
### Requisitos
- Git(2.x ou superior)
- Python 3.14

### Instalar
No Windows, na pasta do repositório:
```bash
# Windows (PowerShell)
git clone https://github.com/BrunoCastroUFP/esof-2026-equipa01-mnsr.git
cd esof-2026-equipa01-mnsr
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```
No linux ou macOS
```bash
git clone https://github.com/BrunoCastroUFP/esof-2026-equipa01-mnsr.git
cd esof-2026-equipa01-mnsr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Correr os testes e o linter
Os mesmos comandos que o CI corre em cada push e PR (`.github/workflows/ci.yml`):

### Windows (PowerShell)
```powershell
# Todos os testes (unit, integration e e2e); -v mostra o nome de cada teste
.venv\Scripts\python -m pytest -v

# Testes com cobertura num só comando: falha se a cobertura do src/ for menor do que 80 %
.venv\Scripts\python -m pytest --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=80

# Linter: usa as regras e o limite (nota mínima 8) do pyproject.toml, tal como o CI
.venv\Scripts\python -m pylint src/

# Procura vulnerabilidades conhecidas nas dependências do requirements.txt
.venv\Scripts\pip-audit -r requirements.txt
```

### Linux / macOS (bash)
```bash
# Testes com cobertura num só comando (mínimo 80 %)
pytest --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=80

# Linter e auditoria de dependências
pylint src/
pip-audit -r requirements.txt
```

Usar sempre `python -m pytest -v` e não só `pytest`: no Windows 11, o Smart App Control pode bloquear o `pytest.exe` do venv, por não ter assinatura digital. Não desligar o Smart App Control por causa disto.

### Variáveis de ambiente

**Nenhuma variável de ambiente é obrigatória** para correr a API ou os testes. A aplicação **não lê o ficheiro `.env` sozinha** — caso precises de alterar algum valor, tens de o definir no terminal antes de arrancar o servidor. O ficheiro `.env.example` na raiz serve apenas como referência dos nomes das variáveis.

| Variável | Para que serve | Valor por omissão |
| :--- | :--- | :--- |
| `APP_ENV` | Define o ambiente de execução (`development` / `production`), influenciando o formato dos logs. | `development` |
| `LLM_API_KEY` | Chave de autenticação para serviços externos de LLM (opcional). | `None` (não definida) |
| `LLM_LOCAL_URL` | Endereço base de um servidor local de inferência LLM (opcional). | `http://localhost:8080` |

Para definir uma variável no terminal antes de arrancar a API:

* **Windows (PowerShell):**
  ```bash
  $env:APP_ENV="production"
  ```
* **Linux/ macOS:**
  ```bash
  export APP_ENV=production
  ```
## Guia de utilização

### Correr a API

**Windows (PowerShell):**
```bash
# Cria a base de dados mnsr.sqlite3 e guarda nela as obras de data/acervo.json.
# Só é preciso da primeira vez, ou quando o acervo.json mudar; pode correr-se outra vez sem criar obras duplicadas.
.venv\Scripts\python -m scripts.carregar_acervo

# Cria as tabelas da caça ao tesouro e guarda os QR Codes de data/desafio_qr.json.
# Pode correr-se outra vez sem duplicar nada nem apagar as descobertas.
.venv\Scripts\python -m scripts.carregar_desafio

# Arranca a API em [http://127.0.0.1:8000](http://127.0.0.1:8000) com o uvicorn. "src.main:app" é o objeto app do ficheiro src/main.py.
# --reload reinicia o servidor sozinho sempre que um ficheiro .py muda (só para desenvolvimento). Para parar: Ctrl+C.
.venv\Scripts\python -m uvicorn src.main:app --reload --port 8000
```
**Linux/ macOS:**
```bash
# Cria a base de dados mnsr.sqlite3 e guarda nela as obras de data/acervo.json.
# Só é preciso da primeira vez, ou quando o acervo.json mudar; pode correr-se outra vez sem criar obras duplicadas.
python -m scripts.carregar_acervo

# Cria as tabelas da caça ao tesouro e guarda os QR Codes de data/desafio_qr.json.
# Pode correr-se outra vez sem duplicar nada nem apagar as descobertas.
python -m scripts.carregar_desafio

# Arranca a API em http://127.0.0.1:8000 com o uvicorn. "src.main:app" é o objeto app do ficheiro src/main.py.
# --reload reinicia o servidor sozinho sempre que um ficheiro .py muda (só para desenvolvimento). Para parar: Ctrl+C.
uvicorn src.main:app --reload --port 8000

```
Depois, abrir no browser:
- http://127.0.0.1:8000/api/obras: lista das obras de exemplo
- http://127.0.0.1:8000/docs: documentação interativa da API (Swagger)

## Exemplo1: Gerar roteiro (`POST /api/roteiros`)
### Pedido
```json
{
  "tempo":30
}
```
### Resposta (200 OK)
```json
{
  "tempo": 30,
  "obras": [
    {
      "id": 1,
      "titulo": "O Desterrado",
      "sala": "Sala 1"
    }
  ]
}
```
## Exemplo2: Validar desafio por QR Code (`POST /api/desafios/validar`)
Usa um **UUID v4** válido em `sessao_id` e um código QR existente em `data/desafio_qr.json`.
### Pedido
```json
{
  "sessao_id": "550e8400-e29b-41d4-a716-446655440000",
  "codigo": "MNSR-7P77F3"
}
```
### Resposta
```json
{
  "validador": true,
  "mensagem": "Desafio validado com sucesso."
}
```

### O que significa a resposta `429 Too Many Requests`?

As rotas principais da API aplicam **limite de pedidos (*rate limiting*) em memória por IP real da ligação** (`request.client.host`, ignorando cabeçalhos `X-Forwarded-For`). Se um cliente ultrapassar o limite configurado numa janela de tempo, a API devolve:
- **Estado HTTP:** `429 Too Many Requests`
- **Cabeçalho `Retry-After`:** número de segundos a aguardar antes de repetir o pedido.

## Estrutura do projeto
O backend segue uma arquitetura em 3 camadas (ADR-001): 
- apresentação recebe os pedidos HTTP, 
- negócio tem as regras,
- persistência fala com a base de dados.  
A apresentação e a persistência dependem do negócio; o negócio não depende de nenhuma das duas

```text
esof-2026-equipa01-mnsr/
├── src/                      # código da aplicação (backend)
│   ├── main.py               # cria a app FastAPI e regista as rotas
│   ├── presentation/         # camada de apresentação: a API REST
│   ├── business/             # camada de negócio: regras e modelos
│   └── persistence/          # camada de persistência: base de dados
├── tests/                    # testes automáticos (pytest)
│   ├── unit/                 # negócio isolado, com mocks
│   ├── integration/          # repositórios com SQLite em memória
│   └── e2e/                  # pedidos HTTP à app inteira
├── scripts/                  # ferramentas de apoio, corridas à mão
├── data/                     # dados de exemplo
├── docs/                     # documentação do projeto
├── .github/workflows/ci.yml  # pipeline de CI
├── pyproject.toml            # configuração do pytest e do pylint
├── requirements.txt          # dependências com versões fixas
└── LICENSE                   # todos os direitos reservados
```

### O que faz cada ficheiro

| Ficheiro                                     | Camada       | Responsabilidade                                                                                                                             |
|----------------------------------------------|--------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| `src/main.py`                                | —            | Cria a aplicação FastAPI e regista as rotas. É o ponto de entrada (`uvicorn src.main:app`)                                                   |
| `src/config.py` | Configuração | Módulo único que lê e centraliza as variáveis de ambiente (`APP_ENV`, `LLM_API_KEY`, `LLM_LOCAL_URL`) |
| `src/presentation/obras_api.py`              | Apresentação | Rota `GET /api/obras` e o modelo `ObraResposta`, que define os campos que saem na API                                                        |
| `src/presentation/roteiros_api.py`           | Apresentação | Rota `POST /api/roteiros` e os modelos de pedido e resposta do roteiro; devolve 200, 400 ou 422                                              |
| `src/presentation/desafios_api.py`           | Apresentação | Rota `POST /api/desafios/validar`: valida o pedido e responde 200, 404 ou 422                                                                |
| `src/presentation/dependencias.py`           | Apresentação | Monta os serviços com os repositórios reais (acervo, roteiros e caça ao tesouro); abre e fecha a ligação à base de dados em cada pedido      |
| `src/presentation/rate_limit.py` | Apresentação | Implementação do limitador de pedidos por IP (`HTTP 429` + `Retry-After`) |
| `src/business/modelos.py`                    | Negócio      | Modelos de domínio partilhados pelas camadas, como a `Obra` e o `Roteiro`                                                                    |
| `src/business/acervo.py`                     | Negócio      | `ServicoAcervo` (regras do acervo) e `RepositorioObras` (a interface que a persistência cumpre)                                              |
| `src/business/roteiros.py`                   | Negócio      | `ServicoRoteiros`: valida a duração (30, 60 ou 90 min) e seleciona o roteiro otimizado com pelo menos uma obra de destaque (US-01)           |
| `src/business/caca_tesouro.py` | Negócio | `ValidadorQRCode` (os 3 cenários da US-02), `RepositorioCacaTesouro` (a interface que a persistência cumpre), os tipos de desafio e a `DesafioFactory` (padrão Factory Method) |
| `src/business/validador_recompensa.py`       | Negócio      | `ValidadorRecompensa`: decide a medalha "Explorador" e o voucher de 10 % à 3.ª obra do desafio (US-08, cenário 1). Não emite o voucher |
| `src/business/vouchers.py` | Negócio | `ServicoVouchers`: emite um voucher por sessão a partir da 3.ª obra, válido até ao fecho do museu, e resgata-o uma só vez (US-08) |
| `src/business/estrategias_roteiro.py`       | Negócio      | Padrão Strategy dos roteiros (`EstrategiaRoteiroNormal`, `EstrategiaRoteiroTematico` e `EstrategiaRoteiroFamilias`), temas válidos e validação de tema/perfil |
| `src/persistence/base_dados.py`              | Persistência | Caminho da base de dados SQLite e abertura das ligações                                                                                      |
| `src/persistence/obra_repository.py`         | Persistência | `ObraRepositorySQLite`: o único sítio com SQL das obras, sempre parametrizado                                                                |
| `src/persistence/caca_tesouro_repository.py` | Persistência | `CacaTesouroRepositorySQLite`: QR Codes do desafio e descobertas por sessão, com SQL parametrizado                                           |
| `scripts/carregar_acervo.py`                 | Apoio        | Lê `data/acervo.json` e grava as obras na base de dados (`python -m scripts.carregar_acervo`)                                                |
| `scripts/carregar_desafio.py`                | Apoio        | Lê `data/desafio_qr.json` e grava os QR Codes na base de dados (`python -m scripts.carregar_desafio`)                                        |
| `scripts/verificar.py`                       | Apoio        | Corre o pylint, os testes com cobertura e o pip-audit, como o CI (`python -m scripts.verificar`)                                             |
| `data/acervo.json`                           | Dados        | Obras de exemplo do acervo do MNSR (as salas são fictícias)                                                                                  |
| `data/desafio_qr.json`                       | Dados        | QR Codes do desafio: código, obra e pontos. Códigos gerados com `secrets`                                                                    |
| `tests/unit/`                                | Testes       | Testam o negócio isolado, com um repositório falso (mock)                                                                                    |
| `tests/integration/`                         | Testes       | Testam o repositório com um SQLite em memória                                                                                                |
| `tests/e2e/`                                 | Testes       | Fazem pedidos HTTP à API com o `TestClient`                                                                                                  |
| `.env.example` | Configuração | Referência apenas com os nomes das variáveis de ambiente (sem valores secretos) |
| `.github/workflows/ci.yml` | CI | Em cada push e PR: **Gitleaks** (`fetch-depth: 0`, fixado por SHA), lint, testes, cobertura ≥ 80 % e auditoria das dependências (`pip-audit`) |
| `pyproject.toml`                             | Configuração | Opções do pytest e do pylint                                                                                                                 |
| `requirements.txt`                           | Configuração | Versões exatas de todas as dependências                                                                                                      |
| `docs/adr/`                                  | Documentação | Decisões de arquitetura (ADR-001 a ADR-004)                                                                                                  |
| `docs/ARQUITETURA.md`                        | Documentação | Camadas e diagramas UML de classes e de sequência                                                                                            |
| `docs/SEGURANCA.md` | Documentação | Ativos críticos, tabela STRIDE, controlos implementados vs. previstos e resultados de auditoria |
| `docs/AI_LOG.md`                             | Documentação | Registo de cada uso de IA e da validação feita                                                                                               |
| `docs/CARTA_IA.md`                           | Documentação | Regras da equipa para o uso de IA                                                                                                            |
| `docs/EQUIPA.md`                             | Documentação | Elementos da equipa e funções                                                                                                                |
| `docs/DOD.md`                                | Documentação | Definition of Done acordada pela equipa                                                                                                      |
| `.github/pull_request_template.md`           | GitHub       | Modelo automático para novos Pull Requests com resumo, issue e checklist DoD                                                                 |

- Uma regra nova vai para `src/business/`
- uma consulta nova à base de dados para `src/persistence/`
- uma rota nova para `src/presentation/`  
Cada ficheiro novo entra nesta tabela. O `.venv/` e o `mnsr.sqlite3` não vão para o Git: cada pessoa cria-os no seu PC

  
O servidor só aceita ligações da própria máquina (127.0.0.1). 
Não usar `--host 0.0.0.0` numa rede pública, porque isso abre a API a toda a rede
### Documentação e Licença
- [Arquitetura (`docs/ARQUITETURA.md`)](docs/ARQUITETURA.md)
- [Segurança e STRIDE (`docs/SEGURANCA.md`)](docs/SEGURANCA.md)
- [Registo de Uso de IA (`docs/AI_LOG.md`)](docs/AI_LOG.md)
- [Carta de Uso de IA (`docs/CARTA_IA.md`)](docs/CARTA_IA.md)
- [Decisões de Arquitetura — ADRs (`docs/adr/`)](docs/adr/)
- [Dívida Técnica (`docs/DIVIDA_TECNICA.md`)](docs/DIVIDA_TECNICA.md)
- [Histórico de Versões (`CHANGELOG.md`)](CHANGELOG.md)
- [Licença (`LICENSE`)](LICENSE)
