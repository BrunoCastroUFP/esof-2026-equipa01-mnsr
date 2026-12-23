"""Testes end-to-end do assistente virtual (US-03 #4, US-06 #9 e US-09 #19), com SQLite temporário."""

import json
import logging
import re
import sqlite3
import time
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from scripts.carregar_conhecimento import ler_excertos
from src.business.modelos import Obra
from src.main import app
from src.persistence.conhecimento_repository import ConhecimentoRepositorySQLite
from src.persistence.obra_repository import ObraRepositorySQLite
from src.presentation import dependencias
from src.presentation.rate_limit import limitador_global

URL = "/api/assistente/perguntas"
CAMINHO_ACERVO = Path(__file__).resolve().parents[2] / "data" / "acervo.json"


@pytest.fixture(name="base_dados")
def fixture_base_dados(tmp_path, monkeypatch):
    caminho = tmp_path / "teste.sqlite3"
    monkeypatch.setattr(dependencias, "abrir_ligacao", lambda: sqlite3.connect(caminho))
    dependencias.obter_servico_assistente.cache_clear()
    limitador_global.limpar()
    yield caminho
    dependencias.obter_servico_assistente.cache_clear()
    limitador_global.limpar()


@pytest.fixture(name="cliente")
def fixture_cliente(base_dados):
    ligacao = sqlite3.connect(base_dados)
    obras = ObraRepositorySQLite(ligacao)
    obras.criar_tabela()
    obras.guardar_todas(
        [Obra(**dados) for dados in json.loads(CAMINHO_ACERVO.read_text(encoding="utf-8"))]
    )
    conhecimento = ConhecimentoRepositorySQLite(ligacao)
    conhecimento.criar_tabela()
    conhecimento.substituir_todos(ler_excertos())
    ligacao.close()
    return TestClient(app)


def perguntar(cliente, pergunta, sessao_id=None, **extra):
    pedido = {"sessao_id": str(sessao_id or uuid4()), "pergunta": pergunta, **extra}
    return cliente.post(URL, json=pedido)


def test_cenario_1_resposta_fundamentada_com_fonte_em_menos_de_3_segundos(cliente):
    # DADO QUE o visitante está no ecrã de detalhe de uma obra
    obra_id = "autorretrato-aurelia-de-souza"

    # QUANDO envia uma pergunta em linguagem natural
    inicio = time.perf_counter()
    resposta = perguntar(
        cliente, "Qual o significado dos símbolos neste quadro?", obra_id=obra_id
    )
    duracao = time.perf_counter() - inicio

    # ENTÃO recebe uma resposta da base de conhecimento em menos de 3,0 segundos
    assert resposta.status_code == 200
    assert duracao < 3.0
    corpo = resposta.json()
    assert corpo["tipo"] == "respondida"
    assert corpo["texto"] in {item.texto for item in ler_excertos() if item.obra_id == obra_id}
    # E pelo menos 1 fonte da obra consultada
    assert len(corpo["fontes"]) >= 1
    assert "Autorretrato" in corpo["fontes"][0]["titulo"]
    assert corpo["fontes"][0]["url"].startswith("https://museusoaresdosreis.gov.pt/")


def test_cenario_2_pergunta_fora_do_ambito_recusa_e_sugere_perguntas(cliente):
    # QUANDO o visitante pergunta algo sem relação com o museu
    corpo = perguntar(cliente, "Qual a receita de bacalhau?").json()

    # ENTÃO a app informa que é especialista apenas no acervo
    assert corpo["tipo"] == "fora_de_ambito"
    assert "especialista apenas no acervo" in corpo["texto"]
    # E sugere 2 ou 3 perguntas, que têm mesmo resposta
    assert 2 <= len(corpo["sugestoes"]) <= 3
    for sugestao in corpo["sugestoes"]:
        assert perguntar(cliente, sugestao).json()["tipo"] == "respondida"


def test_conversa_guarda_contexto_ate_a_sessao_ser_fechada(cliente):
    sessao_id = uuid4()
    perguntar(cliente, "O que simboliza a Infância de Caim?", sessao_id)

    assert "Teixeira Lopes" in perguntar(cliente, "E quem a fez?", sessao_id).json()["texto"]

    assert cliente.delete(f"/api/assistente/sessoes/{sessao_id}").status_code == 204
    assert perguntar(cliente, "E quem a fez?", sessao_id).json()["tipo"] == "fora_de_ambito"


def test_obra_inexistente_devolve_404(cliente):
    assert perguntar(cliente, "Quem fez esta obra?", obra_id="nao-existe").status_code == 404


@pytest.mark.parametrize(
    "alteracao",
    [{"pergunta": "   "}, {"pergunta": "x" * 501}, {"sessao_id": "ana@example.com"}, {"nome": "Ana"}],
)
def test_pedido_mal_formado_devolve_422(cliente, alteracao):
    pedido = {"sessao_id": str(uuid4()), "pergunta": "Quem fez O Desterrado?", **alteracao}

    assert cliente.post(URL, json=pedido).status_code == 422


def test_pergunta_nao_aparece_nos_logs(cliente, caplog):
    with caplog.at_level(logging.DEBUG):
        perguntar(cliente, "Chamo-me Ana Exemplo, quem fez O Desterrado?")

    assert "Pergunta ao assistente:" in caplog.text
    assert "Ana Exemplo" not in caplog.text


@pytest.mark.usefixtures("base_dados")
def test_sem_base_de_dados_carregada_devolve_503():
    assert perguntar(TestClient(app), "Quem fez O Desterrado?").status_code == 503


