"""
Testes unitários do ServicoVouchers (US-08)
Testam apenas as regras com um repositório falso: sem base de dados e sem API
"""

import re
from datetime import datetime, timezone
from unittest.mock import create_autospec

import pytest

from src.business.vouchers import RepositorioVouchers, ServicoVouchers, Voucher, VoucherInvalido

SESSAO = "6f1c2b9e-3d4a-4f5b-8c7d-1e2f3a4b5c6d"
HORAS_15H = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
HORAS_18H = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)


@pytest.fixture
def repositorio():
    falso = create_autospec(RepositorioVouchers, instance=True)
    # O falso devolve o voucher que recebeu, como a base de dados faz na primeira emissão
    falso.guardar_voucher.side_effect = lambda sessao_id, voucher: voucher
    return falso


def test_duas_obras_nao_dao_voucher(repositorio):
    repositorio.contar_descobertas.return_value = 2

    assert ServicoVouchers(repositorio).emitir(SESSAO, HORAS_15H) is None
    # Sem isto, um serviço que guardasse o voucher e devolvesse None passava no teste
    repositorio.guardar_voucher.assert_not_called()


def test_terceira_obra_da_voucher_valido_ate_ao_fecho(repositorio):
    # Cenário 1: o voucher vale até às 18h do próprio dia
    repositorio.contar_descobertas.return_value = 3

    voucher = ServicoVouchers(repositorio).emitir(SESSAO, HORAS_15H)

    assert voucher.expira_em == HORAS_18H
    # O formato é fixo: o guardrail do assistente de IA precisa dele para reconhecer um código
    assert re.fullmatch(r"VCH-[0-9A-F]{16}", voucher.codigo)


def test_codigo_nao_aparece_ao_escrever_o_voucher_num_log():
    assert "EXEMPLO-0000" not in repr(Voucher("EXEMPLO-0000", HORAS_18H))


def test_resgate_aceite_da_10_por_cento(repositorio):
    repositorio.gastar_voucher.return_value = True

    # 10 escrito à mão: se alguém mudar o desconto no código, o teste apanha
    assert ServicoVouchers(repositorio).resgatar("EXEMPLO-0000", HORAS_15H) == 10


def test_resgate_recusado_diz_voucher_invalido(repositorio):
    # Cenário 2: a mensagem é a que a issue pede
    repositorio.gastar_voucher.return_value = False

    with pytest.raises(VoucherInvalido, match="^Voucher inválido$"):
        ServicoVouchers(repositorio).resgatar("EXEMPLO-0000", HORAS_15H)
