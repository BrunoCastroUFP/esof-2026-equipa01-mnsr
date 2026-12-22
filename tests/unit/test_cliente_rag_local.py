"""Testes do cliente RAG local com a base de conhecimento real de data/."""

import json
from pathlib import Path

import pytest

from scripts.carregar_conhecimento import ler_excertos
from src.business.cliente_rag_local import ClienteRAGLocal, ObraDesconhecidaError
from src.business.modelos import Obra, TipoResposta

CAMINHO_ACERVO = Path(__file__).resolve().parents[2] / "data" / "acervo.json"
AUTORRETRATO = "autorretrato-aurelia-de-souza"
CAPRI = "casas-brancas-de-capri"
EXCERTOS = ler_excertos()
OBRAS = [Obra(**dados) for dados in json.loads(CAMINHO_ACERVO.read_text(encoding="utf-8"))]


@pytest.fixture(name="cliente")
def fixture_cliente():
    return ClienteRAGLocal(OBRAS, EXCERTOS)


def id_do_excerto(resposta):
    return next((item.id for item in EXCERTOS if item.texto == resposta.texto), None)


@pytest.mark.parametrize(
    ("pergunta", "obra_id", "esperado"),
    [
        ("Qual o significado dos símbolos neste quadro?", AUTORRETRATO, "autorretrato-significado"),
        ("Porque tem um casaco vermelho?", AUTORRETRATO, "autorretrato-composicao"),
        ("Quem fez O Desterrado?", None, "desterrado-geral"),
        ("Fala-me de O Desterrado", None, "desterrado-geral"),
        ("Em que ano foi pintado o auto-retrato da Aurélia de Sousa?", None, "autorretrato-geral"),
        ("Quem é Caim?", None, "caim-significado"),
        ("Quando nasceu Henrique Pousão?", None, "autor-pousao"),
        ("Onde nasceu o autor desta obra?", CAPRI, "autor-pousao"),
        ("Quando foi fundado o Museu Nacional Soares dos Reis?", None, "museu-historia"),
        ("Onde fica o museu?", None, "museu-edificio"),
        # O que a pergunta nomeia vale mais do que a obra aberta no ecrã
        ("Quem foi a modelo de Flor Agreste?", AUTORRETRATO, "flor-modelo"),
    ],
)
def test_pergunta_sobre_o_acervo_tem_resposta_com_fonte(cliente, pergunta, obra_id, esperado):
    resposta = cliente.consultar(pergunta, (), obra_id)

    assert resposta.tipo is TipoResposta.RESPONDIDA
    assert id_do_excerto(resposta) == esperado
    assert len(resposta.fontes) >= 1


@pytest.mark.parametrize(
    ("pergunta", "obra_id"),
    [
        ("Qual a receita de bacalhau?", None),
        ("Qual a receita de bacalhau?", AUTORRETRATO),
        ("Quem é o presidente?", AUTORRETRATO),
        ("Qual é a capital de Itália?", None),
        ("Qual é a capital de Itália?", CAPRI),
        ("???", None),
    ],
)
def test_pergunta_fora_do_ambito_e_recusada_com_sugestoes(cliente, pergunta, obra_id):
    resposta = cliente.consultar(pergunta, (), obra_id)

    assert resposta.tipo is TipoResposta.FORA_DE_AMBITO
    assert "especialista apenas no acervo" in resposta.texto
    assert 2 <= len(resposta.sugestoes) <= 3
    assert resposta.fontes == ()


def test_todas_as_perguntas_de_exemplo_tem_a_resposta_certa(cliente):
    exemplos = [item for item in EXCERTOS if item.pergunta_exemplo]

    assert {item.obra_id for item in exemplos} == {obra.id for obra in OBRAS}
    for item in exemplos:
        assert id_do_excerto(cliente.consultar(item.pergunta_exemplo, ())) == item.id


def test_sem_informacao_diz_que_nao_sabe_e_sugere_primeiro_a_mesma_obra(cliente):
    resposta = cliente.consultar("Quanto pesa a escultura Flor Agreste?", ())

    assert resposta.tipo is TipoResposta.SEM_INFORMACAO
    assert resposta.texto == "Não sei responder com a informação disponível."
    assert resposta.fontes == ()
    assert "Flor Agreste" in resposta.sugestoes[0]


def test_obra_sem_excertos_nao_inventa_resposta():
    cliente = ClienteRAGLocal([Obra("nova", "Obra Nova", "Autor Novo", "S9")], EXCERTOS)

    resposta = cliente.consultar("Qual o significado desta obra?", (), "nova")

    assert resposta.tipo is TipoResposta.SEM_INFORMACAO


def test_pergunta_sem_obra_pede_para_a_identificar(cliente):
    resposta = cliente.consultar("Qual o significado dos símbolos neste quadro?", ())

    assert resposta.tipo is TipoResposta.OBRA_POR_IDENTIFICAR


def test_historico_da_o_contexto_da_pergunta_seguinte(cliente):
    historico = (("O que simboliza a Infância de Caim?", "..."),)

    resposta = cliente.consultar("E quem a fez?", historico)

    assert id_do_excerto(resposta) == "caim-geral"


def test_obra_desconhecida_e_recusada(cliente):
    with pytest.raises(ObraDesconhecidaError):
        cliente.consultar("Quem fez esta obra?", (), "nao-existe")


def test_base_de_conhecimento_esta_ligada_ao_acervo_e_tem_fontes_oficiais():
    ids = {obra.id for obra in OBRAS}
    autores = {obra.autor for obra in OBRAS}
    for item in EXCERTOS:
        assert item.obra_id is None or item.obra_id in ids
        assert item.autor is None or item.autor in autores
        assert item.fonte.titulo
        assert item.fonte.url.startswith("https://museusoaresdosreis.gov.pt/")
