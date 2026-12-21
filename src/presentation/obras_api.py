"""Rotas REST do acervo"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from src.business.acervo import MAX_TAMANHO_AUTOR, AutorInvalidoError, ServicoAcervo
from src.presentation.dependencias import obter_servico_acervo


router = APIRouter(prefix="/api", tags=["acervo"])


class ObraResposta(BaseModel):
    # O que a API devolve. Só saem estes campos: se um dia a Obra tiver um campo
    # interno (por exemplo, o código secreto do QR), não aparece na API sem querermos

    # from_attributes=True permite validar diretamente a dataclass Obra sem cópia manual
    model_config = ConfigDict(from_attributes=True)

    id: str
    titulo: str
    autor: str
    sala_id: str


@router.get("/obras", response_model=list[ObraResposta])
def listar_obras(
    autor: str | None = Query(default=None, min_length=1, max_length=MAX_TAMANHO_AUTOR),
    servico: ServicoAcervo = Depends(obter_servico_acervo),
) -> list[ObraResposta]:
    # Depends: o FastAPI chama obter_servico_acervo() e passa o resultado.
    # Nos testes troca-se esta dependência por uma falsa
    if autor is None:
        obras = servico.listar_obras()
    else:
        try:
            obras = servico.pesquisar_por_autor(autor)
        except AutorInvalidoError as erro:
            raise HTTPException(status_code=422, detail=str(erro)) from erro

    return [
        ObraResposta(id=obra.id, titulo=obra.titulo, autor=obra.autor, sala_id=obra.sala_id)
        for obra in obras
    ]
