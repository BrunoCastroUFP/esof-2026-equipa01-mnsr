import pytest

from unittest.mock import create_autospec
from src.business.acervo import RepositorioObras, ServicoAcervo
from src.business.modelos import Obra

from src.business.acervo import (
    MAX_TAMANHO_AUTOR,
    AutorInvalidoError,
    RepositorioObras,
    ServicoAcervo,
)

def test_listar_obras_devolve_as_obras_do_repositorio():
    # Repositório falso com a mesma forma da interface RepositorioObras:
    # só aceita os métodos que a interface tem, por isso um nome errado faz o teste falhar
    obras = [Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1")]
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = obras

    assert ServicoAcervo(repositorio).listar_obras() == obras
    repositorio.listar_todas.assert_called_once_with()

def test_listar_obras_ordena_por_titulo_independentemente_do_repositorio():
    desterrado = Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1")
    casas_brancas = Obra(
        "casas-brancas-de-capri", "Casas Brancas de Capri", "Henrique Pousão", "S3"
    )
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = [desterrado, casas_brancas]

    assert ServicoAcervo(repositorio).listar_obras() == [casas_brancas, desterrado]

def test_pesquisar_por_autor_devolve_obras_ordenadas_por_titulo():
    desterrado = Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1")
    flor_agreste = Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1")
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_por_autor.return_value = [desterrado, flor_agreste]

    resultado = ServicoAcervo(repositorio).pesquisar_por_autor("António Soares dos Reis")

    assert resultado == [flor_agreste, desterrado]
    repositorio.listar_por_autor.assert_called_once_with("António Soares dos Reis")


def test_pesquisar_por_autor_faz_strip_antes_de_chamar_repositorio():
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_por_autor.return_value = []

    resultado = ServicoAcervo(repositorio).pesquisar_por_autor("  Henrique Pousão  ")

    assert resultado == []
    repositorio.listar_por_autor.assert_called_once_with("Henrique Pousão")


@pytest.mark.parametrize("autor_invalido", ["", "   ", "A" * (MAX_TAMANHO_AUTOR + 1)])
def test_pesquisar_por_autor_invalido_lanca_erro(autor_invalido):
    repositorio = create_autospec(RepositorioObras, instance=True)

    with pytest.raises(AutorInvalidoError):
        ServicoAcervo(repositorio).pesquisar_por_autor(autor_invalido)

    repositorio.listar_por_autor.assert_not_called()


def test_pesquisar_por_autor_no_tamanho_maximo_e_aceite():
    autor_limite = "A" * MAX_TAMANHO_AUTOR
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_por_autor.return_value = []

    assert ServicoAcervo(repositorio).pesquisar_por_autor(autor_limite) == []
    repositorio.listar_por_autor.assert_called_once_with(autor_limite)
