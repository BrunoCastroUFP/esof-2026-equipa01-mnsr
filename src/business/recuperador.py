"""Recuperação de excertos por TF-IDF, em Python puro (#60).

TF-IDF: uma palavra vale mais quando aparece muito no excerto (TF) e pouco nos outros (IDF).
«Camafeu» distingue um excerto; «Porto», que está em muitos, quase não.
"""

import math
from collections import Counter
from typing import Protocol

from src.business.modelos import ExcertoConhecimento
from src.business.texto import normalizar, radical

PESO_PALAVRA_CHAVE = 2


class Recuperador(Protocol):
    def ordenar(
        self, termos: set[str], candidatos: list[ExcertoConhecimento]
    ) -> list[ExcertoConhecimento]:
        """Candidatos com algum dos termos, do mais para o menos relevante, com a sua fonte."""


class RecuperadorTFIDF:
    def __init__(self, excertos: list[ExcertoConhecimento]):
        self._frequencias = {excerto.id: self._contar(excerto) for excerto in excertos}
        documentos = Counter(
            termo for frequencias in self._frequencias.values() for termo in frequencias
        )
        # O +1 evita que uma palavra presente em todos os excertos valha zero
        self._idf = {
            termo: math.log(len(excertos) / quantos) + 1 for termo, quantos in documentos.items()
        }

    def ordenar(
        self, termos: set[str], candidatos: list[ExcertoConhecimento]
    ) -> list[ExcertoConhecimento]:
        pontos = {excerto.id: self._pontuar(termos, excerto) for excerto in candidatos}
        relevantes = [excerto for excerto in candidatos if pontos[excerto.id] > 0]
        # sorted é estável: em caso de empate fica a ordem da base de conhecimento
        return sorted(relevantes, key=lambda excerto: pontos[excerto.id], reverse=True)

    @staticmethod
    def _contar(excerto: ExcertoConhecimento) -> Counter[str]:
        # Conta cada radical uma vez no texto: repetir uma palavra não torna o excerto melhor
        frequencias = Counter({radical(palavra) for palavra in normalizar(excerto.texto).split()})
        for chave in {radical(chave) for chave in excerto.palavras_chave}:
            frequencias[chave] += PESO_PALAVRA_CHAVE
        return frequencias

    def _pontuar(self, termos: set[str], excerto: ExcertoConhecimento) -> float:
        frequencias = self._frequencias[excerto.id]
        return sum(frequencias[termo] * self._idf.get(termo, 0) for termo in termos)
