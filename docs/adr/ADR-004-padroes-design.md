# ADR-004: Padrões de desenho GoF
- **Estado:** Aceite
- **Data:** 2026-12-11
- **Decisores:** Equipa 01

## Contexto
- Os roteiros passaram de uma regra (tempo disponível) para três: express, temático e para famílias
- A caça ao tesouro passou a ter dois tipos de desafio: QR Code e quiz textual
- Cada padrão traz mais classes, por isso só o usamos onde já há pelo menos duas variantes
- O Observer da afluência (US-07) entra nesta ADR no PR da #17, junto com o código

## Alternativas consideradas
**Roteiros**
1. **`if/elif` dentro do `ServicoRoteiros`:** um ramo para cada tipo de roteiro.
Rejeitada: cada tipo novo obrigava a mudar o serviço e a voltar a testar os outros.
2. **Uma função por tipo de roteiro:** menos código do que classes.
Rejeitada: `RoteiroTematicoStrategy` e `RoteiroFamiliaStrategy` guardam configuração (a categoria e o tempo extra do jogo), que fica mais clara num construtor.
3. **Strategy:** cada forma de escolher obras é uma classe com o mesmo método (`selecionar_obras`), escolhida a partir do `TipoRoteiro` por um dicionário.
Escolhida: o `ServicoRoteiros` só conhece a interface `EstrategiaRoteiro` e não precisa de ser alterado quando surge uma estratégia nova (OCP).

**Desafios**
1. **Criar cada classe diretamente onde é precisa:** o mais simples.
Rejeitada: o repositório e o script de carga tinham de saber que classe usar, e mudavam os dois se isso mudasse.
2. **Factory Method clássico:** uma subclasse da fábrica para cada tipo de desafio.
Rejeitada: eram mais duas classes só para chamar um construtor.
3. **Factory Method parametrizado:** um só método, que recebe o tipo e escolhe a classe numa tabela.
Escolhida: é a forma pedida na ficha 11 e a escolha fica num só sítio.

## Decisão
- **Strategy:** `RoteiroExpressStrategy`, `RoteiroTematicoStrategy` e `RoteiroFamiliaStrategy` cumprem o protocolo `EstrategiaRoteiro` (`selecionar_obras(obras, tempo)`). A escolha pelo `TipoRoteiro` faz-se através do dicionário `ESTRATEGIAS_ROTEIRO` em `obter_estrategia`, sem cadeias de `if/elif`.
- **Diferenças em relação à ficha 11:** o `ServicoRoteiros` aceita a estratégia quer no construtor quer em `gerar_roteiro`, porque na API REST a estratégia muda de pedido para pedido. Não há `calcularTempo()`, porque o total é a soma dos tempos das obras escolhidas.
- **Factory Method:** `DesafioFactory.criar_desafio(tipo, dados)` cria um `DesafioQRCode` ou um `DesafioQuizTextual`. O `ValidadorQRCode` só conhece `DesafioGamificado`.
- **Segurança:** `tipo` (`TipoRoteiro`) e `tema` (`TemaRoteiro`) vêm de listas fechadas (`Enum`) validadas logo no `PedidoRoteiro` (com `extra="forbid"`, devolvendo `422` apenas para pedidos mal formados). Nenhuma classe é escolhida a partir do texto do cliente com `eval` ou `getattr`.

## Consequências
- **Positivas:** um roteiro novo não muda o `ServicoRoteiros` e um desafio novo não muda o `ValidadorQRCode` (OCP); cada classe testa-se isolada
- **Negativas:** há mais classes e mais um salto para seguir o código; um tipo novo continua a obrigar a mudar o dicionário `ESTRATEGIAS_ROTEIRO` ou a tabela da `DesafioFactory`
- **Riscos:** sobre-engenharia. Hoje a app só cria QR Codes; o quiz tem testes, mas não tem rota. Aceitamos este custo porque o enunciado prevê mais tipos de desafio
