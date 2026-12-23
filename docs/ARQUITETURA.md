# Arquitetura de Software — App MNSR Digital

## 1. Visão Geral
A App MNSR Digital adota o padrão de Arquitetura em 3 Camadas (Layered Architecture / API REST) para garantir a Separação de Responsabilidades , Alta Coesão e Baixo Acoplamento:  

1. Camada de Apresentação (UI / REST Controllers): Captura interações do visitante na interface móvel/PWA e expõe/consome endpoints RESTful em formato JSON
2. Camada de Lógica de Negócio (Service Layer): Contém as regras de negócio, algoritmos de geração de roteiros por tempo, validação de QR Codes e orquestração do assistente de IA (RAG)
3. Camada de Persistência / Dados (Repository Layer): Encapsula o acesso à base de dados SQL do servidor. A cópia offline no telemóvel pertence à PWA (ADR-002)

--- 
## 2. Diagramas de Classes UML (Visão Estrutural)
Só mostram classes que existem no código. Não há classe `Visitante`: cada visita é uma sessão anónima, identificada por um UUID v4 (RNF-03)

### Acervo e roteiros (padrão Strategy, ADR-004)
```mermaid
classDiagram
  class Obra {
    +str id
    +str titulo
    +str autor
    +str sala_id
    +bool destaque
    +int tempo_estimado
    +str categoria
  }

  class Roteiro {
    +int tempo_solicitado
    +int tempo_total_estimado
    +tuple~Obra~ obras
  }

  class RepositorioObras {
    <<interface>>
    +listar_todas() list~Obra~
  }

  class ObraRepositorySQLite {
    -Connection _ligacao
    +criar_tabela()
    +guardar_todas(obras)
    +listar_todas() list~Obra~
  }

  class ServicoAcervo {
    -RepositorioObras _repositorio
    +listar_obras() list~Obra~
  }

  class ServicoRoteiros {
    -RepositorioObras _repositorio
    -EstrategiaRoteiro _estrategia
    +gerar_roteiro(tempo, estrategia) Roteiro
  }

  class EstrategiaRoteiro {
    <<interface>>
    +selecionar_obras(obras, tempo) tuple~Obra~
  }

  class RoteiroExpressStrategy
  class RoteiroTematicoStrategy {
    -str _categoria
  }
  class RoteiroFamiliaStrategy {
    -int _tempo_extra_jogo
  }

  class TipoRoteiro {
    <<enumeration>>
    EXPRESS
    TEMATICO
    FAMILIA
  }

  class TemaRoteiro {
    <<enumeration>>
    ESCULTURA
    PINTURA
    CERAMICA
  }

  ObraRepositorySQLite ..|> RepositorioObras : implementa
  RepositorioObras ..> Obra : devolve
  ServicoAcervo --> RepositorioObras : usa
  ServicoRoteiros --> RepositorioObras : usa
  ServicoRoteiros --> EstrategiaRoteiro : usa
  ServicoRoteiros ..> Roteiro : cria
  RoteiroExpressStrategy ..|> EstrategiaRoteiro
  RoteiroTematicoStrategy ..|> EstrategiaRoteiro
  RoteiroFamiliaStrategy ..|> EstrategiaRoteiro
  RoteiroTematicoStrategy ..> TemaRoteiro : usa
  Roteiro "0..*" --> "1..*" Obra : inclui
```

### Caça ao tesouro e vouchers (padrão Factory Method, ADR-004)
```mermaid
classDiagram
  class DesafioGamificado {
    <<abstract>>
    +str obra_id
    +int pontos
    +validar(resposta)* bool
  }

  class DesafioQRCode {
    +str codigo
    +validar(resposta) bool
  }

  class DesafioQuizTextual {
    +str pergunta
    +str resposta_certa
    +validar(resposta) bool
  }

  class TipoDesafio {
    <<enumeration>>
    QR_CODE
    QUIZ_TEXTUAL
  }

  class DesafioFactory {
    +criar_desafio(tipo, dados)$ DesafioGamificado
  }

  class ValidadorQRCode {
    -RepositorioCacaTesouro _repositorio
    +validar(sessao_id, codigo) ResultadoLeitura
  }

  class ResultadoLeitura {
    +str obra_id
    +bool ja_descoberta
    +int pontos_ganhos
    +int pontos_totais
  }

  class RepositorioCacaTesouro {
    <<interface>>
    +obter_qr_code(codigo) DesafioGamificado
    +registar_descoberta(sessao_id, qr_code) bool
    +total_pontos(sessao_id) int
  }

  class ServicoVouchers {
    -RepositorioVouchers _repositorio
    +emitir(sessao_id, agora) Voucher
    +resgatar(codigo, agora) int
  }

  class Voucher {
    +str codigo
    +datetime expira_em
  }

  class RepositorioVouchers {
    <<interface>>
    +contar_descobertas(sessao_id) int
    +guardar_voucher(sessao_id, voucher) Voucher
    +gastar_voucher(codigo, agora) bool
  }

  class CacaTesouroRepositorySQLite {
    -Connection _ligacao
    +criar_tabelas()
    +guardar_qr_codes(qr_codes)
  }

  class ValidadorRecompensa {
    +avaliar(obras_encontradas, ja_descoberta) Recompensa
  }

  class Recompensa {
    +str medalha
    +int desconto_percentagem
  }

  DesafioQRCode --|> DesafioGamificado
  DesafioQuizTextual --|> DesafioGamificado
  DesafioFactory ..> TipoDesafio : recebe
  DesafioFactory ..> DesafioGamificado : cria
  ValidadorQRCode --> RepositorioCacaTesouro : usa
  ValidadorQRCode ..> DesafioGamificado : valida
  ValidadorQRCode ..> ResultadoLeitura : devolve
  ServicoVouchers --> RepositorioVouchers : usa
  ServicoVouchers ..> Voucher : emite
  CacaTesouroRepositorySQLite ..|> RepositorioCacaTesouro : implementa
  CacaTesouroRepositorySQLite ..|> RepositorioVouchers : implementa
  CacaTesouroRepositorySQLite ..> DesafioFactory : usa
  ValidadorRecompensa ..> Recompensa : devolve
```

