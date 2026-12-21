from unittest.mock import create_autospec
import pytest
from src.business.acervo import RepositorioObras
from src.business.modelos import Obra
from src.business.roteiros import (
    DuracaoInvalidaError,
    RoteiroIndisponivelError,
    ServicoRoteiros,
)

OBRAS_EXEMPLO = [
    Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1", True, 15, "escultura"),
    Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1", False, 10, "escultura"),
    Obra("infancia-de-caim", "Infância de Caim", "António Teixeira Lopes", "S2", True, 15, "escultura"),
    Obra("casas-brancas", "Casas Brancas de Capri", "Henrique Pousão", "S3", True, 20, "pintura"),
    Obra("autorretrato", "Autorretrato", "Aurélia de Souza", "S3", True, 20, "pintura"),
]


@pytest.mark.parametrize("tempo", [30, 60, 90])
def test_gerar_roteiro_valido_inclui_destaque_e_respeita_tempo(tempo):
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = OBRAS_EXEMPLO

    roteiro = ServicoRoteiros(repositorio).gerar_roteiro(tempo)

    assert roteiro.tempo_solicitado == tempo
    assert roteiro.tempo_total_estimado <= tempo
    assert any(obra.destaque for obra in roteiro.obras)
    assert sum(obra.tempo_estimado for obra in roteiro.obras) == roteiro.tempo_total_estimado


@pytest.mark.parametrize("tempo_invalido", [0, -15, 45, 75, 120])
def test_gerar_roteiro_com_duracao_invalida_lanca_erro(tempo_invalido):
    repositorio = create_autospec(RepositorioObras, instance=True)

    with pytest.raises(
        DuracaoInvalidaError,
        match="Duração inválida: escolha 30, 60 ou 90 minutos",
    ):
        ServicoRoteiros(repositorio).gerar_roteiro(tempo_invalido)

    repositorio.listar_todas.assert_not_called()


def test_gerar_roteiro_sem_destaques_compativeis_lanca_erro():
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = [
        Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1", False, 10, "escultura"),
        Obra("obra-longa", "Obra Longa", "Autor", "S2", True, 45, "escultura"),
    ]

    with pytest.raises(RoteiroIndisponivelError):
        ServicoRoteiros(repositorio).gerar_roteiro(30)


class EstrategiaApenasAutorTeste:
    """Estratégia definida apenas neste teste para provar o Princípio Aberto/Fechado (OCP)."""

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        del tempo
        return tuple(o for o in obras if o.autor == "Henrique Pousão")


def test_estrategia_nova_entra_sem_mudar_servico_roteiros():
    repositorio = create_autospec(RepositorioObras, instance=True)
    repositorio.listar_todas.return_value = OBRAS_EXEMPLO
    estrategia_nova = EstrategiaApenasAutorTeste()

    roteiro_por_pedido = ServicoRoteiros(repositorio).gerar_roteiro(30, estrategia=estrategia_nova)
    roteiro_por_construtor = ServicoRoteiros(repositorio, estrategia=estrategia_nova).gerar_roteiro(30)

    assert [obra.id for obra in roteiro_por_pedido.obras] == ["casas-brancas"]
    assert roteiro_por_pedido.tempo_total_estimado == 20
    assert roteiro_por_construtor == roteiro_por_pedido