def test_us06_cenario_1_a_fonte_apresentada_e_a_do_excerto_recuperado(cliente):
    # DADO QUE a obra existe na base de conhecimento
    # QUANDO o visitante pergunta por ela
    inicio = time.perf_counter()
    corpo = perguntar(cliente, "Quem esculpiu O Desterrado?").json()
    duracao = time.perf_counter() - inicio

    # ENTÃO a resposta está fundamentada no excerto recuperado, em menos de 3,0 segundos
    assert duracao < 3.0
    assert "António Soares dos Reis" in corpo["texto"]
    excerto = next(item for item in ler_excertos() if item.texto == corpo["texto"])
    # E a fonte apresentada é a desse excerto
    assert corpo["fontes"] == [{"titulo": excerto.fonte.titulo, "url": excerto.fonte.url}]


@pytest.mark.parametrize(
    ("pergunta", "obra_id"),
    [
        ("Quem pintou a Mona Lisa?", None),
        ("Fala-me da Mona Lisa", None),
        ("Qual é o significado do quadro Guernica?", "autorretrato-aurelia-de-souza"),
        ("Quanto pesa O Desterrado?", None),
    ],
)
def test_us06_cenario_2_sem_documentos_diz_que_nao_tem_informacao(cliente, pergunta, obra_id):
    # QUANDO a base não tem informação para fundamentar uma resposta
    corpo = perguntar(cliente, pergunta, obra_id=obra_id).json()

    # ENTÃO o assistente di-lo ao visitante
    assert "Não disponho de informação suficiente para responder com segurança" in corpo["texto"]
    # E não inventa nem atribui fontes
    assert corpo["tipo"] != "respondida"
    assert corpo["fontes"] == []
    assert corpo["texto"] not in {item.texto for item in ler_excertos()}


def test_us09_cenario_1_crianca_recebe_ate_3_frases_simples_do_acervo(cliente):
    # DADO QUE o visitante escolheu o perfil "Criança"
    # QUANDO pergunta porque é que a estátua está triste, sobre O Desterrado
    corpo = perguntar(
        cliente,
        "Porque é que a estátua está triste?",
        obra_id="desterrado",
        faixa_etaria="crianca",
    ).json()

    # ENTÃO a resposta tem no máximo 3 frases e vocabulário simples
    assert corpo["tipo"] == "respondida"
    assert len(re.findall(r"[.!?]+(?=\s|$)", corpo["texto"])) <= 3
    assert "saudades" in corpo["texto"]
    assert "evasão" not in corpo["texto"]
    # E continua baseada só nos textos de curadoria, com a fonte
    excerto = next(item for item in ler_excertos() if item.id == "desterrado-significado")
    assert corpo["texto"] == excerto.texto_crianca
    assert corpo["fontes"] == [{"titulo": excerto.fonte.titulo, "url": excerto.fonte.url}]


def test_us09_cada_perfil_recebe_um_texto_diferente_e_sem_perfil_responde_como_jovem(cliente):
    pergunta = "Qual é o significado de O Desterrado?"
    textos = {
        faixa: perguntar(cliente, pergunta, faixa_etaria=faixa).json()["texto"]
        for faixa in ("crianca", "jovem", "perito")
    }

    assert len(set(textos.values())) == 3
    assert perguntar(cliente, pergunta).json()["texto"] == textos["jovem"]


@pytest.mark.parametrize(
    "dados",
    [
        {"faixa_etaria": 8},
        {"faixa_etaria": "8 anos"},
        {"faixa_etaria": "crianca", "idade": 8},
        {"faixa_etaria": "crianca", "nome": "Ana"},
    ],
)
def test_us09_cenario_2_so_aceita_a_faixa_etaria_e_nenhum_dado_pessoal(cliente, dados):
    assert perguntar(cliente, "Quem fez O Desterrado?", **dados).status_code == 422


def test_us09_cenario_2_o_perfil_nao_fica_no_servidor(cliente, caplog):
    sessao_id = uuid4()
    pergunta = "Quem fez O Desterrado?"
    with caplog.at_level(logging.DEBUG):
        crianca = perguntar(cliente, pergunta, sessao_id, faixa_etaria="crianca").json()
    seguinte = perguntar(cliente, pergunta, sessao_id).json()

    # O pedido seguinte da mesma sessão, sem perfil, não herda o anterior
    assert seguinte["texto"] != crianca["texto"]
    assert "crianca" not in caplog.text


def test_obra_fora_do_acervo_nao_e_encontrada(cliente):
    # QUANDO o visitante pergunta por uma obra que não é do museu
    resposta = perguntar(cliente, "Quem pintou a Mona Lisa?")

    # ENTÃO o assistente di-lo claramente e não cita fontes
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["tipo"] == "sem_informacao"
    assert "Obra não encontrada no acervo do MNSR." in corpo["texto"]
    assert corpo["fontes"] == []


def test_autor_de_o_desterrado_com_fonte(cliente):
    # QUANDO o visitante pergunta quem esculpiu O Desterrado
    resposta = perguntar(cliente, "Quem esculpiu O Desterrado?")

    # ENTÃO a resposta diz o autor e traz pelo menos uma fonte do museu
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["tipo"] == "respondida"
    assert "António Soares dos Reis" in corpo["texto"]
    assert corpo["fontes"][0]["url"].startswith("https://museusoaresdosreis.gov.pt/")