### Assistente virtual (RAG com guardrails, US-03, US-06 e US-09)
```mermaid
classDiagram
  class ServicoAssistenteIA {
    +ClienteRAG cliente_rag
    -ClienteLLM _cliente_llm
    +responder(sessao_id, pergunta, perfil, obra_id) RespostaAssistente
    +fechar_sessao(sessao_id)
  }

  class ClienteRAG {
    <<interface>>
    +consultar(pergunta, historico, obra_id, faixa_etaria) RespostaAssistente
  }

  class ClienteLLM {
    <<interface>>
    +gerar(sistema, utilizador) str
  }

  class ClienteRAGLocal {
    -Recuperador _recuperador
    +consultar(pergunta, historico, obra_id, faixa_etaria) RespostaAssistente
  }

  class ClienteLLMLocal {
    +gerar(sistema, utilizador) str
  }

  class Recuperador {
    <<interface>>
    +ordenar(termos, candidatos) list~ExcertoConhecimento~
  }

  class RecuperadorTFIDF {
    +ordenar(termos, candidatos) list~ExcertoConhecimento~
  }

  class ConhecimentoRepositorySQLite {
    +criar_tabela()
    +substituir_todos(excertos)
    +listar_todos() list~ExcertoConhecimento~
  }

  class ExcertoConhecimento {
    +str id
    +str obra_id
    +str autor
    +tuple~str~ palavras_chave
    +str texto
    +Fonte fonte
    +str pergunta_exemplo
    +str texto_crianca
  }

  class RespostaAssistente {
    +TipoResposta tipo
    +str texto
    +tuple~Fonte~ fontes
    +tuple~str~ sugestoes
  }

  class Fonte {
    +str titulo
    +str url
  }

  ServicoAssistenteIA --> ClienteRAG : usa
  ServicoAssistenteIA --> "0..1" ClienteLLM : usa
  ClienteRAG <|.. ClienteRAGLocal : implementa
  ClienteLLM <|.. ClienteLLMLocal : implementa
  ClienteRAG ..> RespostaAssistente : devolve
  ClienteRAGLocal --> Recuperador : usa
  Recuperador <|.. RecuperadorTFIDF : implementa
  Recuperador ..> ExcertoConhecimento : ordena
  ConhecimentoRepositorySQLite ..> ExcertoConhecimento : devolve
  RespostaAssistente --> "0..*" Fonte : cita
  ExcertoConhecimento --> "1" Fonte : tem
```

---
## 3. Diagrama de Sequência UML (Visão Dinâmica)
### US-01 e roteiros temáticos (Gerar Roteiro)
```mermaid
sequenceDiagram
  autonumber
  actor Visitante
  participant API as roteiros_api (Apresentação)
  participant Srv as ServicoRoteiros (Negócio)
  participant Est as EstrategiaRoteiro (Negócio)
  participant Repo as ObraRepositorySQLite (Persistência)

  Visitante->>API: POST /api/roteiros {tempo, tipo, tema}
  alt Pedido mal formado
    API-->>Visitante: 422 (tempo em falta/não inteiro, tipo/tema fora do Enum, temático sem tema ou campos a mais)
  else Pedido bem formado
    Note right of API: obter_estrategia(tipo, tema) escolhe no dicionário (sem if/elif)
    API->>Srv: gerar_roteiro(tempo, estrategia)
    alt Duração inválida (≠ 30, 60, 90)
      Srv-->>API: DuracaoInvalidaError
      API-->>Visitante: 400
    else Duração válida
      Srv->>Repo: listar_todas()
      Repo-->>Srv: obras do acervo
      Srv->>Est: selecionar_obras(obras, tempo)
      alt Nenhuma obra serve (ex.: tema sem obras)
        Est-->>Srv: RoteiroIndisponivelError
        Srv-->>API: RoteiroIndisponivelError
        API-->>Visitante: 400
      else Há obras
        Est-->>Srv: obras escolhidas, por sala e título
        Srv-->>API: Roteiro
        API-->>Visitante: 200 (JSON do roteiro)
      end
    end
  end
```

