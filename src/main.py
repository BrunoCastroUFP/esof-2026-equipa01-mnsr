"""Ponto de entrada da API: cria a app FastAPI e regista as rotas"""

import logging
import sqlite3
import uuid
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from src.presentation.rate_limit import exigir_limite_pedidos
from src.logging_config import configurar_logging, gerar_correlation_id
from src.presentation import assistente_api, desafios_api, obras_api, roteiros_api

configurar_logging()
logger = logging.getLogger(__name__)
app = FastAPI(title="App MNSR Digital")
app.include_router(obras_api.router,dependencies=[Depends(exigir_limite_pedidos)])
app.include_router(roteiros_api.router,dependencies=[Depends(exigir_limite_pedidos)])
app.include_router(desafios_api.router,dependencies=[Depends(exigir_limite_pedidos)])
app.include_router(assistente_api.router,dependencies=[Depends(exigir_limite_pedidos)])

def _validar_uuid(valor: str | None) -> str | None:
    if not valor:
        return None
    try:
        identificador = uuid.UUID(valor)
    except ValueError:
        return None
    # str() devolve sempre a forma normal, mesmo que o cliente envie «{…}» ou «urn:uuid:…»
    return str(identificador) if identificador.version == 4 else None


@app.middleware("http")
async def correlation_id_por_pedido(request: Request, call_next):
    cid_valido = _validar_uuid(request.headers.get("X-Correlation-ID"))
    correlation_id = gerar_correlation_id(cid_valido)
    resposta = await call_next(request)
    resposta.headers["X-Correlation-ID"] = correlation_id
    return resposta


@app.exception_handler(sqlite3.Error)
async def erro_base_dados(_request: Request, erro: sqlite3.Error) -> JSONResponse:
    logger.error("Falha de comunicação com a base de dados", exc_info=erro)
    return JSONResponse(
        status_code=503,
        content={"detail": "Serviço temporariamente indisponível"},
    )
