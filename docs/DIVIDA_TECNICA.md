# Registo de Dívida Técnica e Limitações Conhecidas — App MNSR Digital

Este documento regista a dívida técnica assumida na **v1** da App MNSR Digital, em coerência com a decisão de âmbito tomada a **04/12/2026** na [ADR-006 (`docs/adr/ADR-006-ambito-v1.md`)](adr/ADR-006-ambito-v1.md), os controlos previstos em [Segurança e STRIDE (`docs/SEGURANCA.md`)](SEGURANCA.md) e a arquitetura descrita no [README (`README.md`)](../README.md).

Cada item é classificado segundo o **Quadrante da Dívida Técnica de Martin Fowler** (*Prudente vs. Imprudente* × *Deliberada vs. Inadvertida*), explicando o motivo, o impacto, o plano de remediação (*como se paga*) e a rastreabilidade por *issue*.

---

## 1. Dívida Aceite (Prudente e Deliberada)

### DT-01 — Ausência de cliente PWA, modo offline (RNF-02) e integração com *beacons*
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Embora a [ADR-001](adr/ADR-001-arquitetura-camadas-rest.md) e a [ADR-002](adr/ADR-002-base-dados-local.md) especifiquem uma PWA *offline-first* (`IndexedDB` + `Service Worker`) para salas com paredes de pedra sem rede (RNF-02), bem como a substituição de *beacons* Bluetooth por QR Codes, a confirmação de âmbito de **04/12** ([ADR-006](adr/ADR-006-ambito-v1.md)) restringiu a v1 a *snippets* de backend com testes, sem desenvolvimento de *frontend* nem aquisição de hardware Bluetooth.
- **Impacto:** Os visitantes não dispõem de interface móvel instalável, mapa nem cache offline durante a visita em zonas sem rede; o requisito RNF-02 fica cumprido apenas ao nível da decisão arquitetural documentada.
- **Como se paga:** Implementar a PWA com `Service Worker` (Cache Storage para estáticos, imagens e mapa), `IndexedDB` para o acervo versionado, roteiros e progresso anónimo da caça ao tesouro, e leitura de QR Codes via câmara em HTTPS.
- **Issue:** `#5`, `#6` e `#27` (fechadas no GitHub por terem saído do âmbito da v1 após a decisão de 04/12).

### DT-02 — Módulos de quiz textual, vouchers e afluência sem rota REST
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Seguindo a [ADR-006](adr/ADR-006-ambito-v1.md), a equipa priorizou a implementação da lógica de negócio e respetivos testes isolados (`DesafioQuizTextual` em `src/business/caca_tesouro.py`, `ValidadorRecompensa` em `src/business/validador_recompensa.py`, `ServicoVouchers` em `src/business/vouchers.py`, `CalculadorAfluencia` em `src/business/calculador_afluencia.py` e `ServicoAssistenteIA` em `src/business/servico_assistente_ia.py`). Em `src/main.py` apenas foram registadas as rotas `GET /api/obras`, `POST /api/roteiros` e `POST /api/desafios/validar`.
- **Impacto:** Apesar de testados ao nível unitário e de integração (com SQLite em memória no caso dos vouchers), estes três módulos não estão acessíveis por HTTP nem integrados numa experiência ponta-a-ponta para o cliente.
- **Como se paga:** Criar os respetivos *routers* FastAPI em `src/presentation/` (ex.: `vouchers_api.py`, `afluencia_api.py`, `assistente_api.py` e suporte a `QUIZ_TEXTUAL` em `desafios_api.py`), ligar as dependências em `src/presentation/dependencias.py`, registar em `src/main.py` com `exigir_limite_pedidos` e adicionar testes E2E em `tests/e2e/`.
- **Atualização (`#4`):** o assistente virtual deixou de fazer parte deste item: tem as rotas `POST /api/assistente/perguntas` e `DELETE /api/assistente/sessoes/{sessao_id}` em `src/presentation/assistente_api.py`.
- **Issue:** Sem issue criada para a exposição das rotas REST (as regras de negócio de afluência e vouchers tiveram origem nas issues `#17` e `#18`).

