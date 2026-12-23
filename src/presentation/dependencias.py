"""Liga as camadas: cria o serviço do acervo com o repositório real."""

from collections.abc import Iterator
from functools import lru_cache

from src.business.acervo import ServicoAcervo
from src.business.cliente_rag_local import ClienteRAGLocal
from src.business.roteiros import ServicoRoteiros
from src.business.servico_assistente_ia import ServicoAssistenteIA
from src.config import carregar_configuracao
from src.persistence.base_dados import abrir_ligacao
from src.persistence.cliente_llm_local import ClienteLLMLocal
from src.persistence.conhecimento_repository import ConhecimentoRepositorySQLite
from src.persistence.obra_repository import ObraRepositorySQLite
from src.business.caca_tesouro import ValidadorQRCode
from src.persistence.caca_tesouro_repository import CacaTesouroRepositorySQLite


def obter_servico_acervo() -> Iterator[ServicoAcervo]:
    # Único sítio da apresentação que conhece a persistência: aqui montam-se as peças
    # Cada pedido HTTP tem a sua ligação, que fecha no fim (finally), mesmo que o pedido falhe
    ligacao = abrir_ligacao()
    try:
        yield ServicoAcervo(ObraRepositorySQLite(ligacao))
    finally:
        ligacao.close()


def obter_servico_roteiros() -> Iterator[ServicoRoteiros]:
    ligacao = abrir_ligacao()
    try:
        yield ServicoRoteiros(ObraRepositorySQLite(ligacao))
    finally:
        ligacao.close()


def obter_validador_qr_code() -> Iterator[ValidadorQRCode]:
    # Igual à do acervo: uma ligação por pedido HTTP, fechada no fim mesmo que o pedido falhe
    ligacao = abrir_ligacao()
    try:
        yield ValidadorQRCode(CacaTesouroRepositorySQLite(ligacao))
    finally:
        ligacao.close()


@lru_cache(maxsize=1)
def obter_servico_assistente() -> ServicoAssistenteIA:
    # Ao contrário dos outros, é um só para a app inteira: guarda o histórico das sessões
    # e o índice de pesquisa em memória. Se a leitura falhar, nada fica em cache e o
    # pedido seguinte volta a tentar
    configuracao = carregar_configuracao()
    cliente_llm = None
    if configuracao.llm_local_modelo:
        cliente_llm = ClienteLLMLocal(configuracao.llm_local_url, configuracao.llm_local_modelo)
    ligacao = abrir_ligacao()
    try:
        return ServicoAssistenteIA(
            ClienteRAGLocal(
                obras=ObraRepositorySQLite(ligacao).listar_todas(),
                excertos=ConhecimentoRepositorySQLite(ligacao).listar_todos(),
            ),
            cliente_llm=cliente_llm,
        )
    finally:
        ligacao.close()
