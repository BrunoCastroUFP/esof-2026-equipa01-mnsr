"""Testes end-to-end do limite de pedidos nas rotas da API."""

from unittest.mock import create_autospec
import pytest
from fastapi.testclient import TestClient

from src.business.acervo import RepositorioObras, ServicoAcervo
from src.business.roteiros import ServicoRoteiros
from src.main import app
from src.presentation.dependencias import obter_servico_acervo, obter_servico_roteiros
from src.presentation.rate_limit import LimitadorPedidos, limitador_global


@pytest.fixture(autouse=True)
def limpar_rate_limit():
    limitador_global.limpar()
    yield
    limitador_global.limpar()


@pytest.fixture(name="client_mocked")
def fixture_client_mocked():
    repo_obras = create_autospec(RepositorioObras, instance=True)
    repo_obras.listar_todas.return_value = []

    app.dependency_overrides[obter_servico_acervo] = lambda: ServicoAcervo(repo_obras)
    app.dependency_overrides[obter_servico_roteiros] = lambda: ServicoRoteiros(repo_obras)
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("metodo", "url", "payload"),
    [
        ("GET", "/api/obras", None),
        ("POST", "/api/roteiros", {"tempo": 30}),
        ("POST", "/api/desafios/validar", {}),
        ("POST", "/api/assistente/perguntas", {}),
    ],
)
def test_rotas_devolvem_429_com_retry_after_e_ignoram_x_forwarded_for(
    client_mocked, monkeypatch, metodo, url, payload
):
    tempo_atual = [500.0]
    limitador_teste = LimitadorPedidos(
        max_pedidos=2,
        janela_segundos=60,
        relogio=lambda: tempo_atual[0],
    )
    monkeypatch.setattr("src.presentation.rate_limit.limitador_global", limitador_teste)

    for _ in range(2):
        resp = client_mocked.request(metodo, url, json=payload)
        assert resp.status_code != 429

    # 3.º pedido excede o limite -> 429 com Retry-After
    bloqueado = client_mocked.request(metodo, url, json=payload)
    assert bloqueado.status_code == 429
    assert "Retry-After" in bloqueado.headers
    assert int(bloqueado.headers["Retry-After"]) > 0

    # Tentar enganar com X-Forwarded-For falso tem de continuar a dar 429
    spoofed = client_mocked.request(
        metodo,
        url,
        json=payload,
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert spoofed.status_code == 429