### DT-03 — Assistente virtual sem LLM e com pesquisa por palavras
- **Quadrante de Fowler:** Prudente e Deliberada​
26
### DT-03 — Assistente virtual sem LLM e com pesquisa por palavras
27
- **Quadrante de Fowler:** Prudente e Deliberada
 |  | 
28
 
34
 
- **Porquê:** Para evitar custos de API, dependências pesadas de inferência e falhas não determinísticas no CI e no *blind test*, `ServicoAssistenteIA` (`src/business/servico_assistente_ia.py`) define apenas o protocolo `ClienteRAG`. Os testes em `tests/integration/test_servico_assistente_ia.py` usam `create_autospec(ClienteRAG)` e o *fake* `ClienteRAGSemEstado`.
35
 
- **Impacto:** A aplicação ainda não executa recuperação aumentada por geração (RAG) real sobre o acervo nem comunica com um modelo de linguagem externo (`LLM_API_KEY`) ou local (`LLM_LOCAL_URL`).
36
 
- **Como se paga:** Implementar um adaptador concreto de `ClienteRAG` na camada de persistência/infraestrutura que indexe os textos verificáveis do acervo, invoque o LLM configurado em `src/config.py`, aplique *guardrails* de citação de fontes e valide em testes de integração isolados.
37
 
- **Issue:** `#60` (RAG com guardrails — cenário C da S15; permanece aberta caso não entre até à `v1.0.0`).
38
 
39

- **Porquê:** Para evitar custos de API, dependências pesadas de inferência e falhas não determinísticas no CI e no *blind test*, `ServicoAssistenteIA` (`src/business/servico_assistente_ia.py`) define apenas o protocolo `ClienteRAG`. Os testes em `tests/integration/test_servico_assistente_ia.py` usam `create_autospec(ClienteRAG)` e o *fake* `ClienteRAGSemEstado`.
- **Impacto:** A aplicação ainda não executa recuperação aumentada por geração (RAG) real sobre o acervo nem comunica com um modelo de linguagem externo (`LLM_API_KEY`) ou local (`LLM_LOCAL_URL`).
- **Como se paga:** Implementar um adaptador concreto de `ClienteRAG` na camada de persistência/infraestrutura que indexe os textos verificáveis do acervo, invoque o LLM configurado em `src/config.py`, aplique *guardrails* de citação de fontes e valide em testes de integração isolados.
- **Issue:** `#60` (RAG com guardrails — cenário C da S15; permanece aberta caso não entre até à `v1.0.0`).

### DT-04 — SQLite local em vez de base de dados de servidor
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Conforme a [ADR-003](adr/ADR-003-stack-backend.md), escolheu-se `sqlite3` (`mnsr.sqlite3` em `src/persistence/base_dados.py`) para eliminar a instalação de um servidor de base de dados nos PCs da equipa, no CI e no *blind test*.
- **Impacto:** O SQLite permite apenas uma operação de escrita em simultâneo, podendo gerar contenção ou erros de bloqueio sob a carga de 200 utilizadores simultâneos (RNF-01) e impedindo escalabilidade horizontal com múltiplas réplicas da API.
- **Como se paga:** Criar implementações em PostgreSQL para os protocolos `RepositorioObras`, `RepositorioCacaTesouro` e `RepositorioVouchers` em `src/persistence/` (sem alterar a camada de negócio, conforme a [ADR-001](adr/ADR-001-arquitetura-camadas-rest.md)) e configurar *pool* de ligações por variável de ambiente em `src/config.py`.
- **Issue:** Sem issue (a criar no backlog v2).

### DT-05 — Funcionalidades e melhorias não integradas até ao *code freeze* (N14)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** No fecho da v1 (*code freeze* em N14), congelou-se a integração de alterações na branch `main` para garantir estabilidade, cobertura ≥ 80 %, `pylint` ≥ 8 e sucesso no *blind test*. Trabalho adiado após este corte — nomeadamente o padrão **Observer** da afluência referido na [ADR-004](adr/ADR-004-padroes-design.md) como pendente de entrada na `main` — ficou propositadamente fora da entrega.
- **Impacto:** A notificação automática de mudanças de lotação por observadores e eventuais evoluções em branches paralelas não fazem parte da v1 empacotada.
- **Como se paga:** Reabrir o trabalho pendente após N14, concluir implementação e testes (unitários, integração e E2E), atualizar a [ADR-004](adr/ADR-004-padroes-design.md) e os diagramas em [`docs/ARQUITETURA.md`](ARQUITETURA.md), e submeter via *Pull Request* com revisão por pares e CI verde.
- **Issue:** `#17` (padrão *Observer* da afluência — cenário D da S15; permanece aberta caso não entre até à `v1.0.0`) e restantes itens retidos pelo *code freeze* pós-N14.

