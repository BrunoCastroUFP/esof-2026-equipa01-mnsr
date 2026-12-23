"""Comparação de texto em português: sem maiúsculas, acentos nem pontuação."""

import re
import unicodedata

TAMANHO_RADICAL = 5


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos nem pontuação: «Símbolos?» passa a «simbolos»."""
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    sem_acentos = "".join(letra for letra in decomposto if not unicodedata.combining(letra))
    return " ".join(re.findall(r"[a-z0-9]+", sem_acentos))


def radical(palavra: str) -> str:
    """Aproxima palavras da mesma família: «símbolo» e «simboliza» dão «simbo»."""
    return normalizar(palavra)[:TAMANHO_RADICAL].rstrip("s")


def radicais(palavras: str) -> frozenset[str]:
    return frozenset(radical(palavra) for palavra in normalizar(palavras).split())
