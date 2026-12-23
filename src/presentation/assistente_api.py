"""Rotas REST do assistente virtual (US-03, US-06 e US-09)"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import UUID4, BaseModel, ConfigDict, StringConstraints

from src.business.cliente_rag_local import ObraDesconhecidaError
from src.business.modelos import FaixaEtaria, TipoResposta
from src.business.servico_assistente_ia import ServicoAssistenteIA
from src.presentation.dependencias import obter_servico_assistente

MAX_TAMANHO_PERGUNTA = 500

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/assistente", tags=["assistente"])


class PedidoPergunta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sessao_id: UUID4
    pergunta: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TAMANHO_PERGUNTA),
    ]
    # Vai preenchido quando a pergunta é feita no ecrã de detalhe de uma obra
    obra_id: str | None = None
    # Só a faixa: a idade, o nome ou outro campo a mais dão 422 (RNF-03)
    faixa_etaria: FaixaEtaria = FaixaEtaria.JOVEM


class FonteResposta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    titulo: str
    url: str


class PerguntaResposta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tipo: TipoResposta
    texto: str
    fontes: list[FonteResposta]
    sugestoes: list[str]


@router.post("/perguntas", response_model=PerguntaResposta)
def perguntar(
    pedido: PedidoPergunta,
    servico: ServicoAssistenteIA = Depends(obter_servico_assistente),
) -> PerguntaResposta:
    try:
        resposta = servico.responder(
            pedido.sessao_id, pedido.pergunta, pedido.faixa_etaria, pedido.obra_id
        )
    except ObraDesconhecidaError as erro:
        raise HTTPException(status_code=404, detail=str(erro)) from erro

    # A pergunta não vai para os logs: o visitante pode escrever nela dados pessoais (RNF-03)
    logger.info("Pergunta ao assistente: %s", resposta.tipo.value)
    return PerguntaResposta.model_validate(resposta)


@router.delete("/sessoes/{sessao_id}", status_code=204)
def fechar_sessao(
    sessao_id: UUID4,
    servico: ServicoAssistenteIA = Depends(obter_servico_assistente),
) -> None:
    servico.fechar_sessao(sessao_id)
