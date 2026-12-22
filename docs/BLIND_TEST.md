# Relatório de Blind Test — App MNSR Digital

- **Versão testada:** `v1.0.0-rc.1`
- **Equipa parceira (quem testou):** <Equipa XX — Nomes>
- **Data:** <AAAA-MM-DD>
- **Sistema operativo / versão Python:** <ex.: Windows 11 / Python 3.14.x ou macOS / Linux>
- **Condições:** pasta vazia, seguindo apenas o `README.md`, sem explicações de viva voz.

## Etapas testadas

| Etapa | Resultado | Observações |
| --- | --- | --- |
| Clone e `git checkout tags/v1.0.0-rc.1` | ⬜ Passou / Falhou | |
| Criação do `.venv` e `pip install -r requirements.txt` | ⬜ Passou / Falhou | |
| `scripts.carregar_acervo` e `scripts.carregar_desafio` | ⬜ Passou / Falhou | |
| Testes, cobertura ≥ 80 %, `pylint` e `pip-audit` | ⬜ Passou / Falhou | |
| Arranque da API (`uvicorn`) e pedidos no `/docs` | ⬜ Passou / Falhou | |

## Problemas encontrados (`blind-test-bug`)

| Issue | Descrição do bloqueio / falha | Correção aplicada (PR / commit) | Estado |
| --- | --- | --- | --- |
| `#__` | | | Fechada / Explicada |

## Reteste (se houve `v1.0.0-rc.2`)
- **Versão retestada:** `v1.0.0-rc.2`
- **Data:** <AAAA-MM-DD>
- **Resultado:** <confirmar se todos os passos passaram numa pasta limpa>