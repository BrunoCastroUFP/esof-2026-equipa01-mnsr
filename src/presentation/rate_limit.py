"""Limitador de pedidos de memória"""

from collections import defaultdict, deque
from collections.abc import Callable
import time
from fastapi import HTTPException, Request

class LimitadorPedidos:
    """Controla o número máximo de pedidos por IP"""

    def __init__(
        self,
        max_pedidos: int = 30,
        janela_segundos: int = 60,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_pedidos = max_pedidos
        self._janela = janela_segundos
        self._relogio = relogio
        self._registo: dict[str, deque[float]] = defaultdict(deque)

    def verificar(self, ip_cliente: str) -> None:
        """Regista um pedido e caso este exceda o limite, lança HTTP 429"""
        now = self._relogio()
        historico = self._registo[ip_cliente]

        # enquanto que a fila do histórico não tiver vazia, ele calcula o
        # tempo entre o registo mais antigo e o recente e remove o mais antigo
        # do início da fila
        while historico and now - historico[0] >= self._janela:
            historico.popleft()

        if len(historico) >= self._max_pedidos:
            segundos_restantes = max(1, int(self._janela - (now- historico[0]))+ 1)
            raise HTTPException(
                status_code=429,
                detail="Demasiados pedidos. Tente novamente ou mais tarde.",
                headers={"Retry-After":str(segundos_restantes)},
            )
        historico.append(now)

    def limpar(self) -> None:
        """Limpa o histórico em memória"""
        self._registo.clear()

limitador_global = LimitadorPedidos()

def exigir_limite_pedidos(request: Request) -> None:
    """Dependência FastAPI que limita os pedidos pelo IP"""
    ip_cliente = request.client.host if request.client else "desconhecido"
    limitador_global.verificar(ip_cliente)
