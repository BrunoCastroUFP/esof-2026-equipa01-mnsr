import sqlite3

import pytest

from scripts import carregar_conhecimento
from src.business.modelos import ExcertoConhecimento, Fonte
from src.persistence.conhecimento_repository import ConhecimentoRepositorySQLite


def criar_excerto(excerto_id, obra_id=None):
    return ExcertoConhecimento(
        excerto_id, obra_id, None, ("símbolo", "cor"), "Texto", Fonte("Ficha", "https://a.pt"), "?"
    )


@pytest.fixture(name="repositorio")
def fixture_repositorio():
    ligacao = sqlite3.connect(":memory:")
    repositorio = ConhecimentoRepositorySQLite(ligacao)
    repositorio.criar_tabela()
    yield repositorio
    ligacao.close()


def test_guarda_e_devolve_os_excertos_pela_mesma_ordem(repositorio):
    excertos = [criar_excerto("z", "desterrado"), criar_excerto("a")]

    repositorio.substituir_todos(excertos)

    assert repositorio.listar_todos() == excertos


def test_excerto_retirado_do_ficheiro_deixa_de_existir(repositorio):
    repositorio.substituir_todos([criar_excerto("errado"), criar_excerto("certo")])

    repositorio.substituir_todos([criar_excerto("certo")])

    assert [item.id for item in repositorio.listar_todos()] == ["certo"]


def test_script_carrega_o_ficheiro_e_pode_repetir_se(tmp_path, monkeypatch):
    caminho = tmp_path / "teste.sqlite3"
    monkeypatch.setattr(carregar_conhecimento, "abrir_ligacao", lambda: sqlite3.connect(caminho))

    carregar_conhecimento.main()
    carregar_conhecimento.main()

    ligacao = sqlite3.connect(caminho)
    try:
        guardados = ConhecimentoRepositorySQLite(ligacao).listar_todos()
    finally:
        ligacao.close()
    assert guardados == carregar_conhecimento.ler_excertos()
