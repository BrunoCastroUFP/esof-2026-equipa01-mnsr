from unittest.mock import create_autospec
import pytest
from fastapi.testclient import TestClient
from src.business.acervo import RepositorioObras, ServicoAcervo
from src.business.modelos import Obra
from src.main import app
from src.presentation.dependencias import obter_servico_acervo
import sqlite3
from src.business.acervo import MAX_TAMANHO_AUTOR
from src.persistence.obra_repository import ObraRepositorySQLite


@pytest.fixture
def cliente():
    # Troca o repositório real por um falso, só durante o teste
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = [
        Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1")
    ]
    app.dependency_overrides[obter_servico_acervo] = lambda: ServicoAcervo(repositorio)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_obras_devolve_200_e_a_lista_de_obras(cliente):
    resposta = cliente.get("/api/obras")

    assert resposta.status_code == 200
    assert resposta.json() == [
        {"id": "desterrado", "titulo": "O Desterrado", "autor": "António Soares dos Reis", "sala_id": "S1"}
    ]

@pytest.fixture
def cliente_sqlite():
    ligacao = sqlite3.connect(":memory:", check_same_thread=False)
    repositorio = ObraRepositorySQLite(ligacao)
    repositorio.criar_tabela()
    repositorio.guardar_todas(
        [
            Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1"),
            Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1"),
            Obra("casas-brancas-de-capri", "Casas Brancas de Capri", "Henrique Pousão", "S3"),
        ]
    )
    app.dependency_overrides[obter_servico_acervo] = lambda: ServicoAcervo(repositorio)
    yield TestClient(app)
    app.dependency_overrides.clear()
    ligacao.close()


def test_get_obras_por_autor_devolve_200_apenas_obras_do_autor(cliente_sqlite):
    resposta = cliente_sqlite.get("/api/obras", params={"autor": "António Soares dos Reis"})

    assert resposta.status_code == 200
    assert resposta.json() == [
        {
            "id": "flor-agreste",
            "titulo": "Flor Agreste",
            "autor": "António Soares dos Reis",
            "sala_id": "S1",
        },
        {
            "id": "desterrado",
            "titulo": "O Desterrado",
            "autor": "António Soares dos Reis",
            "sala_id": "S1",
        },
    ]


def test_get_obras_por_autor_sql_injection_devolve_lista_vazia(cliente_sqlite):
    resposta = cliente_sqlite.get("/api/obras", params={"autor": "' OR '1'='1"})

    assert resposta.status_code == 200
    assert resposta.json() == []


@pytest.mark.parametrize("autor_invalido", ["", "   ", "A" * (MAX_TAMANHO_AUTOR + 1)])
def test_get_obras_por_autor_invalido_devolve_422(cliente_sqlite, autor_invalido):
    resposta = cliente_sqlite.get("/api/obras", params={"autor": autor_invalido})

    assert resposta.status_code == 422
