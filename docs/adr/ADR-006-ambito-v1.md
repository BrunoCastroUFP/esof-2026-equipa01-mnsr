# ADR-006: Âmbito da v1 em snippets com testes e adiamento do cliente PWA/offline
- **Estado:** Aceite
- **Data:** 2026-12-04
- **Decisores:** Equipa 01

## Contexto
- O enunciado inicial do projeto **App MNSR Digital** prevê uma aplicação móvel/PWA *offline-first* para funcionar em salas sem cobertura de rede (RNF-02), roteiros personalizados, caça ao tesouro com QR Codes e vouchers, assistente conversacional de IA (RAG) e monitorização de afluência em tempo real, mantendo privacidade de menores (RNF-03) e cobertura de testes ≥ 80 % (RNF-05).
- Nas decisões anteriores (`ADR-001` e `ADR-002`), a equipa definiu a arquitetura em 3 camadas no servidor e o desenho conceptual do cliente PWA com `IndexedDB` e `Service Worker` para responder ao RNF-02.
- A **04/12/2026**, o docente confirmou que o âmbito esperado para a entrega do projeto consiste apenas em **snippets de código com testes automatizados**, sem obrigação de entregar uma aplicação móvel/PWA funcional nem um backend completo pronto para produção.
- Para garantir total transparência na avaliação (nomeadamente face à rubrica S15 sobre o modo offline e à checklist M6.4 da prática S13), é necessário formalizar o corte de âmbito da v1 e registar todas as omissões e limitações resultantes em [`docs/DIVIDA_TECNICA.md`](../DIVIDA_TECNICA.md).

## Alternativas consideradas
1. **App completa (PWA *offline-first* + backend completo + LLM real):** implementar o cliente PWA com `IndexedDB`, `Service Worker` e leitura de câmara (`ADR-002`), todas as rotas REST, base de dados de servidor (PostgreSQL), autenticação JWT/loja/sensores e integração real com LLM/RAG.
   Rejeitada: o esforço de desenvolvimento e infraestrutura é incompatível com o prazo da unidade curricular e excede o âmbito confirmado pelo docente a 04/12.
2. **Backend completo sem ecrãs:** implementar todas as rotas REST (incluindo quiz textual, vouchers, afluência e assistente de IA), integração real com LLM, PostgreSQL e autenticação JWT, deixando apenas a PWA por construir.
   Rejeitada: obrigaria a configurar serviços externos, base de dados dedicada e fluxos de autenticação não exigidos na entrega, desviando tempo da qualidade do núcleo de domínio, da cobertura de testes, do pipeline de CI e da análise de segurança (`M5`).
3. **Snippets com testes sobre arquitetura em 3 camadas (v1):** implementar a arquitetura em 3 camadas (`ADR-001`) com API REST para os fluxos demonstráveis (`GET /api/obras`, `POST /api/roteiros`, `POST /api/desafios/validar`), isolar em módulos de negócio e persistência testados com mocks e SQLite em memória os restantes requisitos (quiz textual, recompensas/vouchers, afluência e assistente de IA), e documentar tudo o que fica fora da v1 em [`docs/DIVIDA_TECNICA.md`](../DIVIDA_TECNICA.md).
   Escolhida: corresponde exatamente ao esclarecimento do docente de 04/12, permite manter cobertura ≥ 80 %, `pylint`, `pip-audit`, Gitleaks e execução simples no *blind test* (`M6`).

## Decisão
- Conforme confirmado pelo docente a **04/12** (`2026-12-04`), a Equipa 01 fixa o âmbito da **v1** em **snippets com testes automatizados**, adotando as seguintes fronteiras:
  - **Incluído na v1 (`src/` e `tests/`):**
    - API REST em FastAPI com as rotas `GET /api/obras`, `POST /api/roteiros` (padrão *Strategy*, `ADR-004`) e `POST /api/desafios/validar`, protegidas por *rate limiting* em memória por IP, *middleware* `X-Correlation-ID` e *logging* estruturado em JSON.
    - Núcleo de negócio e persistência SQLite com testes unitários, de integração e E2E para acervo, roteiros, caça ao tesouro (incluindo `DesafioQuizTextual` via *Factory Method*), `ValidadorRecompensa`, `ServicoVouchers`, `CalculadorAfluencia` e `ServicoAssistenteIA` (testado com mocks de `ClienteRAG`).
  - **Excluído da v1 e registado como dívida técnica prudente e deliberada:**
    - Cliente PWA, armazenamento local `IndexedDB`/`Service Worker` (modo offline, RNF-02) e *beacons* (issues `#5`, `#6` e `#27` permanecem no Backlog).
    - Rotas REST para quiz textual, vouchers, afluência e assistente de IA, integração real com LLM, migração de SQLite para SGBD de servidor e funcionalidades que não entrem na `main` até ao *code freeze* (N14).
    - Controlos de segurança classificados como **Previsto** em [`docs/SEGURANCA.md`](../SEGURANCA.md) (autenticação da loja, autenticação dos sensores de sala, autorização JWT e transporte TLS/HTTPS com CORS restritivo).
    - Cliente PWA, armazenamento local `IndexedDB`/`Service Worker` (modo offline, RNF-02) e *beacons* (as issues `#5`, `#6` e `#27` foram fechadas por estarem fora do âmbito da v1).

## Consequências
- **Positivas:** foco na separação de responsabilidades (`ADR-001`), aplicação limpa de padrões GoF (`ADR-004`), cobertura de testes superior a 80 %, auditoria de segurança automatizada (`M5`) e instalação imediata no *blind test* (`M6`).
- **Negativas:** a v1 não constitui uma aplicação utilizável por visitantes no museu (sem interface PWA, sem modo offline em salas sem rede e sem ligação a um LLM ou bilhética reais).
- **Riscos:** a ausência de modo offline (RNF-02) pode ser interpretada como incumprimento de requisito crítico caso o âmbito reduzido não esteja explícito. Este risco é mitigado pela presente decisão (04/12) e pelo inventário completo em [`docs/DIVIDA_TECNICA.md`](../DIVIDA_TECNICA.md), com ligações diretas a partir do [`README.md`](../../README.md) e de [`docs/SEGURANCA.md`](../SEGURANCA.md).

## Documentação relacionada
- [Dívida Técnica (`docs/DIVIDA_TECNICA.md`)](../DIVIDA_TECNICA.md)
- [Segurança e STRIDE (`docs/SEGURANCA.md`)](../SEGURANCA.md)
- [README do Projeto (`README.md`)](../../README.md)
- [ADR-001: Arquitetura em 3 camadas e PWA offline-first](ADR-001-arquitetura-camadas-rest.md)
- [ADR-002: Base de dados local com IndexedDB e Service Worker](ADR-002-base-dados-local.md)
- [ADR-003: Backend em Python com FastAPI e SQLite](ADR-003-stack-backend.md)