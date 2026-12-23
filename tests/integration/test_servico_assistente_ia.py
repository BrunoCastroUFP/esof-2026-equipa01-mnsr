import gc
import tracemalloc
from uuid import uuid4
from unittest.mock import create_autospec

import pytest

from src.business.modelos import FaixaEtaria, Fonte, RespostaAssistente, TipoResposta
from src.business.servico_assistente_ia import ServicoAssistenteIA, ClienteRAG


FONTE = Fonte("Ficha da obra", "https://museusoaresdosreis.gov.pt/")


def criar_resposta(texto):
    return RespostaAssistente(TipoResposta.RESPONDIDA, texto, fontes=(FONTE,))


def test_consultar_obra_com_mock():
    # Configuração do Mock
    cliente_rag_mock= create_autospec(ClienteRAG)
    resposta_esperada= 'Escultura em mármore de António Soares dos Reis (1872).'
    cliente_rag_mock.consultar.return_value = criar_resposta(resposta_esperada)

    # Injetar o Mock no serviço
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_id = uuid4()
    resposta = servico.obter_informacao(sessao_id, 'O Desterro')

    # Verificar se o Mock foi usado corretamente
    cliente_rag_mock.consultar.assert_called_once_with(
        'O Desterro', (), None, FaixaEtaria.JOVEM
    )
    assert resposta.texto == 'Escultura em mármore de António Soares dos Reis (1872).'


def test_fechar_sessao_apaga_historico_antes_da_consulta_seguinte():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.side_effect = [
        criar_resposta("Resposta 1"),
        criar_resposta("Resposta 2"),
        criar_resposta("Resposta após fechar"),
    ]
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_id = uuid4()

    servico.obter_informacao(sessao_id, "Pergunta 1")
    servico.obter_informacao(sessao_id, "Pergunta 2")
    assert cliente_rag_mock.consultar.call_args_list[1].args[1] == (
        ("Pergunta 1", "Resposta 1"),
    )

    servico.fechar_sessao(sessao_id)
    servico.obter_informacao(sessao_id, "Pergunta após fechar")

    assert cliente_rag_mock.consultar.call_args_list[2].args[1] == ()


def test_historico_isolado_por_sessao_anonima():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.side_effect = [
        criar_resposta("Resposta A"),
        criar_resposta("Resposta B"),
        criar_resposta("Resposta A2"),
    ]
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_a = uuid4()
    sessao_b = uuid4()

    servico.obter_informacao(sessao_a, "Pergunta A")
    servico.obter_informacao(sessao_b, "Pergunta B")
    servico.obter_informacao(sessao_a, "Pergunta A2")

    assert cliente_rag_mock.consultar.call_args_list[1].args[1] == ()
    assert cliente_rag_mock.consultar.call_args_list[2].args[1] == (
        ("Pergunta A", "Resposta A"),
    )


def test_sessao_recusa_identificadores_que_nao_sejam_uuid_v4():
    servico = ServicoAssistenteIA(cliente_rag=create_autospec(ClienteRAG))

    with pytest.raises(ValueError, match="UUID v4"):
        servico.obter_informacao("visitante@example.com", "Pergunta")


def test_historico_tem_no_maximo_dez_trocas():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.side_effect = lambda pergunta, historico, obra_id, faixa_etaria: (
        criar_resposta(f"Resposta {pergunta}")
    )
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_id = uuid4()

    for indice in range(12):
        servico.obter_informacao(sessao_id, f"Pergunta {indice}")

    historico = cliente_rag_mock.consultar.call_args_list[-1].args[1]
    assert len(historico) == 10
    assert historico[0] == ("Pergunta 1", "Resposta Pergunta 1")
    assert historico[-1] == ("Pergunta 10", "Resposta Pergunta 10")


