"""Testes do cliente RAG local com a base de conhecimento real de data/."""

import json
import re
from pathlib import Path

import pytest

from scripts.carregar_conhecimento import ler_excertos
from src.business.cliente_rag_local import ClienteRAGLocal, ObraDesconhecidaError
from src.business.modelos import FaixaEtaria, Obra, TipoResposta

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
        # A pergunta de exemplo do enunciado, no ecrã da obra e com o título
        ("Porque é que esta estátua expressa tanta solidão?", "desterrado", "desterrado-significado"),
        ("Porque é que O Desterrado expressa tanta solidão?", None, "desterrado-significado"),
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
    assert resposta.texto == (
        "Não disponho de informação suficiente para responder com segurança."
    )
    assert resposta.fontes == ()
    assert "Flor Agreste" in resposta.sugestoes[0]


@pytest.mark.parametrize(
    ("pergunta", "obra_id"),
    [
        ("Quem pintou a Mona Lisa?", None),
        ("Quem pintou a Mona Lisa?", AUTORRETRATO),
        # Metade das palavras coincide com a ficha do Autorretrato, mas a obra é outra
        ("Qual é o significado do quadro Guernica?", AUTORRETRATO),
        ("Quem é o autor de O Pensador?", AUTORRETRATO),
        ("Onde fica a casa de banho do museu?", None),
        # A base diz onde a obra foi feita, não em que sala está
        ("Onde está O Desterrado?", None),
        ("Onde está esta obra?", AUTORRETRATO),
        # A base tem as datas de Teixeira Lopes, mas não o lugar onde nasceu
        ("Onde nasceu Teixeira Lopes?", None),
    ],
)
def test_assunto_fora_da_base_nao_recebe_a_fonte_de_outro_excerto(cliente, pergunta, obra_id):
    resposta = cliente.consultar(pergunta, (), obra_id)

    assert resposta.tipo is TipoResposta.SEM_INFORMACAO
    assert "Não disponho de informação suficiente" in resposta.texto
    assert resposta.fontes == ()


@pytest.mark.parametrize(
    ("pergunta", "obra_id", "esperado"),
    [
        ("Olá, bom dia! Podia dizer-me quem fez O Desterrado?", None, "desterrado-geral"),
        ("Em que cidade foi feito O Desterrado?", None, "desterrado-geral"),
        ("Quem é o artista que fez O Desterrado?", None, "desterrado-geral"),
        ("Que técnica foi usada neste quadro?", AUTORRETRATO, "autorretrato-geral"),
        ("Onde foi pintado?", AUTORRETRATO, "autorretrato-geral"),
        ("Onde está o museu?", None, "museu-edificio"),
    ],
)
def test_formas_naturais_de_perguntar_continuam_a_ter_resposta(
    cliente, pergunta, obra_id, esperado
):
    assert id_do_excerto(cliente.consultar(pergunta, (), obra_id)) == esperado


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


def contar_frases(texto):
    return len(re.findall(r"[.!?]+(?=\s|$)", texto))


@pytest.mark.parametrize("excerto", EXCERTOS, ids=lambda item: item.id)
def test_texto_para_criancas_tem_no_maximo_3_frases_curtas_e_sem_palavras_dificeis(excerto):
    # «Vocabulário simples» medido por frases curtas e por palavras que os textos evitam
    dificeis = (
        "romântic", "evasão", "enigmátic", "convenç", "simetria", "camafeu", "naturalista",
        "sintétic", "personific", "crispad", "matriz", "benfeitor", "neoclássic", "remessa",
        "presumivelmente", "discípul",
    )

    assert 1 <= contar_frases(excerto.texto_crianca) <= 3
    for frase in re.split(r"(?<=[.!?])\s", excerto.texto_crianca):
        assert len(frase.split()) <= 20
    assert not [palavra for palavra in dificeis if palavra in excerto.texto_crianca.lower()]


@pytest.mark.parametrize("excerto", EXCERTOS, ids=lambda item: item.id)
def test_texto_para_criancas_so_usa_datas_e_numeros_do_texto_verificado(excerto):
    numeros = set(re.findall(r"\d+", excerto.texto_crianca))

    assert numeros <= set(re.findall(r"\d+", excerto.texto))


@pytest.mark.parametrize(
    ("pergunta", "tipo"),
    [
        ("Qual a receita de bacalhau?", TipoResposta.FORA_DE_AMBITO),
        ("Qual o significado dos símbolos neste quadro?", TipoResposta.OBRA_POR_IDENTIFICAR),
        ("Quanto pesa O Desterrado?", TipoResposta.SEM_INFORMACAO),
    ],
)
def test_recusas_a_uma_crianca_tambem_sao_curtas_e_diferentes(cliente, pergunta, tipo):
    crianca = cliente.consultar(pergunta, (), None, FaixaEtaria.CRIANCA)
    jovem = cliente.consultar(pergunta, (), None, FaixaEtaria.JOVEM)

    assert crianca.tipo is jovem.tipo is tipo
    assert crianca.texto != jovem.texto
    assert contar_frases(crianca.texto) <= 3
    assert crianca.sugestoes == jovem.sugestoes


def test_perito_recebe_mais_um_excerto_da_mesma_obra_sem_repetir_a_fonte(cliente):
    por_id = {item.id: item for item in EXCERTOS}

    resposta = cliente.consultar(
        "Porque é que a estátua está triste?", (), "desterrado", FaixaEtaria.PERITO
    )

    assert resposta.texto == (
        f"{por_id['desterrado-significado'].texto} {por_id['desterrado-geral'].texto}"
    )
    assert resposta.fontes == (por_id["desterrado-geral"].fonte,)


def test_perito_sem_outro_excerto_do_mesmo_assunto_recebe_so_o_principal(cliente):
    resposta = cliente.consultar("Quando nasceu Henrique Pousão?", (), None, FaixaEtaria.PERITO)

    assert id_do_excerto(resposta) == "autor-pousao"
