# Estudo A/B — Pesquisa de Obras por Autor (Issue #64)

**Contexto:** Ficha 12 e Guia Curricular (PL 06) — Decisão D6.  
**Funcionalidade:** Pesquisa de obras por autor (`GET /api/obras?autor=...`), com SQL parametrizado (`WHERE autor = ?`) e validação de tamanho máximo do campo `autor`.  
**Critério comum:** Ambas as implementações passaram os cenários BDD e os testes escritos manualmente antes da implementação.

## Tabela Comparativa (Ficha 12)

| Métrica | Dupla A — Sem IA (Blocos A e C) | Dupla B — Com IA (Blocos B e D) |
| --- | --- | --- |
| **Branch** | `feat/64-pesquisa-autor-sem-ia` | `feat/64-pesquisa-autor-com-ia` |
| **Tempo gasto (min)** | `<preencher tempo real>` | `<preencher tempo real>` |
| **Linhas alteradas / adicionadas (`src/` e `tests/`)** | `<preencher via git diff --stat main...HEAD>` | `<preencher via git diff --stat main...HEAD>` |
| **Cobertura de testes (`%`)** | `<preencher com saída do pytest --cov>` | `<preencher com saída do pytest --cov>` |
| **Pontuação Pylint (`src/`)** | `<preencher com saída do pylint>` | `<preencher com saída do pylint>` |
| **Defeitos encontrados na revisão** | `<listar defeitos ou 0>` | `<listar defeitos ou 0>` |

## Análise da Revisão e Decisão
- **Defeitos identificados na Dupla A:** `<descrever o que foi detetado no PR/revisão>`
- **Defeitos identificados na Dupla B:** `<descrever o que foi detetado no PR/revisão>`
- **Versão integrada na `main`:** `<indicar qual das duas branches foi escolhida para merge e justificar com base na clareza, cobertura, simplicidade e ausência de defeitos>`