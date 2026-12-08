"""
Vouchers da caça ao tesouro (US-08)
Camada de negócio: não conhece a base de dados nem o FastAPI (ADR-001)
"""

import secrets
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from src.business.validador_recompensa import DESCONTO_EXPLORADOR, OBRAS_PARA_EXPLORADOR

HORA_FECHO = 18


@dataclass(frozen=True)
class Voucher:
    # repr=False: se alguém fizer print ou log do objeto, o código não aparece
    codigo: str = field(repr=False)
    expira_em: datetime


class VoucherInvalido(Exception):
    # Usado, expirado ou inexistente: é sempre o mesmo erro, para não revelar qual dos casos é
    pass


class RepositorioVouchers(Protocol):
    # Quantas obras diferentes esta sessão já encontrou
    def contar_descobertas(self, sessao_id: str) -> int: ...

    # Guarda o voucher se a sessão ainda não tiver um. Devolve o que ficou guardado
    def guardar_voucher(self, sessao_id: str, voucher: Voucher) -> Voucher: ...

    # Gasta o voucher numa só operação. True só se existia, não estava usado e não expirou
    def gastar_voucher(self, codigo: str, agora: datetime) -> bool: ...


class ServicoVouchers:
    # Em emitir() e resgatar(), "agora" é a hora do museu, sempre com fuso horário
    # Vem de fora para os testes poderem escolher a hora

    def __init__(self, repositorio: RepositorioVouchers):
        self._repositorio = repositorio

    def emitir(self, sessao_id: str, agora: datetime) -> Voucher | None:
        # A contagem vem da base de dados, nunca do pedido do cliente
        # Quem garante que só há um voucher é a base de dados
        if self._repositorio.contar_descobertas(sessao_id) < OBRAS_PARA_EXPLORADOR:
            return None
        fecho = agora.replace(hour=HORA_FECHO, minute=0, second=0, microsecond=0)
        # secrets e não random: 8 bytes (64 bits) que ninguém consegue prever
        codigo = f"VCH-{secrets.token_hex(8).upper()}"
        return self._repositorio.guardar_voucher(sessao_id, Voucher(codigo, fecho))

    def resgatar(self, codigo: str, agora: datetime) -> int:
        # Devolve a percentagem de desconto
        # Recusar é uma exceção, e não False,
        # para ninguém dar o desconto por se esquecer de ver o resultado
        if not self._repositorio.gastar_voucher(codigo, agora):
            raise VoucherInvalido("Voucher inválido")
        return DESCONTO_EXPLORADOR
