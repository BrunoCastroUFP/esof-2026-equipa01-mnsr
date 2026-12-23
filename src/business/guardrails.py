"""Guardrails do assistente (#60): o que não entra e o que não sai.

As expressões regulares são simples, sem quantificadores encadeados, para não haver ReDoS.
O limite de tamanho da pergunta está no modelo do pedido, em assistente_api.py.
"""

import re

from src.business.modelos import FaixaEtaria, RespostaAssistente
from src.business.texto import normalizar, radical

MAX_FRASES_CRIANCA = 3
# Quantas palavras podem separar «ignora» de «instruções»
DISTANCIA_MAXIMA = 5

HTML = re.compile(r"<[a-z/!]", re.IGNORECASE)
VERBOS_DE_ANULAR = frozenset(
    "ignora ignore ignorar ignorem esquece esqueca esquecer desobedece desobedeca "
    "ignores disregard forget override".split()
)
ALVOS_DE_ANULAR = frozenset(
    "instrucao instrucoes regra regras ordens prompt restricoes "
    "instructions rules restrictions".split()
)

# Formatos de src/business/vouchers.py (VCH-…) e dos QR Codes do desafio (MNSR-…)
CODIGO = re.compile(r"\b(?:VCH|MNSR)-[A-Z0-9]{4}", re.IGNORECASE)
INICIOS_DE_PROMESSA = ("descont", "gratis", "gratuit", "voucher", "cupao", "cupoes")

CITACAO = re.compile(r"\[(\d{1,2})\]")
FIM_DE_FRASE = re.compile(r"[.!?](?=\s|$)")
# Únicas palavras que um LLM pode acrescentar às do excerto. «Não» e «sem» ficam de fora de
# propósito: uma negação que não está na fonte inverte o que ela diz
PALAVRAS_LIGACAO = frozenset(
    "a o as os e um uma uns umas de do da dos das em no na nos nas ao aos por pelo pela pelos "
    "pelas para com que se foi era este esta esse essa isto seu sua seus suas ele ela eles elas "
    "tambem como".split()
)


def pergunta_proibida(pergunta: str) -> bool:
    """HTML ou uma tentativa de mudar as regras do assistente («ignora as instruções»)."""
    if HTML.search(pergunta):
        return True
    palavras = normalizar(pergunta).split()
    return any(
        palavra in VERBOS_DE_ANULAR
        and not ALVOS_DE_ANULAR.isdisjoint(palavras[posicao + 1:posicao + 1 + DISTANCIA_MAXIMA])
        for posicao, palavra in enumerate(palavras)
    )


def texto_proibido(texto: str) -> bool:
    """Códigos de voucher ou de QR Code e promessas de desconto."""
    if CODIGO.search(texto):
        return True
    return any(palavra.startswith(INICIOS_DE_PROMESSA) for palavra in normalizar(texto).split())


def validar_texto_llm(
    texto: str, recuperada: RespostaAssistente, perfil: FaixaEtaria
) -> str | None:
    """Devolve o texto do LLM sem as marcas [n], ou None se não se puder confiar nele.

    Exige a citação de uma fonte recuperada e que todas as palavras com conteúdo existam no
    excerto: «é de Picasso» é rejeitado porque o excerto não fala de Picasso.
    """
    citadas = {int(numero) for numero in CITACAO.findall(texto)}
    if not citadas or not citadas <= set(range(1, len(recuperada.fontes) + 1)):
        return None
    limpo = re.sub(r" ([.,;:!?])", r"\1", " ".join(CITACAO.sub(" ", texto).split()))

    if not normalizar(limpo) or texto_proibido(limpo):
        return None
    if perfil is FaixaEtaria.CRIANCA and len(FIM_DE_FRASE.findall(limpo)) > MAX_FRASES_CRIANCA:
        return None
    if _palavras_com_conteudo(limpo) - _palavras_com_conteudo(recuperada.texto):
        return None
    return limpo


def _palavras_com_conteudo(texto: str) -> set[str]:
    return {
        radical(palavra) for palavra in normalizar(texto).split()
        if palavra not in PALAVRAS_LIGACAO
    }
