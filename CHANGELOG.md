# Changelog

Todas as alterações relevantes deste projeto serão documentadas neste ficheiro.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e este projeto adota [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added
- **Assistente virtual sobre obras (`#4`, US-03):** `POST /api/assistente/perguntas` e `DELETE /api/assistente/sessoes/{sessao_id}`, `ClienteRAGLocal`, `ConhecimentoRepositorySQLite`, `data/curadoria/base_conhecimento.json` com fontes do site oficial do MNSR e `scripts/carregar_conhecimento.py`.
- **Respostas adaptadas à idade (`#19`, US-09):** campo opcional `faixa_etaria` (`crianca`, `jovem` ou `perito`) em `POST /api/assistente/perguntas` e `texto_crianca` em cada excerto de `data/curadoria/base_conhecimento.json`. Quem já tem a base de dados criada deve correr de novo `python -m scripts.carregar_conhecimento`.
- **RAG com guardrails (`#60`):** `RecuperadorTFIDF`, guardrails de entrada e de saída (`src/business/guardrails.py`), tipo de resposta `pedido_recusado` e LLM local opcional (`LLM_LOCAL_MODELO`), com timeout de 2 s e regresso à resposta sem LLM. Uma obra que não é do museu dá «Obra não encontrada no acervo do MNSR.».

### Changed
- **`ServicoAssistenteIA.responder` (`#60`):** substitui `obter_informacao` e recebe `(sessao_id, pergunta, perfil, obra_id)`. A base de conhecimento passou para `data/curadoria/`.
- **`ServicoAssistenteIA` (`#4`):** devolve `RespostaAssistente` (tipo, texto, fontes e sugestões) em vez de texto simples, aceita `obra_id` e guarda no máximo 1000 sessões em memória.
- **Respostas fundamentadas em fontes (`#9`, US-06):** o `ClienteRAGLocal` deixa de responder com o excerto de outra obra quando a pergunta tem palavras que não existem na base de conhecimento, e o `ServicoAssistenteIA` recusa respostas sem fonte. Nesses casos o visitante lê «Não disponho de informação suficiente para responder com segurança.».

## [1.0.0-rc.1] - 2026-12-22

Primeira *release candidate* da v1 (âmbito definido em `docs/adr/ADR-006-ambito-v1.md`:
backend em 3 camadas em FastAPI/SQLite com *snippets* e testes automatizados; ver
limitações e dívida técnica em `docs/DIVIDA_TECNICA.md`).

### Added
- **Roteiros com padrão Strategy (`#68`, `#58`):** `EstrategiaRoteiro`, `RoteiroExpressStrategy`, `RoteiroTematicoStrategy` e `RoteiroFamiliaStrategy` em `src/business/estrategias_roteiro.py`, com `TipoRoteiro` e `TemaRoteiro` (`Enum`) e testes unitários/E2E (incl. empates, tema sem obras, OCP e 200 obras < 1,5 s).
- **Pesquisa de obras por autor (`#64`):** `GET /api/obras?autor=...`, `ServicoAcervo.pesquisar_por_autor`, `ObraRepositorySQLite.listar_por_autor`, testes BDD (unitários, integração e E2E) e estudo comparativo A/B em `docs/ESTUDO_AB.md`.
- **Vouchers da caça ao tesouro (`#18`):** `ServicoVouchers`, tabela `vouchers` em SQLite (um voucher por sessão a partir da 3.ª obra, válido até às 18h, resgate único) e testes unitários/de integração com concorrência.
- **Factory Method para desafios (`#59`):** `DesafioGamificado`, `DesafioQRCode`, `DesafioQuizTextual`, `TipoDesafio` e `DesafioFactory` em `src/business/caca_tesouro.py`, com testes unitários.
- **Observabilidade (`#30`, `#56`):** logging estruturado em JSON (`src/logging_config.py`) com nível por `APP_ENV` e middleware `X-Correlation-ID` por pedido em `src/main.py`.
- **Configuração e segurança M5:** módulo único `src/config.py`, ficheiro `.env.example`, *rate limiting* em memória por IP (`src/presentation/rate_limit.py`, `HTTP 429` + `Retry-After`), verificação **Gitleaks** no CI (`.github/workflows/ci.yml`) e análise STRIDE em `docs/SEGURANCA.md`.
- **Documentação de arquitetura, diagnóstico e entrega (`#61`, `#62`, `#63`, `#77`):** `docs/adr/ADR-004-padroes-design.md`, `docs/adr/ADR-006-ambito-v1.md`, `docs/DIVIDA_TECNICA.md` (`DT-01` a `DT-11`), `docs/DIAGNOSTICO.md` e `README.md` reestruturado para o *blind test* (prática S13).

### Changed
- **Seleção de estratégias sem `if/elif` (`#58`):** `obter_estrategia` passa a selecionar estratégias via dicionário `ESTRATEGIAS_ROTEIRO`; `PedidoRoteiro` usa `Enum` com `extra="forbid"` e separa `HTTP 400` (duração inválida / roteiro indisponível) de `HTTP 422` (pedido mal formado).
- **Documentação alinhada com o código (`#62`, `#63`, `#58`):** diagramas UML de classes e de sequência atualizados em `docs/ARQUITETURA.md`; tabela de ficheiros atualizada no `README.md`.
- **Logs nos scripts de carga (`#30`, `#56`):** `scripts/carregar_acervo.py` e `scripts/carregar_desafio.py` passam a usar `logging` estruturado.
- **Persistência de obras:** lista de colunas SQL centralizada (`COLUNAS`) em `src/persistence/obra_repository.py`.
- **Dependências (`#68`):** atualização de `filelock` para `4.3.0` em `requirements.txt`.
- Consolidação final das correções pós-*release candidate* e alinhamento da documentação de segurança, arquitetura e dívida técnica (`#56`, `#57`, `#61`, `#63`, `#65`, `#67`).

### Fixed
- **Bug A (`#31`):** corrigido ciclo infinito (`RecursionError`) em `CalculadorAfluencia.calcular_ocupacao_total` através de conjunto de salas visitadas (`set[str]`), commit `2c58ab2`.
- **Bug B (Ficha 9):** `ServicoAssistenteIA` passa a manter histórico limitado a 10 trocas por sessão anónima (UUID v4) em memória e a eliminá-lo em `fechar_sessao()`, libertando memória (medido com `tracemalloc`), commit `9e5c9ff`.
- Corrigida sintaxe SQL em `obra_repository.py` e erros de lint/imports/rotas duplicadas em `src/main.py` e `src/presentation/dependencias.py` (`#68`, `#56`, M5).
- Correções de documentação identificadas na `#63`.
- Ajustes identificados antes do fecho da entrega final e no *blind test* (`#58`, `tests/conftest.py`, logging dos scripts e validação estrita de UUID v4 em `X-Correlation-ID`).

### Security
- *Rate limiting* por IP real (`request.client.host`, ignorando `X-Forwarded-For`) nas rotas `/api/obras`, `/api/roteiros` e `/api/desafios/validar` (`HTTP 429` + `Retry-After`) (M5).
- Consultas SQLite exclusivamente parametrizadas (`?`) em todos os repositórios, incluindo `listar_por_autor` (`#64`).
- Validação estrita de entrada com `Enum`, `UUID4`, regex de código QR e `extra="forbid"`, sem uso de `eval` ou `getattr` (`#58`, M5).
- Handler global de `sqlite3.Error` (`src/main.py`) devolvendo `HTTP 503` com mensagem genérica sem expor detalhes internos da base de dados (M5).
- Logs JSON sem dados pessoais (PII); segredos de domínio marcados com `repr=False` (`Voucher.codigo`, `DesafioQuizTextual.resposta_certa`) (`#18`, `#59`, `#56`).
- **Gitleaks** com `fetch-depth: 0` no CI, GitHub Actions fixadas por SHA completo de 40 caracteres e permissões mínimas (`contents: read`) (M5).
- Dependências auditadas com `pip-audit` sem vulnerabilidades conhecidas (incl. atualização `filelock==4.3.0`) e 0 alertas abertos no Dependabot/CodeQL (M5).

[1.0.0-rc.1]: https://github.com/BrunoCastroUFP/esof-2026-equipa01-mnsr/compare/v0.3.0-m3...v1.0.0-rc.1