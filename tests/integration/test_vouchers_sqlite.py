"""
Testes de integração dos vouchers (US-08)
O serviço e o SQLite são os verdadeiros: provam as garantias que só a base de dados dá
"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

import pytest

from src.business.caca_tesouro import DesafioQRCode
from src.business.vouchers import ServicoVouchers, VoucherInvalido
from src.persistence.caca_tesouro_repository import CacaTesouroRepositorySQLite

SESSAO_A = "6f1c2b9e-3d4a-4f5b-8c7d-1e2f3a4b5c6d"
SESSAO_B = "0a9b8c7d-6e5f-4a3b-9c2d-1e0f9a8b7c6d"
HORAS_15H = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
HORAS_17H59 = datetime(2026, 12, 9, 17, 59, 59, tzinfo=timezone.utc)
HORAS_18H = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)

# Quatro QR de quatro obras diferentes
QR_CODES = [DesafioQRCode(f"MNSR-TESTE{n}", f"obra-{n}", 10) for n in range(1, 5)]


@pytest.fixture
def repositorio():
    ligacao = sqlite3.connect(":memory:")
    repo = CacaTesouroRepositorySQLite(ligacao)
    repo.criar_tabelas()
    yield repo
    ligacao.close()


def encontrar(repositorio, sessao_id, qr_codes):
    for qr_code in qr_codes:
        repositorio.registar_descoberta(sessao_id, qr_code)


def test_quarta_obra_devolve_o_mesmo_voucher(repositorio):
    servico = ServicoVouchers(repositorio)
    encontrar(repositorio, SESSAO_A, QR_CODES[:3])
    a_terceira = servico.emitir(SESSAO_A, HORAS_15H)
    encontrar(repositorio, SESSAO_A, QR_CODES[3:])

    assert a_terceira is not None
    assert servico.emitir(SESSAO_A, HORAS_15H) == a_terceira


def test_terceira_e_quarta_ao_mesmo_tempo_nao_perdem_o_voucher(repositorio):
    # As duas leituras gravam antes de qualquer uma contar: a contagem salta de 2 para 4
    # Com a regra "exatamente 3", esta sessão nunca recebia o voucher
    encontrar(repositorio, SESSAO_A, QR_CODES)

    assert ServicoVouchers(repositorio).emitir(SESSAO_A, HORAS_15H) is not None


def test_mesma_obra_lida_tres_vezes_nao_da_voucher(repositorio):
    encontrar(repositorio, SESSAO_A, [QR_CODES[0]] * 3)

    assert ServicoVouchers(repositorio).emitir(SESSAO_A, HORAS_15H) is None


def test_obras_de_uma_sessao_nao_contam_para_outra(repositorio):
    encontrar(repositorio, SESSAO_A, QR_CODES[:3])

    assert ServicoVouchers(repositorio).emitir(SESSAO_B, HORAS_15H) is None


def test_duas_emissoes_em_simultaneo_dao_um_so_voucher(tmp_path):
    # Um ficheiro e não ":memory:": em memória, cada ligação teria a sua própria base de dados
    caminho = tmp_path / "teste.sqlite3"
    ligacao = sqlite3.connect(caminho)
    repo = CacaTesouroRepositorySQLite(ligacao)
    repo.criar_tabelas()
    encontrar(repo, SESSAO_A, QR_CODES[:3])
    ligacao.close()

    # A barreira segura as duas threads e solta-as ao mesmo tempo
    partida = Barrier(2, timeout=5)

    def emitir(_):
        # Cada thread com a sua ligação, como dois pedidos HTTP
        ligacao_da_thread = sqlite3.connect(caminho)
        try:
            partida.wait()
            servico = ServicoVouchers(CacaTesouroRepositorySQLite(ligacao_da_thread))
            return servico.emitir(SESSAO_A, HORAS_15H).codigo
        finally:
            ligacao_da_thread.close()

    with ThreadPoolExecutor(max_workers=2) as threads:
        primeiro, segundo = threads.map(emitir, range(2))

    assert primeiro == segundo


@pytest.fixture
def codigo(repositorio):
    # Um voucher acabado de emitir, pronto a usar na loja
    encontrar(repositorio, SESSAO_A, QR_CODES[:3])
    return ServicoVouchers(repositorio).emitir(SESSAO_A, HORAS_15H).codigo


def test_voucher_so_se_usa_uma_vez(repositorio, codigo):
    # Cenário 2: voucher já usado
    servico = ServicoVouchers(repositorio)

    assert servico.resgatar(codigo, HORAS_15H) == 10
    with pytest.raises(VoucherInvalido):
        servico.resgatar(codigo, HORAS_15H)


def test_voucher_expira_HORAS_18H_em_ponto(repositorio, codigo):
    # Cenário 2: voucher expirado. Testa os dois lados do limite
    servico = ServicoVouchers(repositorio)

    with pytest.raises(VoucherInvalido):
        servico.resgatar(codigo, HORAS_18H)
    # A tentativa recusada não gastou o voucher: um segundo antes do fecho ainda vale
    assert servico.resgatar(codigo, HORAS_17H59) == 10


@pytest.mark.parametrize("codigo_falso", ["VCH-0000000000000000", "x' OR '1'='1"])
def test_codigo_falso_nao_gasta_vouchers(repositorio, codigo, codigo_falso):
    # Com SQL montado por f-strings, o segundo código gastava os vouchers de toda a gente
    servico = ServicoVouchers(repositorio)

    with pytest.raises(VoucherInvalido):
        servico.resgatar(codigo_falso, HORAS_15H)
    assert servico.resgatar(codigo, HORAS_15H) == 10
