"""Rotas REST de geração de roteiros."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, model_validator
from src.business.estrategias_roteiro import (
    TemaRoteiro,
    TipoRoteiro,
    obter_estrategia,
)
from src.business.roteiros import (
    DuracaoInvalidaError,
    RoteiroIndisponivelError,
    ServicoRoteiros,
    TemaDesconhecidoError,
    TemaObrigatorioError,
    TipoRoteiroDesconhecidoError,
)
from src.presentation.dependencias import obter_servico_roteiros
from src.presentation.obras_api import ObraResposta

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["roteiros"])


class PedidoRoteiro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tempo: int
    tipo: TipoRoteiro = TipoRoteiro.EXPRESS
    tema: TemaRoteiro | None = None

    @model_validator(mode="after")
    def validar_tema_para_tipo_tematico(self) -> "PedidoRoteiro":
        if self.tipo == TipoRoteiro.TEMATICO and self.tema is None:
            raise ValueError("O campo 'tema' é obrigatório quando 'tipo' é 'tematico'")
        return self


class ObraRoteiroResposta(ObraResposta):
    destaque: bool
    tempo_estimado: int
    categoria: str


class RoteiroResposta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tempo_solicitado: int
    tempo_total_estimado: int
    obras: list[ObraRoteiroResposta]


@router.post("/roteiros", response_model=RoteiroResposta)
def gerar_roteiro(
    pedido: PedidoRoteiro,
    servico: ServicoRoteiros = Depends(obter_servico_roteiros),
) -> RoteiroResposta:
    try:
        estrategia = obter_estrategia(tipo=pedido.tipo, tema=pedido.tema)
        roteiro = servico.gerar_roteiro(tempo=pedido.tempo, estrategia=estrategia)
    except (
        DuracaoInvalidaError,
        RoteiroIndisponivelError,
        TipoRoteiroDesconhecidoError,
        TemaDesconhecidoError,
        TemaObrigatorioError,
    ) as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro

    logger.info(
        "Roteiro emitido: %d min pedidos, %d obras, %d min estimados",
        roteiro.tempo_solicitado,
        len(roteiro.obras),
        roteiro.tempo_total_estimado,
    )
    return RoteiroResposta.model_validate(roteiro)
