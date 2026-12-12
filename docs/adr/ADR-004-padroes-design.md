# ADR-004: Padrões de desenho GoF
- **Estado:** Aceite
- **Data:** 2026-12-11
- **Decisores:** Equipa 01

## Contexto
- Os roteiros passaram de uma regra (tempo disponível) para três: normal, temático e para famílias
- A caça ao tesouro passou a ter dois tipos de desafio: QR Code e quiz textual
- Cada padrão traz mais classes, por isso só o usamos onde já há pelo menos duas variantes
- O Observer da afluência junta-se a esta ADR quando o código estiver na `main`

## Alternativas consideradas
**Roteiros**
1. **`if/elif` dentro do `ServicoRoteiros`:** um ramo para cada tipo de roteiro.
Rejeitada: cada tipo novo obrigava a mudar o serviço e a voltar a testar os outros.
2. **Uma função por tipo de roteiro:** menos código do que classes.
Rejeitada: as estratégias guardam configuração (a categoria e o tempo extra do jogo), que fica mais clara num construtor.
3. **Strategy:** cada forma de escolher obras é uma classe com o mesmo método.
Escolhida: o `ServicoRoteiros` só conhece a interface `EstrategiaRoteiro`.

**Desafios**
1. **Criar cada classe diretamente onde é precisa:** o mais simples.
Rejeitada: o repositório e o script de carga tinham de saber que classe usar, e mudavam os dois se isso mudasse.
2. **Factory Method clássico:** uma subclasse da fábrica para cada tipo de desafio.
Rejeitada: eram mais duas classes só para chamar um construtor.
3. **Factory Method parametrizado:** um só método, que recebe o tipo e escolhe a classe numa tabela.
Escolhida: é a forma pedida na ficha 11 e a escolha fica num só sítio.

## Decisão
- **Strategy:** `EstrategiaRoteiroNormal`, `EstrategiaRoteiroTematico` e `EstrategiaRoteiroFamilias` cumprem `EstrategiaRoteiro`. A função `obter_estrategia` escolhe uma pelo tema e pelo perfil
- **Diferenças em relação à ficha 11:** a estratégia entra no `gerar_roteiro`, e não no construtor, porque muda de pedido para pedido. Não há `calcularTempo()`, porque o total é a soma dos tempos das obras escolhidas
- **Factory Method:** `DesafioFactory.criar_desafio(tipo, dados)` cria um `DesafioQRCode` ou um `DesafioQuizTextual`. O `ValidadorQRCode` só conhece `DesafioGamificado`
- **Segurança:** o tema, o perfil e o tipo de desafio vêm de listas fechadas, e um valor desconhecido dá erro. Nenhuma classe é escolhida a partir do texto do cliente com `eval` ou `getattr`

## Consequências
- **Positivas:** um roteiro novo não muda o `ServicoRoteiros` e um desafio novo não muda o `ValidadorQRCode` (OCP); cada classe testa-se isolada
- **Negativas:** há mais classes e mais um salto para seguir o código; um tipo novo continua a obrigar a mudar a `obter_estrategia` ou a tabela da `DesafioFactory`
- **Riscos:** sobre-engenharia. Hoje a app só cria QR Codes; o quiz tem testes, mas não tem rota. Aceitamos este custo porque o enunciado prevê mais tipos de desafio
