"""Testes unitários para o limitador de pedidos em memória"""

import pytest
from fastapi import HTTPException

from src.presentation.rate_limit import LimitadorPedidos


def test_permite_pedidos_ate_ao_limite():
    tempo_atual = [100.0]
    limitador = LimitadorPedidos(max_pedidos=3, janela_segundos=60, relogio=lambda: tempo_atual[0])

    for _ in range(3):
        limitador.verificar("192.168.1.10")


def test_bloqueia_com_429_e_retry_after_ao_exceder_limite():
    tempo_atual = [100.0]
    limitador = LimitadorPedidos(max_pedidos=2, janela_segundos=60, relogio=lambda: tempo_atual[0])

    limitador.verificar("192.168.1.10")
    tempo_atual[0] = 110.0
    limitador.verificar("192.168.1.10")

    tempo_atual[0] = 115.0
    with pytest.raises(HTTPException) as erro:
        limitador.verificar("192.168.1.10")

    assert erro.value.status_code == 429
    assert erro.value.headers is not None
    assert "Retry-After" in erro.value.headers
    assert int(erro.value.headers["Retry-After"]) > 0


def test_desbloqueia_apos_janela_de_tempo_sem_sleep():
    tempo_atual = [100.0]
    limitador = LimitadorPedidos(max_pedidos=1, janela_segundos=60, relogio=lambda: tempo_atual[0])

    limitador.verificar("192.168.1.10")
    with pytest.raises(HTTPException):
        limitador.verificar("192.168.1.10")

    # Avança o relógio 60 segundos sem usar sleep
    tempo_atual[0] = 160.0
    limitador.verificar("192.168.1.10")


def test_contabiliza_ips_de_forma_independente():
    tempo_atual = [100.0]
    limitador = LimitadorPedidos(max_pedidos=1, janela_segundos=60, relogio=lambda: tempo_atual[0])

    limitador.verificar("10.0.0.1")
    limitador.verificar("10.0.0.2")

    with pytest.raises(HTTPException):
        limitador.verificar("10.0.0.1")