### DT-06 — Ausência de autenticação dedicada da loja (controlo «Previsto» do `SEGURANCA.md`)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Como a rota de resgate de vouchers ainda não está exposta (`DT-02`) e a v1 não inclui gestão de contas/terminais, a autenticação presencial do posto da loja foi marcada como **Previsto** em [`docs/SEGURANCA.md`](SEGURANCA.md) (§2 A2 e §3.2).
- **Impacto:** Caso o método `ServicoVouchers.resgatar` venha a ser exposto via API sem este controlo, qualquer cliente externo poderá tentar resgatar códigos de voucher sem autorização de operador da loja (*Elevation of Privilege*).
- **Como se paga:** Implementar credenciais dedicadas para os terminais da loja (ou autenticação OAuth2/OIDC de operador), restringir o endpoint de resgate a esse perfil e auditar cada operação sem expor PII.
- **Issue:** Sem issue (a criar no backlog de segurança v2).

### DT-07 — Ausência de autenticação dedicada dos sensores físicos de sala (controlo «Previsto» do `SEGURANCA.md`)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Não existem sensores físicos/IoT nem rota de telemetria de lotação na v1, pelo que a credenciação de sensores foi adiada como **Previsto** em [`docs/SEGURANCA.md`](SEGURANCA.md) (§2 A3 e §3.2).
- **Impacto:** Sem autenticação mútua ou chave dedicada por dispositivo, um agente externo não autorizado poderia injetar contagens falsas de entradas/saídas e adulterar os níveis de afluência das salas (*Elevation of Privilege* / *Tampering*).
- **Como se paga:** Emitir certificados de cliente (mTLS) ou chaves de API assinadas por dispositivo/sala para os sensores físicos e validar a identidade do sensor antes de atualizar a ocupação no `CalculadorAfluencia`.
- **Issue:** Sem issue (a criar no backlog de segurança v2).

### DT-08 — Ausência de autorização baseada em JWT (controlo «Previsto» do `SEGURANCA.md`)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Na v1 todas as rotas expostas são para visitantes anónimos (`sessao_id` UUID v4), sem separação de papéis em runtime; por isso, a autorização via *JSON Web Token* (JWT) foi registada como **Previsto** em [`docs/SEGURANCA.md`](SEGURANCA.md) (§2 A2/A3 e §3.2).
- **Impacto:** Não existe mecanismo unificado de verificação de *claims* e permissões para separar os perfis de visitante anónimo, sensor de sala e operador de loja numa mesma API.
- **Como se paga:** Introduzir emissão e validação de tokens JWT assinados (com `exp` curto e *claims* de perfil/âmbito) como dependência FastAPI nas rotas privilegiadas de loja (`DT-06`) e sensores (`DT-07`).
- **Issue:** Sem issue (a criar no backlog de segurança v2).

### DT-09 — Ausência de transporte seguro TLS/HTTPS e política CORS restritiva (controlo «Previsto» do `SEGURANCA.md`)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** A v1 corre localmente via Uvicorn em `http://127.0.0.1:8000` para testes e *blind test*, ficando a terminação TLS/HTTPS e a configuração de `CORSMiddleware` registadas como **Previsto** em [`docs/SEGURANCA.md`](SEGURANCA.md) (§3.2).
- **Impacto:** Sem HTTPS, o tráfego em rede real não é cifrado e os browsers móveis bloqueiam o acesso à câmara (leitura de QR Codes) e ao `Service Worker` da PWA, risco já identificado na [ADR-001](adr/ADR-001-arquitetura-camadas-rest.md). Sem política CORS restritiva, qualquer origem web poderia invocar a API aquando da integração *browser*–servidor.
- **Como se paga:** Colocar um *reverse proxy* com TLS/HTTPS (certificados válidos) à frente do Uvicorn em ambiente de demonstração/produção e configurar `CORSMiddleware` em `src/main.py` com lista explícita de origens permitidas carregada via `src/config.py`.
- **Issue:** Sem issue (a criar no backlog de segurança/infraestrutura v2).

