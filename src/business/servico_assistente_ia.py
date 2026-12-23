from collections import deque
from dataclasses import replace
from threading import Lock
from typing import Protocol
from uuid import UUID

from src.business.modelos import FaixaEtaria, RespostaAssistente, TipoResposta

Turno = tuple[str, str]
MAX_TROCAS_HISTORICO = 10
MAX_SESSOES = 1000
MENSAGEM_SEM_INFORMACAO = "Não disponho de informação suficiente para responder com segurança."
MENSAGEM_SEM_INFORMACAO_CRIANCA = (
    "Não tenho informação suficiente para te responder com segurança."
)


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
    def __init__(self, cliente_rag: ClienteRAG, max_sessoes: int = MAX_SESSOES):
        self.cliente_rag = cliente_rag
        self._max_sessoes = max_sessoes
        self._historicos: dict[UUID, deque[Turno]] = {}
        # O FastAPI atende pedidos em várias threads e todas partilham este serviço
        self._lock = Lock()

    def obter_informacao(
        self,
        sessao_id: UUID,
        pergunta: str,
        obra_id: str | None = None,
        faixa_etaria: FaixaEtaria = FaixaEtaria.JOVEM,
    ) -> RespostaAssistente:
        # A faixa etária vem em cada pedido e não se guarda: o perfil fica só no telemóvel
        self._validar_sessao(sessao_id)
        with self._lock:
            historico = tuple(self._historicos.get(sessao_id, ()))

        resposta = self._exigir_fontes(
            self.cliente_rag.consultar(pergunta, historico, obra_id, faixa_etaria), faixa_etaria
        )
        self._guardar_troca(sessao_id, (pergunta, resposta.texto))
        return resposta

    def fechar_sessao(self, sessao_id: UUID) -> None:
        self._validar_sessao(sessao_id)
        with self._lock:
            self._historicos.pop(sessao_id, None)

    @staticmethod
    def _exigir_fontes(
        resposta: RespostaAssistente, faixa_etaria: FaixaEtaria
    ) -> RespostaAssistente:
        # Vale para qualquer ClienteRAG, também para um futuro com LLM: sem fonte não há
        # resposta, e só uma resposta fundamentada pode citar fontes (US-06)
        if resposta.tipo is TipoResposta.RESPONDIDA and not resposta.fontes:
            return RespostaAssistente(
                TipoResposta.SEM_INFORMACAO, mensagem_sem_informacao(faixa_etaria)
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
