# Análise de Segurança e Modelo de Ameaças (Marco M5)

Este documento regista os ativos críticos da **App MNSR Digital**, a análise de ameaças segundo a metodologia **STRIDE**, a separação entre controlos de segurança atualmente **implementados** no código/CI e controlos **previstos** para fases futuras, bem como os resultados das ferramentas de auditoria automatizada.

---

## 1. Ativos Críticos Identificados

| ID | Ativo | Descrição | Bloco Responsável |
| :--- | :--- | :--- | :--- |
| **A1** | **Chave da API do LLM e Configuração** | Credenciais de acesso a modelos de linguagem externos (`LLM_API_KEY`) e endereço de inferência local (`LLM_LOCAL_URL`). | Bloco D (Assistente IA) |
| **A2** | **Validador de QR Codes e Recompensas** | Fluxo de validação de desafios nas salas do museu e emissão/resgate de vouchers de recompensa. | Bloco B (Desafios e Vouchers) |
| **A3** | **Dados de Sessão Anónima e Afluência** | Identificadores de sessão (`sessao_id`), registos de leitura de obras e cálculo de lotação/afluência por sala. | Bloco C (Observabilidade e Afluência) |
| **A4** | **Dependências e Cadeia de Fornecimento** | Bibliotecas Python (`requirements.txt`), workflows de Integração Contínua (`.github/workflows/ci.yml`) e histórico Git. | Transversal (CI/CD) |

---

## 2. Análise de Ameaças (STRIDE)

> **Nota de coordenação:** Cada bloco valida e mantém as linhas correspondentes ao seu ativo, garantindo que o estado reflete apenas o que está comprovado no repositório.

| Ativo | Categoria STRIDE | Ameaça Identificada | Controlo de Mitigação | Estado |
| :--- | :--- | :--- | :--- | :--- |
| **A1** | **Information Disclosure** | Exposição da `LLM_API_KEY` no código-fonte, histórico Git ou ficheiros de exemplo. | Exclusão de `.env` no `.gitignore`, `.env.example` apenas com nomes das variáveis, leitura centralizada em `src/config.py` e verificação com **Gitleaks** no CI. | **Implementado** |
| **A1** | **Denial of Service** | Esgotamento de quota ou sobrecarga de pedidos contra o serviço de LLM. | Limitação de pedidos por IP (`LimitadorPedidos`) aplicada nas rotas da API (`HTTP 429` + `Retry-After`). | **Implementado** |
| **A2** | **Tampering / Spoofing** | Reutilização fraudulenta de um QR Code ou falsificação de validação de desafio para gerar múltiplos vouchers. | Uma descoberta por obra e um voucher por sessão, garantidos por chaves únicas no SQLite; resgate único num só `UPDATE`. Não trava quem crie sessões novas: o UUID vem do cliente e os QR Codes estão num repositório público (`DT-11`). Não é explorável na v1, porque os vouchers não têm rota. | **Parcial** |
| **A2** | **Elevation of Privilege** | Validação não autorizada de resgate de vouchers por clientes que não sejam o terminal oficial da loja. | Autenticação dedicada do terminal da loja e emissão de tokens **JWT** para operações privilegiadas. | **Previsto** |
| **A3** | **Spoofing** | Injeção de identificadores de sessão forjados ou malformados para poluir métricas de visita. | Validação estrita de formato **UUID v4** nos modelos de entrada (`PedidoLeitura`) e no middleware `X-Correlation-ID`. | **Implementado** |
| **A3** | **Tampering** | Manipulação de contagens de afluência através de leituras duplicadas da mesma obra na mesma sessão. | Restrição de unicidade composta `(sessao_id, obra_id)` com inserção idempotente (`INSERT OR IGNORE`) em SQLite. | **Implementado** |
| **A3** | **Repudiation** | Impossibilidade de rastrear anomalias ou picos de erro numa sequência de pedidos sem expor dados pessoais. | Registo estruturado em JSON (`src/logging_config.py`) com `correlation_id` por pedido, omitindo PII (IPs ou identificadores pessoais). | **Implementado** |
| **A3** | **Information Disclosure** | Fuga de estrutura interna da base de dados ou *stack traces* em caso de falha do SQLite. | Handler global de `sqlite3.Error` (`src/main.py`) que devolve `HTTP 503` com mensagem genérica. | **Implementado** |
| **A3** | **Denial of Service** | Flood de pedidos de leitura de obras para esgotar recursos do servidor ou falsificar lotação máxima. | Rate limiting em memória por IP real (`request.client.host`, ignorando `X-Forwarded-For`) com resposta `HTTP 429` e `Retry-After` (`src/presentation/rate_limit.py`). | **Implementado** |
| **A3** | **Elevation of Privilege** | Submissão de telemetria de lotação por dispositivos externos não autorizados a agir como sensores físicos de sala. | Autenticação mútua/chave dedicada para sensores físicos de sala e controlo de acesso baseado em **JWT**. | **Previsto** |
| **A4** | **Tampering** | Comprometimento da pipeline de CI através de alteração maliciosa de tags de GitHub Actions externas. | Todas as Actions em `.github/workflows/ci.yml` (`checkout`, `setup-python`, `gitleaks-action`) fixadas pelo **SHA completo** de 40 caracteres e permissões mínimas (`contents: read`). | **Implementado** |
| **A4** | **Information Disclosure** | Introdução de pacotes Python com vulnerabilidades conhecidas (CVEs) em produção. | Execução automática de `pip-audit -r requirements.txt` na pipeline de CI e monitorização via **Dependabot**. | **Implementado** |

