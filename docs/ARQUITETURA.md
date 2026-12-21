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
### US-03 (Assistente de IA — resposta baseada no acervo; fluxo previsto)

```mermaid
sequenceDiagram
  autonumber
  actor Visitante
  participant UI as AssistenteView (Apresentação)
  participant API as AssistenteController (Apresentação)
  participant Srv as ServicoAssistenteIA (Negócio)
  participant RAG as ClienteRAG
  participant Acervo as Fontes verificáveis do acervo

  Visitante->>UI: Faz uma pergunta sobre uma obra
  UI->>API: Envia pergunta e UUID v4 anónimo da sessão
  API->>Srv: obter_informacao(sessao_id, pergunta)
  Srv->>RAG: consultar(pergunta, histórico da sessão)
  RAG->>Acervo: Procurar informação relevante
  alt Existe fonte suficiente
    Acervo-->>RAG: Excerto(s) e referência(s)
    RAG-->>Srv: Resposta fundamentada e fontes
    Srv-->>API: Resposta e fontes
    API-->>UI: 200 (resposta e fontes)
    UI-->>Visitante: Apresenta a resposta com as fontes
  else Não existe fonte suficiente
    Acervo-->>RAG: Nenhuma fonte relevante
    RAG-->>Srv: "Não sei responder com a informação disponível."
    Srv-->>API: Resposta sem especulação
    API-->>UI: 200 (resposta sem fonte)
    UI-->>Visitante: Informa que não sabe
  end
```
---
