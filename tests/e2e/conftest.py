"""Configuração comum aos testes e2e."""

import pytest

from src.presentation.rate_limit import limitador_global


@pytest.fixture(autouse=True)
def limpar_limite_de_pedidos():
    # Todos os testes usam o mesmo IP: sem isto partilhavam os 30 pedidos por minuto
    limitador_global.limpar()
    yield
    limitador_global.limpar()
