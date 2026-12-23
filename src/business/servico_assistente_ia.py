import logging
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Lock
from typing import Protocol
from uuid import UUID

from src.business.cliente_llm import TIMEOUT_LLM_SEGUNDOS, ClienteLLM, montar_pedido
from src.business.guardrails import pergunta_proibida, texto_proibido, validar_texto_llm
from src.business.modelos import FaixaEtaria, RespostaAssistente, TipoResposta

Turno = tuple[str, str]
MAX_TROCAS_HISTORICO = 10
MAX_SESSOES = 1000
MAX_PEDIDOS_LLM = 4
MENSAGEM_SEM_INFORMACAO = "Não disponho de informação suficiente para responder com segurança."
MENSAGEM_SEM_INFORMACAO_CRIANCA = (
    "Não tenho informação suficiente para te responder com segurança."
)
MENSAGEM_PEDIDO_RECUSADO = (
    "Não posso responder a esse pedido. Só falo das obras e da história do museu."
)

logger = logging.getLogger(__name__)


def mensagem_sem_informacao(faixa_etaria: FaixaEtaria) -> str:
    if faixa_etaria is FaixaEtaria.CRIANCA:
        return MENSAGEM_SEM_INFORMACAO_CRIANCA
    return MENSAGEM_SEM_INFORMACAO


class ClienteRAG(Protocol):
    def consultar(
        self,
        pergunta: str,
        historico: tuple[Turno, ...],
        obra_id: str | None = None,
        faixa_etaria: FaixaEtaria = FaixaEtaria.JOVEM,
    ) -> RespostaAssistente:
        ...


class ServicoAssistenteIA:
    def __init__(
        self,
        cliente_rag: ClienteRAG,
        max_sessoes: int = MAX_SESSOES,
        cliente_llm: ClienteLLM | None = None,
    ):
        self.cliente_rag = cliente_rag
        self._cliente_llm = cliente_llm
        # As threads só nascem quando há um pedido: sem LLM, isto não gasta nada
        self._pedidos_llm = ThreadPoolExecutor(MAX_PEDIDOS_LLM, thread_name_prefix="llm")
        self._max_sessoes = max_sessoes
        self._historicos: dict[UUID, deque[Turno]] = {}
        # O FastAPI atende pedidos em várias threads e todas partilham este serviço
        self._lock = Lock()

    def responder(
        self,
        sessao_id: UUID,
        pergunta: str,
        perfil: FaixaEtaria = FaixaEtaria.JOVEM,
        obra_id: str | None = None,
    ) -> RespostaAssistente:
        # O perfil vem em cada pedido e não se guarda: fica só no telemóvel
        self._validar_sessao(sessao_id)
        if pergunta_proibida(pergunta):
            # Não entra no histórico, que dá contexto às perguntas seguintes
            return RespostaAssistente(TipoResposta.PEDIDO_RECUSADO, MENSAGEM_PEDIDO_RECUSADO)

        with self._lock:
            historico = tuple(self._historicos.get(sessao_id, ()))

        resposta = self._verificar(
            self.cliente_rag.consultar(pergunta, historico, obra_id, perfil), perfil
        )
        if resposta.tipo is TipoResposta.RESPONDIDA and self._cliente_llm is not None:
            resposta = self._reescrever_com_llm(self._cliente_llm, pergunta, resposta, perfil)
        self._guardar_troca(sessao_id, (pergunta, resposta.texto))
        return resposta

    def fechar_sessao(self, sessao_id: UUID) -> None:
        self._validar_sessao(sessao_id)
        with self._lock:
            self._historicos.pop(sessao_id, None)

    def _reescrever_com_llm(
        self,
        cliente_llm: ClienteLLM,
        pergunta: str,
        recuperada: RespostaAssistente,
        perfil: FaixaEtaria,
    ) -> RespostaAssistente:
        """O LLM só muda a redação. Se falhar, demorar ou inventar, fica o excerto."""
        pedido = self._pedidos_llm.submit(
            cliente_llm.gerar, *montar_pedido(pergunta, recuperada, perfil)
        )
        try:
            texto = validar_texto_llm(
                pedido.result(timeout=TIMEOUT_LLM_SEGUNDOS), recuperada, perfil
            )
        except Exception as erro:  # pylint: disable=broad-exception-caught
            # Qualquer falha do LLM tem a mesma saída. Só o tipo do erro vai para os logs:
            # a mensagem podia trazer a pergunta do visitante (RNF-03)
            pedido.cancel()
            logger.warning("LLM indisponível, resposta sem LLM: %s", type(erro).__name__)
            return recuperada
        if texto is None:
            logger.warning("Resposta do LLM rejeitada pelo guardrail de saída")
            return recuperada
        return replace(recuperada, texto=texto)

    @staticmethod
    def _verificar(resposta: RespostaAssistente, perfil: FaixaEtaria) -> RespostaAssistente:
        # Vale para qualquer ClienteRAG: sem fonte não há resposta, só uma resposta
        # fundamentada pode citar fontes (US-06) e nenhuma leva códigos nem descontos (#60)
        sem_fonte = resposta.tipo is TipoResposta.RESPONDIDA and not resposta.fontes
        if sem_fonte or texto_proibido(resposta.texto):
            return RespostaAssistente(
                TipoResposta.SEM_INFORMACAO, mensagem_sem_informacao(perfil)
            )
        if resposta.tipo is not TipoResposta.RESPONDIDA and resposta.fontes:
            return replace(resposta, fontes=())
        return resposta

    def _guardar_troca(self, sessao_id: UUID, troca: Turno) -> None:
        with self._lock:
            # Tirar e voltar a pôr deixa a sessão usada há menos tempo no fim do dicionário
            historico = self._historicos.pop(sessao_id, None)
            if historico is None:
                historico = deque(maxlen=MAX_TROCAS_HISTORICO)
            historico.append(troca)
            self._historicos[sessao_id] = historico
            # Quem sai do museu sem fechar a sessão não pode ocupar memória para sempre
            if len(self._historicos) > self._max_sessoes:
                del self._historicos[next(iter(self._historicos))]

    @staticmethod
    def _validar_sessao(sessao_id: UUID) -> None:
        if not isinstance(sessao_id, UUID) or sessao_id.version != 4:
            raise ValueError("A sessão tem de ser identificada por um UUID v4 anónimo.")