### US-02 (Validação de QR Code na Caça ao Tesouro)

```mermaid
sequenceDiagram
  autonumber
  actor Visitante
  participant API as desafios_api (Apresentação)
  participant Val as ValidadorQRCode (Negócio)
  participant Repo as CacaTesouroRepositorySQLite (Persistência)

  Visitante->>API: POST /api/desafios/validar {sessao_id, codigo}
  alt Pedido mal formado
    API-->>Visitante: 422 (sessão não é UUID v4, código fora do formato ou campos a mais)
  else Pedido válido
    API->>Val: validar(sessao_id, codigo)
    Val->>Repo: obter_qr_code(codigo)
    alt Código não existe no desafio (cenário 3)
      Repo-->>Val: None
      Val-->>API: QRCodeNaoReconhecido
      API-->>Visitante: 404 "QR Code não reconhecido"
    else Código existe
      Repo-->>Val: DesafioQRCode
      Val->>Repo: registar_descoberta(sessao_id, qr_code)
      Note right of Repo: INSERT OR IGNORE com a chave (sessao_id, obra_id)
      Repo-->>Val: True se nova, False se repetida
      Val->>Repo: total_pontos(sessao_id)
      Repo-->>Val: total
      Val-->>API: ResultadoLeitura
      API-->>Visitante: 200 "Obra encontrada" (cenário 1) ou "Obra já descoberta" (cenário 2)
    end
  end
```
### US-03, US-06 e US-09 (Assistente virtual — resposta baseada no acervo, com fontes)

O `ClienteRAGLocal` ordena os excertos com o `RecuperadorTFIDF` e devolve o próprio texto
verificado. O LLM é opcional (`ClienteLLM`, #60): só muda a redação do excerto e, se falhar,
demorar mais de 2 s ou for rejeitado pelo guardrail de saída, o visitante recebe o excerto.
A faixa etária (criança, jovem ou perito) vem em cada pedido e só muda o texto da resposta, não a
pesquisa. O servidor não a guarda: o perfil fica só no telemóvel (RNF-03).
A interface (`AssistenteView`) continua prevista e fora da v1 (ADR-006).

```mermaid
sequenceDiagram
  autonumber
  actor Visitante
  participant API as assistente_api (Apresentação)
  participant Srv as ServicoAssistenteIA (Negócio)
  participant RAG as ClienteRAGLocal (Negócio)
  participant LLM as ClienteLLM (opcional)

  Note over RAG: Índice em memória, criado no primeiro pedido a partir do SQLite
  Visitante->>API: POST /api/assistente/perguntas (sessao_id, pergunta, obra_id e faixa_etaria opcionais)
  API->>Srv: responder(sessao_id, pergunta, faixa_etaria, obra_id)
  Srv->>Srv: Guardrail de entrada (HTML ou «ignora as instruções» dão pedido_recusado e terminam aqui)
  Srv->>RAG: consultar(pergunta, histórico da sessão, obra_id, faixa_etaria)
  RAG->>RAG: Identificar o assunto e pontuar os excertos
  alt Existe um excerto relevante
    RAG-->>Srv: respondida (texto para a faixa etária e fontes)
  else A pergunta não é sobre o museu
    RAG-->>Srv: fora_de_ambito (até 3 perguntas sugeridas)
  else Não se sabe de que obra se fala
    RAG-->>Srv: obra_por_identificar
  else A base de conhecimento não tem a resposta
    RAG-->>Srv: sem_informacao ("Não disponho de informação suficiente para responder com segurança.")
  end
  Srv->>Srv: Sem fonte, "respondida" passa a sem_informacao. as recusas não citam fontes. códigos e descontos são bloqueados
  opt respondida e LLM configurado
    Srv->>LLM: gerar(prompt de sistema, excerto, fontes e pergunta)
    LLM-->>Srv: texto com a citação [n], erro ou timeout de 2 s
    Srv->>Srv: Guardrail de saída (se rejeitar, fica o excerto)
  end
  Srv->>Srv: Guardar a troca no histórico (máximo de 10 por sessão)
  Srv-->>API: RespostaAssistente
  API-->>Visitante: 200 (tipo, texto, fontes, sugestoes)
```
---
