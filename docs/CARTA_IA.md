# Carta de Uso Responsável de IA — Equipa 01

**Projeto:** App MNSR Digital

## Objetivo
O enunciado do projeto (secção 6) permite o uso de ferramentas de IA generativa, desde que com responsabilidade humana e total transparência

## Compromissos
1. **Responsabilidade.** Somos 100 % responsáveis por tudo o que entra no repositório, tenha sido feito por nós ou com ajuda de IA
2. **Compreensão.** Só integramos código, testes ou documentos que qualquer elemento da equipa consiga explicar
3. **Verificação.** Tudo o que a IA gera passa pelos mesmos testes, linter, pipeline de CI e revisão por um colega que o resto do código
4. **Registo.** Cada uso relevante de IA fica registado em `docs/AI_LOG.md`
5. **Factos confirmados.** O assistente responde sobre o acervo com base em fontes verificáveis e apresenta a fonte quando disponível. Se não encontrar informação suficiente, diz claramente que não sabe, em vez de inventar ou completar a resposta por suposição.
6. **Privacidade e segredos.** Não introduzimos dados pessoais, credenciais, chaves, segredos ou informação confidencial nos prompts, no código ou nos registos. Usamos apenas os dados estritamente necessários e identificadores anónimos nas sessões.
7. **Dependências.** Antes de adotar uma dependência sugerida por IA, avaliamos a sua necessidade, licença, manutenção e riscos conhecidos. Fixamos a versão e revemos a dependência como qualquer outra alteração ao projeto.
8. **Aprendizagem.** Usamos IA como apoio à aprendizagem: analisamos criticamente as sugestões, confirmamos que compreendemos as decisões e conseguimos explicar e manter o resultado sem depender da ferramenta.

## Zonas de uso
As zonas dizem o que cada um pode fazer com IA. Em todas valem os compromissos acima e o registo no `docs/AI_LOG.md`.

| Zona | Usos | Condição |
| --- | --- | --- |
| 🟢 **Verde:** permitido | Corrigir gramática e formatação; explicar conceitos, erros e o enunciado; pedir ideias e exemplos | Ler e confirmar o resultado antes de o usar |
| 🟡 **Amarela:** permitido com validação | Gerar código, testes, SQL, configuração do CI, ADRs, diagramas e textos sobre o acervo; sugerir dependências | Um elemento da equipa revê e sabe explicar o resultado, corre `python -m scripts.verificar` e um colega aprova o PR. Se a mesma IA escreveu o código e os testes, introduzem-se erros de propósito para confirmar que os testes os apanham. Os factos sobre obras confirmam-se na fonte |
| 🔴 **Vermelha:** proibido | Pôr nos prompts dados pessoais, chaves, tokens ou códigos de voucher; integrar código que ninguém sabe explicar; inventar validações, fontes ou resultados de testes; deixar a IA aprovar ou juntar PRs; esconder o uso de IA | Sem exceções |

## Assinaturas
A aprovação deste Pull Request por cada elemento da equipa vale como a sua assinatura digital desta Carta. As aprovações ficam registadas no GitHub.

| Elemento | Número |
| --- | --- |
| Bruno Castro | 2024118435 |
| Filipe Silva | 2024118471 |
| Rayssa Santos | 2024118083 |
| Tiago Chousal | 2024116801 |
