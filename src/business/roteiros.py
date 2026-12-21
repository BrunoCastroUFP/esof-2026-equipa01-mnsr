"""Regras de negócio da geração de roteiros por tempo disponível e estratégia."""

from src.business.acervo import RepositorioObras
from src.business.estrategias_roteiro import (
    EstrategiaRoteiro,
    RoteiroExpressStrategy,
    RoteiroIndisponivelError,
    TemaDesconhecidoError,
    TemaObrigatorioError,
    TipoRoteiroDesconhecidoError,
)
from src.business.modelos import Roteiro

DURACOES_VALIDAS = (30, 60, 90)
MENSAGEM_DURACAO_INVALIDA = "Duração inválida: escolha 30, 60 ou 90 minutos"

__all__ = [
    "DURACOES_VALIDAS",
    "MENSAGEM_DURACAO_INVALIDA",
    "DuracaoInvalidaError",
    "RoteiroIndisponivelError",
    "TemaDesconhecidoError",
    "TemaObrigatorioError",
    "TipoRoteiroDesconhecidoError",
    "ServicoRoteiros",
]


class DuracaoInvalidaError(ValueError):
    """Lançada quando a duração pedida não é 30, 60 nem 90 minutos."""


class ServicoRoteiros:
    """Gera roteiros personalizados delegando a seleção a uma estratégia (Strategy)."""

    def __init__(
        self,
        repositorio: RepositorioObras,
        estrategia: EstrategiaRoteiro | None = None,
    ):
        self._repositorio = repositorio
        self._estrategia = estrategia or RoteiroExpressStrategy()

    def gerar_roteiro(
        self,
        tempo: int,
        estrategia: EstrategiaRoteiro | None = None,
    ) -> Roteiro:
        if tempo not in DURACOES_VALIDAS:
            raise DuracaoInvalidaError(MENSAGEM_DURACAO_INVALIDA)

        estrategia_ativa = estrategia if estrategia is not None else self._estrategia
        obras = self._repositorio.listar_todas()
        roteiro_ordenado = estrategia_ativa.selecionar_obras(obras, tempo)
        tempo_total = sum(obra.tempo_estimado for obra in roteiro_ordenado)

        return Roteiro(
            tempo_solicitado=tempo,
            tempo_total_estimado=tempo_total,
            obras=roteiro_ordenado,
        )
