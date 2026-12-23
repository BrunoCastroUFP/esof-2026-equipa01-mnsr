"""Testes unitários das estratégias de geração de roteiros (Strategy)."""

import pytest

from src.business.estrategias_roteiro import (
    RoteiroExpressStrategy,
    RoteiroFamiliaStrategy,
    RoteiroIndisponivelError,
    RoteiroTematicoStrategy,
    TemaDesconhecidoError,
    TemaObrigatorioError,
    TemaRoteiro,
    TipoRoteiro,
    TipoRoteiroDesconhecidoError,
    obter_estrategia,
)
from src.business.modelos import Obra

OBRAS_MUSEU = [
    Obra("desterrado", "O Desterrado", "António Soares dos Reis", "S1", True, 15, "escultura"),
    Obra("flor-agreste", "Flor Agreste", "António Soares dos Reis", "S1", False, 10, "escultura"),
    Obra("conde-ferreira", "Conde de Ferreira", "António Soares dos Reis", "S1", False, 10, "escultura"),
    Obra("infancia-de-caim", "Infância de Caim", "António Teixeira Lopes", "S2", True, 15, "escultura"),
    Obra("casas-brancas", "Casas Brancas de Capri", "Henrique Pousão", "S3", True, 15, "pintura"),
    Obra("autorretrato", "Autorretrato", "Aurélia de Souza", "S3", True, 15, "pintura"),
]


@pytest.mark.parametrize("tempo", [30, 60, 90])
def test_express_strategy_respeita_tempo_e_inclui_destaque(tempo):
    obras = RoteiroExpressStrategy().selecionar_obras(OBRAS_MUSEU, tempo)

    assert len(obras) > 0
    assert sum(o.tempo_estimado for o in obras) <= tempo
    assert any(o.destaque for o in obras)


@pytest.mark.parametrize("tempo", [30, 60, 90])
def test_tematico_strategy_devolve_apenas_categoria_escolhida(tempo):
    obras = RoteiroTematicoStrategy(TemaRoteiro.ESCULTURA).selecionar_obras(OBRAS_MUSEU, tempo)

    assert len(obras) > 0
    assert sum(o.tempo_estimado for o in obras) <= tempo
    assert all(o.categoria == "escultura" for o in obras)


def test_tematico_strategy_tema_sem_obras_lanca_erro():
    with pytest.raises(RoteiroIndisponivelError):
        RoteiroTematicoStrategy(TemaRoteiro.CERAMICA).selecionar_obras(OBRAS_MUSEU, 60)


def test_tematico_strategy_sem_tema_lanca_erro():
    with pytest.raises(TemaObrigatorioError):
        RoteiroTematicoStrategy(None)


@pytest.mark.parametrize("tempo", [30, 60, 90])
def test_familia_strategy_seleciona_menos_obras_que_express(tempo):
    express = RoteiroExpressStrategy().selecionar_obras(OBRAS_MUSEU, tempo)
    familia = RoteiroFamiliaStrategy().selecionar_obras(OBRAS_MUSEU, tempo)

    assert len(familia) > 0
    assert len(familia) < len(express)
    assert sum(o.tempo_estimado for o in familia) <= tempo


def test_familia_strategy_nao_altera_obras_originais():
    copia_antes = list(OBRAS_MUSEU)
    RoteiroFamiliaStrategy(tempo_extra_jogo=10).selecionar_obras(OBRAS_MUSEU, 60)

    assert OBRAS_MUSEU == copia_antes


def test_desempate_deterministico_por_sala_e_titulo():
    obras_empatadas = [
        Obra("z", "Zéfiro", "Autor", "S2", True, 20, "escultura"),
        Obra("b", "Busto", "Autor", "S1", True, 20, "escultura"),
        Obra("a", "Adão", "Autor", "S1", True, 20, "escultura"),
    ]

    # Só cabe uma obra de 20 min em 30 min -> desempata por sala_id ("S1") e depois título ("Adão")
    selecionadas = RoteiroExpressStrategy().selecionar_obras(obras_empatadas, 30)

    assert [obra.id for obra in selecionadas] == ["a"]


def test_desempate_em_candidatas_nao_destaque():
    obras = [
        Obra("destaque", "Obra Principal", "Autor", "S1", True, 20, "escultura"),
        Obra("nao-dest-2", "Zebra", "Autor", "S2", False, 10, "escultura"),
        Obra("nao-dest-1", "Alfa", "Autor", "S2", False, 10, "escultura"),
    ]

    # Restam 10 min após o destaque -> deve escolher "Alfa" antes de "Zebra"
    selecionadas = RoteiroExpressStrategy().selecionar_obras(obras, 30)

    assert [obra.id for obra in selecionadas] == ["destaque", "nao-dest-1"]


@pytest.mark.parametrize(
    ("tipo", "tema", "classe_esperada"),
    [
        (TipoRoteiro.EXPRESS, None, RoteiroExpressStrategy),
        (TipoRoteiro.TEMATICO, TemaRoteiro.PINTURA, RoteiroTematicoStrategy),
        (TipoRoteiro.FAMILIA, None, RoteiroFamiliaStrategy),
    ],
)
def test_obter_estrategia_por_dicionario(tipo, tema, classe_esperada):
    assert isinstance(obter_estrategia(tipo=tipo, tema=tema), classe_esperada)


def test_obter_estrategia_recusa_tipo_e_tema_fora_do_enum():
    with pytest.raises(TipoRoteiroDesconhecidoError) as erro_tipo:
        obter_estrategia(tipo="vip")
    assert "vip" not in str(erro_tipo.value)

    with pytest.raises(TemaDesconhecidoError) as erro_tema:
        obter_estrategia(tipo=TipoRoteiro.TEMATICO, tema="barroco")
    assert "barroco" not in str(erro_tema.value)