def test_fechar_sessao_liberta_memoria_do_historico():
    class ClienteRAGSemEstado:
        def consultar(
            self, pergunta, historico=(), obra_id=None, faixa_etaria=FaixaEtaria.JOVEM
        ):
            return criar_resposta(f"Resposta a {pergunta} ({len(historico)} trocas)")

    servico = ServicoAssistenteIA(cliente_rag=ClienteRAGSemEstado())
    sessao_id = uuid4()
    tracemalloc.start()
    try:
        for indice in range(10):
            servico.obter_informacao(sessao_id, f"{indice}:" + "x" * 250_000)
        gc.collect()
        memoria_antes = tracemalloc.get_traced_memory()[0]

        servico.fechar_sessao(sessao_id)
        gc.collect()
        memoria_depois = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()

    assert memoria_antes - memoria_depois > 1_000_000


def test_sessao_mais_antiga_sai_quando_se_atinge_o_maximo():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.return_value = criar_resposta("Resposta")
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock, max_sessoes=2)
    antiga, recente, nova = uuid4(), uuid4(), uuid4()

    servico.obter_informacao(antiga, "Pergunta")
    servico.obter_informacao(recente, "Pergunta")
    servico.obter_informacao(nova, "Pergunta")

    servico.obter_informacao(recente, "Outra")
    assert cliente_rag_mock.consultar.call_args.args[1] == (("Pergunta", "Resposta"),)
    servico.obter_informacao(antiga, "Outra")
    assert cliente_rag_mock.consultar.call_args.args[1] == ()


def test_resposta_sem_fonte_do_cliente_nao_chega_ao_visitante():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.return_value = RespostaAssistente(
        TipoResposta.RESPONDIDA, "O Desterrado é de Picasso."
    )
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_id = uuid4()

    resposta = servico.obter_informacao(sessao_id, "Quem fez O Desterrado?")

    assert resposta.tipo is TipoResposta.SEM_INFORMACAO
    assert "Picasso" not in resposta.texto
    # O texto inventado também não pode ficar no histórico, que dá contexto às perguntas seguintes
    servico.obter_informacao(sessao_id, "E quando?")
    historico = cliente_rag_mock.consultar.call_args.args[1]
    assert historico == (("Quem fez O Desterrado?", resposta.texto),)


def test_recusa_nao_cita_fontes():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.return_value = RespostaAssistente(
        TipoResposta.SEM_INFORMACAO, "Não sei.", fontes=(FONTE,), sugestoes=("Outra?",)
    )
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)

    resposta = servico.obter_informacao(uuid4(), "Quanto pesa?")

    assert resposta.fontes == ()
    assert resposta.sugestoes == ("Outra?",)


def test_faixa_etaria_chega_ao_cliente_e_nao_fica_guardada_na_sessao():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.return_value = criar_resposta("Resposta")
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)
    sessao_id = uuid4()

    servico.obter_informacao(sessao_id, "Pergunta", faixa_etaria=FaixaEtaria.CRIANCA)
    assert cliente_rag_mock.consultar.call_args.args[3] is FaixaEtaria.CRIANCA

    # O perfil vive no telemóvel: sem ele no pedido, o servidor não se lembra do anterior
    servico.obter_informacao(sessao_id, "Outra")
    assert cliente_rag_mock.consultar.call_args.args[3] is FaixaEtaria.JOVEM
    assert cliente_rag_mock.consultar.call_args.args[1] == (("Pergunta", "Resposta"),)


def test_resposta_sem_fonte_da_a_mensagem_simples_a_uma_crianca():
    cliente_rag_mock = create_autospec(ClienteRAG)
    cliente_rag_mock.consultar.return_value = RespostaAssistente(
        TipoResposta.RESPONDIDA, "Inventado."
    )
    servico = ServicoAssistenteIA(cliente_rag=cliente_rag_mock)

    resposta = servico.obter_informacao(uuid4(), "Pergunta", faixa_etaria=FaixaEtaria.CRIANCA)

    assert resposta.tipo is TipoResposta.SEM_INFORMACAO
    assert resposta.texto == "Não tenho informação suficiente para te responder com segurança."
