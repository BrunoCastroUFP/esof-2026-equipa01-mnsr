"""Estratégias de seleção de obras para geração de roteiros (padrão Strategy)."""

from dataclasses import replace
from typing import Protocol
from src.business.modelos import Obra

TEMPO_EXTRA_JOGO_FAMILIAS = 10

TEMAS_DISPONIVEIS: dict[str, str] = {
    "Obras-Primas da Escultura": "escultura",
    "Pintura Naturalista e Luz": "pintura",
}

_TEMAS_NORMALIZADOS: dict[str, str] = {
    nome.casefold(): categoria for nome, categoria in TEMAS_DISPONIVEIS.items()
}

PERFIS_VALIDOS = ("normal", "familias")


class RoteiroIndisponivelError(ValueError):
    """Lançada quando não existem obras compatíveis com os critérios do roteiro."""


class TemaDesconhecidoError(ValueError):
    """Lançada quando o tema pedido não está na lista de temas disponíveis."""


class PerfilInvalidoError(ValueError):
    """Lançada quando o perfil pedido não é suportado."""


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


class EstrategiaRoteiroNormal:
    """Seleciona obras até ao tempo disponível, garantindo pelo menos um destaque."""

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        return _selecionar_obras_por_tempo(obras, tempo, exigir_destaque=True)


class EstrategiaRoteiroTematico:
    """Seleciona apenas obras da categoria correspondente ao tema escolhido."""

    def __init__(self, categoria: str):
        self._categoria = categoria.casefold()

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        obras_do_tema = [
            obra for obra in obras if obra.categoria.casefold() == self._categoria
        ]
        return _selecionar_obras_por_tempo(obras_do_tema, tempo, exigir_destaque=False)


class EstrategiaRoteiroFamilias:
    """Adiciona tempo extra por obra para o jogo, reduzindo o total de obras no percurso."""

    def __init__(
        self,
        tempo_extra_jogo: int = TEMPO_EXTRA_JOGO_FAMILIAS,
        categoria: str | None = None,
    ):
        self._tempo_extra_jogo = tempo_extra_jogo
        self._categoria = categoria.casefold() if categoria is not None else None

    def selecionar_obras(self, obras: list[Obra], tempo: int) -> tuple[Obra, ...]:
        obras_filtradas = (
            [obra for obra in obras if obra.categoria.casefold() == self._categoria]
            if self._categoria is not None
            else obras
        )
        obras_com_jogo = [
            replace(obra, tempo_estimado=obra.tempo_estimado + self._tempo_extra_jogo)
            for obra in obras_filtradas
            if obra.tempo_estimado > 0
        ]
        return _selecionar_obras_por_tempo(
            obras_com_jogo,
            tempo,
            exigir_destaque=self._categoria is None,
        )


def obter_estrategia(tema: str | None = None, perfil: str = "normal") -> EstrategiaRoteiro:
    perfil_normalizado = perfil.strip().casefold()
    if perfil_normalizado not in PERFIS_VALIDOS:
        raise PerfilInvalidoError(
            f"Perfil inválido: '{perfil}'. Escolha 'normal' ou 'familias'"
        )

    categoria: str | None = None
    if tema is not None:
        categoria = _TEMAS_NORMALIZADOS.get(tema.strip().casefold())
        if categoria is None:
            temas = ", ".join(TEMAS_DISPONIVEIS)
            raise TemaDesconhecidoError(
                f"Tema desconhecido: '{tema}'. Temas disponíveis: {temas}"
            )

    if perfil_normalizado == "familias":
        return EstrategiaRoteiroFamilias(categoria=categoria)
    if categoria is not None:
        return EstrategiaRoteiroTematico(categoria=categoria)
    return EstrategiaRoteiroNormal()
