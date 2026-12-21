import time
from unittest.mock import create_autospec
import pytest
from fastapi.testclient import TestClient
from src.business.acervo import RepositorioObras
from src.business.modelos import Obra
from src.business.roteiros import ServicoRoteiros
from src.main import app
from src.presentation.dependencias import obter_servico_roteiros


@pytest.fixture(name="cliente")
def criar_cliente():
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = [
        Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1", True, 15, "escultura"),
        Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1", False, 10, "escultura"),
        Obra("conde-ferreira", "Conde de Ferreira", "António Soares dos Reis", "S1", False, 10, "escultura"),
        Obra("infancia-de-caim", "Infância de Caim", "António Teixeira Lopes", "S2", True, 15, "escultura"),
        Obra("casas-brancas", "Casas Brancas de Capri", "Henrique Pousão", "S3", True, 15, "pintura"),
        Obra("autorretrato", "Autorretrato", "Aurélia de Souza", "S3", True, 15, "pintura"),
    ]
    app.dependency_overrides[obter_servico_roteiros] = lambda: ServicoRoteiros(repositorio)
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize("tempo", [30, 60, 90])
def test_post_roteiros_express_devolve_200_com_destaque_e_tempo_valido(cliente, tempo):
    resposta = cliente.post("/api/roteiros", json={"tempo": tempo})

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["tempo_solicitado"] == tempo
    assert dados["tempo_total_estimado"] <= tempo
    assert any(obra["destaque"] is True for obra in dados["obras"])


def test_post_roteiros_tematico_escultura_devolve_200_so_com_esculturas(cliente):
    resposta = cliente.post(
        "/api/roteiros",
        json={"tempo": 60, "tipo": "tematico", "tema": "escultura"},
    )

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["tempo_total_estimado"] <= 60
    assert len(dados["obras"]) > 0
    assert all(obra["categoria"] == "escultura" for obra in dados["obras"])


def test_post_roteiros_tema_com_duas_obras_em_90_min_nao_mistura_temas(cliente):
    resposta = cliente.post(
        "/api/roteiros",
        json={"tempo": 90, "tipo": "tematico", "tema": "pintura"},
    )

    assert resposta.status_code == 200
    dados = resposta.json()
    assert len(dados["obras"]) == 2
    assert all(obra["categoria"] == "pintura" for obra in dados["obras"])


def test_post_roteiros_familia_tem_menos_obras_que_express(cliente):
    express = cliente.post("/api/roteiros", json={"tempo": 60, "tipo": "express"}).json()
    familia = cliente.post("/api/roteiros", json={"tempo": 60, "tipo": "familia"}).json()

    assert len(familia["obras"]) < len(express["obras"])
    assert familia["tempo_total_estimado"] <= 60


def test_post_roteiros_com_duracao_invalida_devolve_400(cliente):
    resposta = cliente.post("/api/roteiros", json={"tempo": 45})

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Duração inválida: escolha 30, 60 ou 90 minutos"}


def test_post_roteiros_tema_sem_obras_devolve_400(cliente):
    resposta = cliente.post(
        "/api/roteiros",
        json={"tempo": 60, "tipo": "tematico", "tema": "ceramica"},
    )

    assert resposta.status_code == 400


@pytest.mark.parametrize(
    "corpo",
    [
        {"tempo": 60, "tipo": "vip"},
        {"tempo": 60, "tipo": "tematico", "tema": "desconhecido"},
        {"tempo": 60, "tipo": "tematico"},
        {"tempo": 60, "extra": "nao_permitido"},
        {"tempo": "sessenta"},
        {},
    ],
)
def test_post_roteiros_pedido_mal_formado_devolve_422(cliente, corpo):
    resposta = cliente.post("/api/roteiros", json=corpo)

    assert resposta.status_code == 422


def test_post_roteiros_200_obras_responde_abaixo_de_1_5_segundos():
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = [
        Obra(
            id=f"obra-{i}",
            titulo=f"Obra {i}",
            autor=f"Autor {i}",
            sala_id=f"S{(i % 5) + 1}",
            destaque=(i % 10 == 0),
            tempo_estimado=5,
            categoria="escultura" if i % 2 == 0 else "pintura",
        )
        for i in range(200)
    ]
    app.dependency_overrides[obter_servico_roteiros] = lambda: ServicoRoteiros(repositorio)
    try:
        cliente = TestClient(app)
        inicio = time.perf_counter()
        resposta = cliente.post("/api/roteiros", json={"tempo": 90, "tipo": "express"})
        duracao = time.perf_counter() - inicio
    finally:
        app.dependency_overrides.clear()

    assert resposta.status_code == 200
    assert duracao < 1.5
