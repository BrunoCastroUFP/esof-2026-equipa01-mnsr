"""Estratégias de seleção de obras para geração de roteiros (padrão Strategy)."""

from collections.abc import Callable
from dataclasses import replace
from enum import StrEnum
from typing import Protocol
from src.business.modelos import Obra

TEMPO_EXTRA_JOGO_FAMILIAS = 10


class TipoRoteiro(StrEnum):
    EXPRESS = "express"
    TEMATICO = "tematico"
    FAMILIA = "familia"


class TemaRoteiro(StrEnum):
    ESCULTURA = "escultura"
    PINTURA = "pintura"
    CERAMICA = "ceramica"


class RoteiroIndisponivelError(ValueError):
    """Lançada quando não existem obras compatíveis com os critérios do roteiro."""


class TipoRoteiroDesconhecidoError(ValueError):
    """Lançada quando o tipo de roteiro pedido não pertence ao Enum TipoRoteiro."""


class TemaObrigatorioError(ValueError):
    """Lançada quando é pedido um roteiro temático sem indicar o tema."""


class TemaDesconhecidoError(ValueError):
    """Lançada quando o tema pedido não pertence ao Enum TemaRoteiro."""


class EstrategiaRoteiro(Protocol):
    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]: ...


def _ordenar_por_sala_e_titulo(obras: list[Obra]) -> tuple[Obra, ...]:
    return tuple(sorted(obras, key=lambda obra: (obra.sala_id, obra.titulo.casefold())))


def _selecionar_obras_por_tempo(
    obras: list[Obra],
    tempo: int,
    exigir_destaque: bool = True,
) -> tuple[Obra, ...]:
    obras_validas = [obra for obra in obras if obra.tempo_estimado > 0]
    selecionadas: list[Obra] = []
    tempo_restante = tempo

    if exigir_destaque:
        destaques_possiveis = sorted(
            [obra for obra in obras_validas if obra.destaque and obra.tempo_estimado <= tempo],
            key=lambda obra: (obra.tempo_estimado, obra.sala_id, obra.titulo.casefold()),
        )
        if not destaques_possiveis:
            raise RoteiroIndisponivelError(
                "Não existem obras de destaque disponíveis para a duração selecionada"
            )
        primeira_obra = destaques_possiveis[0]
        selecionadas.append(primeira_obra)
        tempo_restante -= primeira_obra.tempo_estimado
        candidatas_base = [obra for obra in obras_validas if obra.id != primeira_obra.id]
    else:
        candidatas_base = obras_validas

    candidatas = sorted(
        candidatas_base,
        key=lambda obra: (
            not obra.destaque,
            obra.tempo_estimado,
            obra.sala_id,
            obra.titulo.casefold(),
        ),
    )

    for obra in candidatas:
        if obra.tempo_estimado <= tempo_restante:
            selecionadas.append(obra)
            tempo_restante -= obra.tempo_estimado

    if not selecionadas:
        raise RoteiroIndisponivelError(
            "Não existem obras disponíveis para os critérios selecionados"
        )

    return _ordenar_por_sala_e_titulo(selecionadas)


class RoteiroExpressStrategy:
    """Seleciona obras até ao tempo disponível, garantindo pelo menos um destaque."""

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        return _selecionar_obras_por_tempo(obras, tempo, exigir_destaque=True)


class RoteiroTematicoStrategy:
    """Seleciona apenas obras da categoria correspondente ao tema escolhido."""

    def __init__(self, categoria: TemaRoteiro | str | None):
        if categoria is None:
            raise TemaObrigatorioError("O tema é obrigatório para roteiros temáticos")
        self._categoria = str(categoria).strip().casefold()

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        obras_do_tema = [
            obra for obra in obras if obra.categoria.casefold() == self._categoria
        ]
        return _selecionar_obras_por_tempo(obras_do_tema, tempo, exigir_destaque=False)


class RoteiroFamiliaStrategy:
    """Adiciona tempo extra por obra para o jogo, reduzindo o total de obras no percurso."""

    def __init__(self, tempo_extra_jogo: int = TEMPO_EXTRA_JOGO_FAMILIAS):
        self._tempo_extra_jogo = tempo_extra_jogo

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        obras_com_jogo = [
            replace(obra, tempo_estimado=obra.tempo_estimado + self._tempo_extra_jogo)
            for obra in obras
            if obra.tempo_estimado > 0
        ]
        return _selecionar_obras_por_tempo(
            obras_com_jogo,
            tempo,
            exigir_destaque=True,
        )


ESTRATEGIAS_ROTEIRO: dict[
    TipoRoteiro, Callable[[TemaRoteiro | None], EstrategiaRoteiro]
] = {
    TipoRoteiro.EXPRESS: lambda _tema: RoteiroExpressStrategy(),
    TipoRoteiro.TEMATICO: RoteiroTematicoStrategy,
    TipoRoteiro.FAMILIA: lambda _tema: RoteiroFamiliaStrategy(),
}


def obter_estrategia(
    tipo: TipoRoteiro | str = TipoRoteiro.EXPRESS,
    tema: TemaRoteiro | str | None = None,
) -> EstrategiaRoteiro:
    try:
        tipo_enum = TipoRoteiro(tipo)
    except ValueError as erro:
        raise TipoRoteiroDesconhecidoError(
            "Tipo de roteiro desconhecido: escolha express, tematico ou familia"
        ) from erro

    try:
        tema_enum = TemaRoteiro(tema) if tema is not None else None
    except ValueError as erro:
        raise TemaDesconhecidoError(
            "Tema de roteiro desconhecido: escolha escultura, pintura ou ceramica"
        ) from erro

    return ESTRATEGIAS_ROTEIRO[tipo_enum](tema_enum)
