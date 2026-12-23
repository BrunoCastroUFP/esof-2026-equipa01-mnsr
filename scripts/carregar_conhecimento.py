"""Carrega a base de conhecimento do assistente (data/curadoria/base_conhecimento.json) no SQLite.
Correr a partir da raiz do projeto: python -m scripts.carregar_conhecimento
"""

import json
import logging
from pathlib import Path

from src.business.modelos import ExcertoConhecimento, Fonte
from src.logging_config import configurar_logging
from src.persistence.base_dados import CAMINHO_BD, abrir_ligacao
from src.persistence.conhecimento_repository import ConhecimentoRepositorySQLite

PASTA_CURADORIA = Path(__file__).resolve().parents[1] / "data" / "curadoria"
CAMINHO_CONHECIMENTO = PASTA_CURADORIA / "base_conhecimento.json"
logger = logging.getLogger(__name__)


def ler_excertos() -> list[ExcertoConhecimento]:
    dados = json.loads(CAMINHO_CONHECIMENTO.read_text(encoding="utf-8"))
    return [
        ExcertoConhecimento(
            id=item["id"],
            obra_id=item["obra_id"],
            autor=item["autor"],
            palavras_chave=tuple(item["palavras_chave"]),
            texto=item["texto"],
            fonte=Fonte(item["fonte_titulo"], item["fonte_url"]),
            pergunta_exemplo=item["pergunta_exemplo"],
            texto_crianca=item["texto_crianca"],
        )
        for item in dados
    ]


def main() -> None:
    configurar_logging()
    excertos = ler_excertos()
    ligacao = abrir_ligacao()
    try:
        repositorio = ConhecimentoRepositorySQLite(ligacao)
        repositorio.criar_tabela()
        repositorio.substituir_todos(excertos)
    finally:
        ligacao.close()
    logger.info("%d excertos carregados em %s", len(excertos), CAMINHO_BD.name)


if __name__ == "__main__":
    main()