---

## 2. Limitações Conhecidas

### DT-10 — *Rate limiting* em memória e apenas por IP (colisão no Wi-Fi do museu)
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** O `LimitadorPedidos` (`src/presentation/rate_limit.py`) guarda janelas deslizantes em memória (`dict[str, deque[float]]`) indexadas por `request.client.host` (ignorando `X-Forwarded-For`), solução minimalista adotada no Marco M5 para proteger as rotas contra *Denial of Service* sem depender de serviços externos.
- **Impacto:** Num cenário real no museu em que todos os visitantes utilizem o Wi-Fi público (atrás do mesmo NAT), todos os telemóveis partilham o mesmo IP público; assim, o limite por omissão (`30` pedidos por minuto) será rapidamente esgotado pelo conjunto dos visitantes, devolvendo `HTTP 429` a utilizadores legítimos. Adicionalmente, o estado em memória perde-se ao reiniciar o processo e não é partilhado entre múltiplos *workers*.
- **Como se paga:** Migrar o contador de pedidos para armazenamento centralizado (ex.: Redis), aplicar limites combinados por `sessao_id`/token de cliente além do IP, e ajustar o comportamento para proxy reverso confiável quando houver terminação TLS (`DT-09`).
- **Issue:** Sem issue (a criar no backlog v2).

### DT-11 — Um voucher por sessão anónima, sem ligação ao bilhete do museu
- **Quadrante de Fowler:** Prudente e Deliberada
- **Porquê:** Para cumprir o RNF-03 (zero dados pessoais de menores) sem existir integração com o sistema de bilhética do MNSR na v1, a tabela `vouchers` (`src/persistence/caca_tesouro_repository.py`) garante unicidade apenas por `sessao_id` (UUID v4 gerado no dispositivo).
- **Impacto:** Um visitante pode reiniciar a sessão (limpar dados do browser, usar navegação privada ou outro telemóvel) para obter um novo UUID v4, repetir a leitura de 3 QR Codes e gerar múltiplos vouchers de 10 % de desconto na loja durante a mesma visita.
- **Como se paga:** Ligar a emissão do voucher a um *token* anónimo derivado do bilhete de entrada (ex.: *hash* criptográfico com *salt* do código do bilhete validado à entrada, sem armazenar nome ou e-mail) e exigir verificação presencial no terminal autenticado da loja (`DT-06`).
- **Issue:** Sem issue (a criar no backlog v2, em articulação com a `#18`).

---

## 3. Recomendações

1. **Curto prazo (pós-v1 / preparação de demonstração integrada):**
   - Expor as rotas REST dos módulos já existentes (`DT-02`) e integrar o padrão *Observer* da afluência retido após o *code freeze* N14 (`DT-05`).
   - Configurar terminação TLS/HTTPS e `CORSMiddleware` restritivo (`DT-09`) antes de qualquer teste em telemóveis reais, desbloqueando câmara e `Service Worker`.
2. **Médio prazo (arquitetura *offline* e segurança de produção):**
   - Desenvolver o cliente PWA e o modo offline sobre `IndexedDB` e `Service Worker` nas issues `#5`, `#6` e `#27` (`DT-01`).
   - Implementar os restantes controlos «Previsto» do [`SEGURANCA.md`](SEGURANCA.md): autenticação da loja (`DT-06`), credenciação de sensores (`DT-07`) e autorização por JWT (`DT-08`), bem como a ligação anónima do voucher ao bilhete (`DT-11`).
3. **Longo prazo (escala e IA em produção):**
   - Substituir o SQLite por PostgreSQL mantendo os protocolos de repositório (`DT-04`) e mover o *rate limiting* para Redis com chave por sessão além do IP para evitar colisões no Wi-Fi do museu (`DT-10`).
   - Implementar o adaptador real de `ClienteRAG` sobre fontes curadas do acervo do MNSR (`DT-03`).