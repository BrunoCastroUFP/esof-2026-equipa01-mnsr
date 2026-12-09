"""Rotas REST de geração de roteiros."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from src.business.roteiros import (
    DuracaoInvalidaError,
    PerfilInvalidoError,
    RoteiroIndisponivelError,
    ServicoRoteiros,
    TemaDesconhecidoError,
)
from src.presentation.dependencias import obter_servico_roteiros
from src.presentation.obras_api import ObraResposta
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["roteiros"])


class PedidoRoteiro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tempo: int
    tema: str | None = None
    perfil: str = "normal"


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
        roteiro = servico.gerar_roteiro(
            tempo=pedido.tempo,
            tema=pedido.tema,
            perfil=pedido.perfil,
        )
    except (DuracaoInvalidaError, TemaDesconhecidoError, PerfilInvalidoError) as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except RoteiroIndisponivelError as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro

    logger.info(
        "Roteiro emitido: %d min pedidos, %d obras, %d min estimados",
        roteiro.tempo_solicitado,
        len(roteiro.obras),
        roteiro.tempo_total_estimado,
    )
    return RoteiroResposta.model_validate(roteiro)
