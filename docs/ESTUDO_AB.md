# Estudo A/B — Pesquisa de Obras por Autor (Issue #64)

**Contexto:** Ficha 12 e Guia Curricular (PL 06) — Decisão D6.  
**Funcionalidade:** Pesquisa de obras por autor (`GET /api/obras?autor=...`), com SQL parametrizado (`WHERE autor = ?`) e validação de tamanho máximo do campo `autor`.  
**Critério comum:** Ambas as implementações passaram os cenários BDD e os testes escritos manualmente antes da implementação.

## Tabela Comparativa (Ficha 12)

| Métrica | Dupla A — Sem IA (Blocos A e C)     | Dupla B — Com IA (Blocos B e D) |
| --- |-------------------------------------|-------------------------|
| **Branch** | `feat/64-pesquisa-autor-sem-ia`     | `feat/64-pesquisa-autor-com-ia` |
| **Tempo gasto (min)** | `37:52`                             | `06:30`                 |
| **Linhas alteradas / adicionadas (`src/` e `tests/`)** | `3 files changed, 33 insertions(+)` | `11 files changed, 196 insertions(+)<br/>` |
| **Cobertura de testes (`%`)** | `98.54` *(133 passed, 10 failed)`   | `98.54`       |
| **Pontuação Pylint (`src/`)** | `10.00`                             | `10.00`            |
| **Defeitos encontrados na revisão** | `2`                                 | `0`                     |

## Análise da Revisão e Decisão
- **Defeitos identificados na Dupla A:** `ObraRepositorySQLite`/`RepositorioObras` usou `pesquisar_por_autor` em vez de `listar_por_autor` — 9 falhas; `GET /api/obras?autor=%20%20%20` devolveu `400` em vez de `422` — 1 falha
- **Defeitos identificados na Dupla B:** `Nenhum.`
- **Versão integrada na `main`:** `Versão com IA.`