---

## 3. Controlos de Segurança: Implementado vs. Previsto

### 3.1 Controlos Implementados (Comprovados no Repositório)
* **Rate Limiting por IP Real:** Implementado em `src/presentation/rate_limit.py` (`LimitadorPedidos`) e aplicado como dependência FastAPI nas rotas `/api/obras`, `/api/roteiros` e `/api/desafios/validar` (`src/main.py`). Contabiliza pedidos exclusivamente por `request.client.host` (ignorando `X-Forwarded-For`) e devolve `HTTP 429` com cabeçalho `Retry-After`.
* **Gestão Centralizada de Configuração e Segredos:** Leitura única de variáveis de ambiente em `src/config.py`, modelo `.env.example` contendo apenas os nomes das variáveis (`APP_ENV`, `LLM_API_KEY`, `LLM_LOCAL_URL`, `LLM_LOCAL_MODELO`) e bloqueio de `.env` no `.gitignore`.
* **Proteção Contra Injeção SQL e Integridade de Dados:** Utilização exclusiva de consultas SQLite parametrizadas (`?`) nos repositórios e restrição de unicidade `(sessao_id, obra_id)` na tabela de leituras.
* **Validação de Entrada e Tratamento Seguro de Erros:** Validação de tipos e formatos UUID v4 via Pydantic e interceção global de `sqlite3.Error` devolvendo `HTTP 503` sem detalhes internos.
* **Observabilidade Sem Dados Pessoais (PII):** Logs estruturados em formato JSON (`src/logging_config.py`) com `correlation_id` validado, sem registo de endereços IP ou dados identificadores dos visitantes.
* **Segurança da Pipeline CI/CD:** Workflow `.github/workflows/ci.yml` com `permissions: contents: read`, Actions fixadas por SHA completo, verificação de segredos em todo o histórico Git (`fetch-depth: 0` + `gitleaks-action`) e auditoria de dependências (`pip-audit`).

### 3.2 Controlos Previstos (Fora do Âmbito da Entrega Atual)

> **Rastreabilidade:** A decisão de adiar estes controlos na v1 está formalizada na [ADR-006 (`docs/adr/ADR-006-ambito-v1.md`)](adr/ADR-006-ambito-v1.md) e cada controlo abaixo encontra-se registado como item de dívida técnica (`DT-06` a `DT-09`) em [`docs/DIVIDA_TECNICA.md`](DIVIDA_TECNICA.md).

* **Autenticação da Loja:** Mecanismo de autenticação dedicado para validar o resgate presencial de vouchers no posto da loja (`DT-06`).
* **Autenticação dos Sensores de Sala:** Credenciação de dispositivos físicos/IoT responsáveis pela contagem automática de entradas e saídas por sala (`DT-07`).
* **Autorização Baseada em JWT:** Emissão e verificação de tokens **JSON Web Token (JWT)** para separar perfis de visitante anónimo, sensor e operador de loja (`DT-08`).
* **Transporte Seguro e Política CORS Restritiva:** Terminação TLS/HTTPS e restrição explícita de origens permitidas (`CORSMiddleware`) aquando da integração com a PWA em produção (`DT-09`).
---

## 4. Resultados das Ferramentas de Auditoria

* **`pip-audit` (`pip-audit -r requirements.txt`):**
  * **Estado:** Verde (`No known vulnerabilities found`).
  * **Detalhe:** Nenhuma vulnerabilidade conhecida detetada nas dependências fixadas em `requirements.txt`.
* **Gitleaks (`gitleaks/gitleaks-action` no CI):**
  * **Estado:** Configurado no `.github/workflows/ci.yml` com `fetch-depth: 0` para analisar todo o histórico de commits.
* **Dependabot (GitHub Security):**
  * **Estado:** Ativo no repositório para alertas de segurança em dependências Python e GitHub Actions; **0 alertas abertos** à data desta revisão.
* **CodeQL (GitHub Code Scanning):**
  * **Estado:** Análise estática de código Python configurada no repositório; **0 alertas de segurança críticos ou elevados abertos** à data desta revisão.

## 5. Documentação Relacionada

* [ADR-006 — Âmbito da v1 em snippets com testes (`docs/adr/ADR-006-ambito-v1.md`)](adr/ADR-006-ambito-v1.md)
* [Dívida Técnica e Limitações Conhecidas (`docs/DIVIDA_TECNICA.md`)](DIVIDA_TECNICA.md)
* [README do Projeto (`README.md`)](../README.md)
