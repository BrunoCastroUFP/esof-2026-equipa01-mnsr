"""
Testes unitários dos tipos de desafio e da DesafioFactory (Factory Method, sessão 11)
"""

from unittest.mock import create_autospec

import pytest

from src.business.caca_tesouro import (
    DesafioFactory,
    DesafioGamificado,
    DesafioQRCode,
    DesafioQuizTextual,
    QRCodeNaoReconhecido,
    RepositorioCacaTesouro,
    TipoDesafio,
    ValidadorQRCode,
)

SESSAO = "6f1c2b9e-3d4a-4f5b-8c7d-1e2f3a4b5c6d"
DADOS_QR = {"codigo": "MNSR-7F3K9Q", "obra_id": "desterrado", "pontos": 10}
DADOS_QUIZ = {
    "pergunta": "Quem esculpiu O Desterrado?",
    "resposta_certa": "Soares dos Reis",
    "obra_id": "desterrado",
    "pontos": 20,
}


@pytest.fixture
def quiz():
    return DesafioFactory.criar_desafio(TipoDesafio.QUIZ_TEXTUAL, DADOS_QUIZ)


@pytest.mark.parametrize(
    "tipo, dados, classe",
    [
        (TipoDesafio.QR_CODE, DADOS_QR, DesafioQRCode),
        (TipoDesafio.QUIZ_TEXTUAL, DADOS_QUIZ, DesafioQuizTextual),
    ],
)
def test_fabrica_cria_a_classe_de_cada_tipo(tipo, dados, classe):
    assert isinstance(DesafioFactory.criar_desafio(tipo, dados), classe)


def test_fabrica_recusa_tipo_desconhecido():
    # Não há tipo por omissão: um tipo que não está na lista é um erro
    with pytest.raises(ValueError):
        DesafioFactory.criar_desafio("audio", DADOS_QR)


def test_qr_code_so_aceita_o_codigo_exato():
    desafio = DesafioFactory.criar_desafio(TipoDesafio.QR_CODE, DADOS_QR)

    assert desafio.validar("MNSR-7F3K9Q")
    assert not desafio.validar("mnsr-7f3k9q")


@pytest.mark.parametrize("resposta", ["Soares dos Reis", "soares DOS reis", "  Soares  dos Reis "])
def test_quiz_ignora_maiusculas_e_espacos_a_mais(quiz, resposta):
    assert quiz.validar(resposta)


@pytest.mark.parametrize("resposta", ["", "Soares", "Rodin"])
def test_quiz_recusa_respostas_erradas(quiz, resposta):
    assert not quiz.validar(resposta)


def test_resposta_certa_nao_aparece_ao_escrever_o_quiz_num_log(quiz):
    assert "Soares dos Reis" not in repr(quiz)


class DesafioAudio(DesafioGamificado):
    # Um tipo que a app não conhece: só existe neste teste
    obra_id = "desterrado"
    pontos = 5

    def validar(self, resposta: str) -> bool:
        return resposta == "som-certo"


@pytest.fixture
def repositorio():
    falso = create_autospec(RepositorioCacaTesouro, instance=True)
    falso.obter_qr_code.return_value = DesafioAudio()
    falso.registar_descoberta.return_value = True
    falso.total_pontos.return_value = 5
    return falso


def test_tipo_novo_funciona_sem_mudar_o_validador(repositorio):
    # Princípio Aberto/Fechado: o ValidadorQRCode, que a rota usa, só conhece DesafioGamificado
    resultado = ValidadorQRCode(repositorio).validar(SESSAO, "som-certo")

    assert resultado.pontos_ganhos == 5


def test_resposta_recusada_pelo_desafio_nao_regista_nada(repositorio):
    # Quem decide se a resposta está certa é o validar() do próprio desafio
    with pytest.raises(QRCodeNaoReconhecido):
        ValidadorQRCode(repositorio).validar(SESSAO, "som-errado")

    repositorio.registar_descoberta.assert_not_called()
