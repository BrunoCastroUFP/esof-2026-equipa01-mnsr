import sqlite3
import uuid
from unittest.mock import create_autospec
import pytest
from fastapi.testclient import TestClient

from src.business.acervo import RepositorioObras, ServicoAcervo
from src.business.caca_tesouro import RepositorioCacaTesouro, ValidadorQRCode
from src.business.roteiros import ServicoRoteiros
from src.main import app
from src.presentation.dependencias import (
    obter_servico_acervo,
    obter_servico_roteiros,
    obter_validador_qr_code,
)

@pytest.fixture(name="mocks_repos")
def fixture_mocks_repos():
    repo_obras = create_autospec(RepositorioObras, instance=True)
    repo_obras.listar_todas.return_value = []
    repo_qr = create_autospec(RepositorioCacaTesouro, instance=True)
    repo_qr.obter_qr_code.return_value = None

    app.dependency_overrides[obter_servico_acervo] = lambda: ServicoAcervo(repo_obras)
    app.dependency_overrides[obter_servico_roteiros] = lambda: ServicoRoteiros(repo_obras)
    app.dependency_overrides[obter_validador_qr_code] = lambda: ValidadorQRCode(repo_qr)
    yield repo_obras, repo_qr
    app.dependency_overrides.clear()

def test_todas_rotas_devolvem_correlation_id(mocks_repos):
    client = TestClient(app)
    r1 = client.get("/api/obras")
    r2 = client.post("/api/roteiros", json={"tempo":30})
    r3 = client.post(
        "/api/desafios/validar",
        json={"sessao_id": str(uuid.uuid4()), "codigo": "MNSR-123456"},
    )
    for resp in (r1, r2, r3):
        cid = resp.headers.get("X-Correlation-ID")
        assert cid is not None
        assert uuid.UUID(cid)

def test_correlation_id_externo_valido_mantido_e_invalido_substituido(mocks_repos):
    client = TestClient(app)
    uuid_externo = str(uuid.uuid4())

    r_valido = client.get("/api/obras", headers={"X-Correlation-ID": uuid_externo})
    assert r_valido.headers["X-Correlation-ID"] == uuid_externo

    r_invalido = client.get("/api/obras", headers={"X-Correlation-ID": "lixo-123456"})
    novo_cid = r_invalido.headers["X-Correlation-ID"]
    assert novo_cid != "lixo-123456"
    assert uuid.UUID(novo_cid).version == 4

def test_correlation_id_que_nao_e_uuid_v4_e_substituido(mocks_repos):
    uuid_v1 = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"

    resposta = TestClient(app).get("/api/obras", headers={"X-Correlation-ID": uuid_v1})

    assert resposta.headers["X-Correlation-ID"] != uuid_v1
    assert uuid.UUID(resposta.headers["X-Correlation-ID"]).version == 4

def test_erro_base_dados_devolve_503_e_loga_error_json(mocks_repos, caplog):
    repo_obras, _ = mocks_repos
    repo_obras.listar_todas.side_effect = sqlite3.OperationalError("Falha interna SQL")

    with caplog.at_level("ERROR"):
        resposta = TestClient(app).get("/api/obras")

    assert resposta.status_code == 503
    assert resposta.json() == {"detail": "Serviço temporariamente indisponível"}

    erros = [registo for registo in caplog.records if registo.levelname == "ERROR"]
    assert len(erros) >= 1
    assert "Falha de comunicação com a base de dados" in erros[-1].getMessage()
