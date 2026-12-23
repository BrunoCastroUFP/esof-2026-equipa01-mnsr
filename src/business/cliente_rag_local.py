"""Cliente RAG local: procura na base de conhecimento e responde com o excerto encontrado.

A resposta é o próprio texto verificado, sem LLM a gerar frases novas. Assim não há
respostas inventadas (Carta de IA, compromisso 5) e cada resposta traz a sua fonte.
A faixa etária não muda a pesquisa, só o texto com que se responde (US-09).
"""

import re
from dataclasses import dataclass

from src.business.modelos import (
    ExcertoConhecimento,
    FaixaEtaria,
    Obra,
    RespostaAssistente,
    TipoResposta,
)
from src.business.recuperador import Recuperador, RecuperadorTFIDF
from src.business.servico_assistente_ia import Turno, mensagem_sem_informacao
from src.business.texto import normalizar, radicais, radical

MAX_SUGESTOES = 3
COBERTURA_MINIMA = 0.5
MENSAGEM_OBRA_NAO_ENCONTRADA = "Obra não encontrada no acervo do MNSR."

MENSAGEM_FORA_DE_AMBITO = (
    "Obrigado pela pergunta! Não disponho de informação suficiente para responder com "
    "segurança: sou especialista apenas no acervo e na história do Museu Nacional Soares "
    "dos Reis. "
    "Pode perguntar-me, por exemplo:"
)
MENSAGEM_OBRA_POR_IDENTIFICAR = (
    "Sobre que obra do museu é a pergunta? Indique o título ou abra o ecrã da obra."
)
MENSAGEM_FORA_DE_AMBITO_CRIANCA = (
    "Boa pergunta! Mas eu só sei falar das obras e da história do museu. "
    "Queres perguntar-me uma destas coisas?"
)
MENSAGEM_OBRA_POR_IDENTIFICAR_CRIANCA = (
    "De que obra do museu estás a falar? Diz-me o nome dela ou abre o ecrã da obra."
)


class ObraDesconhecidaError(ValueError):
    """Lançada quando o obra_id indicado não existe no acervo."""


# Palavras sem conteúdo para a pesquisa
PALAVRAS_VAZIAS = frozenset(
    "a o as os e ou um uma uns umas de do da dos das em no na nos nas ao aos por para com sem "
    "que qual quais como se me te lhe nos isto isso este esta estes estas esse essa deste desta "
    "deste desse dessa neste nesta nesse nessa ele ela seu sua seus suas foi e era ser sao sou "
    "esta estao tem ter ha the sobre mais fala falar fale diz diga dizer conta contar conte "
    "explica explicar explique pode podes gostava queria saber mim "
    "gostaria quero podia dizer pouco favor ola bom boa dia tarde obrigado obrigada "
    "foram usado usada usados usadas criacao seculo epoca tanto tanta".split()
)
# Contam para escolher o excerto, mas não provam sozinhas que ele responde à pergunta
INTERROGATIVAS = radicais("quem quando onde porque")
# A base só tem estas palavras-chave nos excertos que dizem mesmo o lugar ou a data
EXIGEM_PALAVRA_CHAVE = radicais("onde quando")
# Referências genéricas a uma obra: dizem que o tema é o acervo, não o que se quer saber
REFERENCIAS_OBRA = radicais(
    "obra quadro pintura pintor pintou pintar escultura esculpiu estátua busto peça museu"
)
# «Conta-me a história desta obra» pede a apresentação geral, se não houver excerto próprio
PEDIDOS_GERAIS = radicais("história apresentação informação resumo descrição")
VOCABULARIO_ACERVO = REFERENCIAS_OBRA | radicais(
    "autor artista arte símbolo significado técnica material retrato exposição"
)
# Outras grafias dos títulos e dos autores do acervo (já normalizadas)
VARIANTES = {
    "museu nacional de soares dos reis": "museu",
    "museu nacional soares dos reis": "museu",
    "museu soares dos reis": "museu",
    "auto retrato": "autorretrato",
    "aurelia de sousa": "aurelia de souza",
    "artista": "autor",
    "em que cidade": "onde",
    # Quem pergunta onde está uma obra quer a sala, e a base só diz onde ela foi feita
    "onde esta": "onde fica",
    "onde se encontra": "onde fica",
}

# Formas de nomear uma obra que podem não ser do acervo. Duas palavras seguidas com maiúscula
# são quase sempre um nome próprio; «este quadro» e «pintou isto» não nomeiam nada
NOME_COMPOSTO = re.compile(r"\b[A-ZÀ-Ý][a-zà-ÿ]+ [A-ZÀ-Ý][a-zà-ÿ]+")
NOME_DEPOIS_DE_QUADRO = re.compile(r"\b(?:quadro|pintura|escultura|estátua) «?([A-ZÀ-Ý][a-zà-ÿ]+)")
NOME_DEPOIS_DE_PINTOU = re.compile(r"\b(?:pintou|esculpiu) (?:o|a|os|as) ([a-z]+)")


@dataclass(frozen=True)
class _ExcertoIndexado:
    excerto: ExcertoConhecimento
    chaves: frozenset[str]
    texto: frozenset[str]


@dataclass(frozen=True)
class _Assunto:
    """Aquilo de que a pergunta fala e o que sobra dela depois de tirar os nomes."""
    candidatos: list[_ExcertoIndexado]
    termos: set[str]
    nomeado: bool


def _contem(texto: str, expressao: str) -> bool:
    return f" {expressao} " in f" {texto} "


def _sem(texto: str, expressao: str) -> str:
    return f" {texto} ".replace(f" {expressao} ", " ").strip()


def _nomes_autor(autor: str) -> tuple[str, str]:
    """Nome completo e apelido: «Henrique Pousão» também é só «Pousão»."""
    completo = normalizar(autor)
    return completo, completo.split(maxsplit=1)[-1].removeprefix("de ")


class ClienteRAGLocal:
    def __init__(
        self,
        obras: list[Obra],
        excertos: list[ExcertoConhecimento],
        recuperador: Recuperador | None = None,
    ):
        self._recuperador = recuperador or RecuperadorTFIDF(excertos)
        self._autores = {obra.id: obra.autor for obra in obras}
        self._titulos = {
            obra.id: re.sub(r"^(o|a|os|as) ", "", normalizar(obra.titulo)) for obra in obras
        }
        self._indice = [
            _ExcertoIndexado(
                excerto,
                chaves=frozenset(radical(chave) for chave in excerto.palavras_chave),
                texto=radicais(excerto.texto),
            )
            for excerto in excertos
        ]
        self._vocabulario = VOCABULARIO_ACERVO.union(
            INTERROGATIVAS, *(item.chaves | item.texto for item in self._indice)
        )

    def consultar(
        self,
        pergunta: str,
        historico: tuple[Turno, ...],
        obra_id: str | None = None,
        faixa_etaria: FaixaEtaria = FaixaEtaria.JOVEM,
    ) -> RespostaAssistente:
        if obra_id is not None and obra_id not in self._titulos:
            raise ObraDesconhecidaError("Obra desconhecida")

        texto = self._preparar(pergunta)
        assunto = self._identificar_assunto(texto, obra_id or self._obra_do_historico(historico))
        fala_do_acervo = assunto.nomeado or bool(radicais(texto) & VOCABULARIO_ACERVO)

        if not assunto.nomeado and self._nomeia_obra_desconhecida(pergunta, texto):
            return self._sem_informacao(
                faixa_etaria, assunto.candidatos, prefixo=f"{MENSAGEM_OBRA_NAO_ENCONTRADA} "
            )
        if not assunto.candidatos and not assunto.nomeado:
            return self._responder_sem_assunto(assunto.termos, fala_do_acervo, faixa_etaria)

        excerto = self._recuperar(assunto, fala_do_acervo)
        if excerto is not None:
            return self._responder_com(excerto, faixa_etaria)
        if fala_do_acervo:
            return self._sem_informacao(faixa_etaria, assunto.candidatos)
        return self._recusar(faixa_etaria)

    @staticmethod
    def _preparar(pergunta: str) -> str:
        texto = normalizar(pergunta)
        for variante, forma in VARIANTES.items():
            if _contem(texto, variante):
                texto = f" {texto} ".replace(f" {variante} ", f" {forma} ").strip()
        return texto

    def _nomeia_obra_desconhecida(self, pergunta: str, texto: str) -> bool:
        """«Quem pintou a Mona Lisa?»: fala de uma obra que não está no acervo."""
        nomes = [
            *NOME_COMPOSTO.findall(pergunta),
            *NOME_DEPOIS_DE_QUADRO.findall(pergunta),
            # No texto já normalizado, para apanhar «quem pintou a mona lisa»
            *NOME_DEPOIS_DE_PINTOU.findall(texto),
        ]
        return any(not radicais(nome) & self._vocabulario for nome in nomes)

    def _obra_nomeada(self, texto: str) -> str | None:
        for obra_id, titulo in self._titulos.items():
            if _contem(texto, titulo):
                return obra_id
        return None

    def _obra_do_historico(self, historico: tuple[Turno, ...]) -> str | None:
        # Permite «E quem a fez?» depois de uma pergunta que nomeou a obra
        for pergunta, _resposta in reversed(historico):
            obra_id = self._obra_nomeada(self._preparar(pergunta))
            if obra_id is not None:
                return obra_id
        return None

    def _identificar_assunto(self, texto: str, obra_contexto: str | None) -> _Assunto:
        # O que a pergunta nomeia vale mais do que a obra aberta no ecrã ou no histórico
        obra_id = self._obra_nomeada(texto)
        if obra_id is not None:
            resto = _sem(texto, self._titulos[obra_id])
            for nome in _nomes_autor(self._autores[obra_id]):
                resto = _sem(resto, nome)
            return _Assunto(self._excertos_da_obra(obra_id), self._termos(resto), True)

        for autor in dict.fromkeys(self._autores.values()):
            for nome in _nomes_autor(autor):
                if _contem(texto, nome):
                    termos = self._termos(_sem(texto, nome))
                    return _Assunto(self._excertos_do_autor(autor), termos, True)

        if _contem(texto, "museu"):
            do_museu = [
                item for item in self._indice
                if item.excerto.obra_id is None and item.excerto.autor is None
            ]
            return _Assunto(do_museu, self._termos(texto), True)

        candidatos = [] if obra_contexto is None else self._excertos_da_obra(obra_contexto)
        # Uma obra aberta sem excertos continua a ser um assunto identificado
        nomeado = obra_contexto is not None and not candidatos
        return _Assunto(candidatos, self._termos(texto), nomeado)

    def _excertos_da_obra(self, obra_id: str) -> list[_ExcertoIndexado]:
        autor = self._autores[obra_id]
        return [item for item in self._indice if item.excerto.obra_id == obra_id] + [
            item for item in self._indice if item.excerto.autor == autor
        ]

    def _excertos_do_autor(self, autor: str) -> list[_ExcertoIndexado]:
        return [item for item in self._indice if item.excerto.autor == autor] + [
            item for item in self._indice
            if item.excerto.obra_id and self._autores.get(item.excerto.obra_id) == autor
        ]

    @staticmethod
    def _termos(texto: str) -> set[str]:
        palavras = [palavra for palavra in texto.split() if palavra not in PALAVRAS_VAZIAS]
        return {radical(palavra) for palavra in palavras} - REFERENCIAS_OBRA

    def _recuperar(self, assunto: _Assunto, fala_do_acervo: bool) -> ExcertoConhecimento | None:
        if not assunto.candidatos:
            return None
        if not assunto.termos:
            # «Fala-me de O Desterrado»: serve a apresentação geral, que é o primeiro excerto
            return assunto.candidatos[0].excerto if fala_do_acervo else None

        # Uma palavra que não existe em toda a base («Guernica», «casa de banho») mostra que
        # se pergunta por outra coisa: não se atribui a fonte de um excerto parecido (US-06)
        if assunto.termos - self._vocabulario:
            return None
        relevantes = self._recuperador.ordenar(
            assunto.termos,
            [
                item.excerto for item in assunto.candidatos
                if self._fundamenta(item, assunto, fala_do_acervo)
            ],
        )
        if relevantes:
            return relevantes[0]
        if fala_do_acervo and assunto.termos <= PEDIDOS_GERAIS:
            return assunto.candidatos[0].excerto
        return None

    @staticmethod
    def _fundamenta(item: _ExcertoIndexado, assunto: _Assunto, fala_do_acervo: bool) -> bool:
        if not (assunto.termos & EXIGEM_PALAVRA_CHAVE) <= item.chaves:
            return False
        # «autor» não prova que se fala da obra aberta: «Quem é o autor de O Pensador?»
        essenciais = (assunto.termos - INTERROGATIVAS - {"autor"}) or assunto.termos
        encontrados = essenciais & (item.chaves | item.texto)
        # Sem o nome da obra na pergunta, uma palavra em comum pode ser acaso («capital de
        # Itália» no ecrã de uma paisagem italiana): exige-se tudo
        minimo = COBERTURA_MINIMA if assunto.nomeado and fala_do_acervo else 1
        return len(encontrados) / len(essenciais) >= minimo

    def _responder_sem_assunto(
        self, termos: set[str], fala_do_acervo: bool, faixa_etaria: FaixaEtaria
    ) -> RespostaAssistente:
        # Sem obra, autor ou museu na pergunta, só se responde quando todas as palavras
        # são palavras-chave de um único excerto (ex.: «Quem é Caim?»)
        essenciais = termos - INTERROGATIVAS
        exatos = [item for item in self._indice if essenciais and essenciais <= item.chaves]
        if len(exatos) == 1:
            return self._responder_com(exatos[0].excerto, faixa_etaria)
        if fala_do_acervo and termos - self._vocabulario:
            # «Quem pintou a Mona Lisa?»: a obra foi dita, mas não está na base
            return self._sem_informacao(faixa_etaria)
        if fala_do_acervo:
            return RespostaAssistente(
                TipoResposta.OBRA_POR_IDENTIFICAR,
                MENSAGEM_OBRA_POR_IDENTIFICAR_CRIANCA
                if faixa_etaria is FaixaEtaria.CRIANCA
                else MENSAGEM_OBRA_POR_IDENTIFICAR,
                sugestoes=self._sugerir(),
            )
        return self._recusar(faixa_etaria)

    def _responder_com(
        self, excerto: ExcertoConhecimento, faixa_etaria: FaixaEtaria
    ) -> RespostaAssistente:
        if faixa_etaria is FaixaEtaria.CRIANCA:
            texto = excerto.texto_crianca or excerto.texto
            return RespostaAssistente(TipoResposta.RESPONDIDA, texto, fontes=(excerto.fonte,))

        excertos = [excerto]
        if faixa_etaria is FaixaEtaria.PERITO:
            excertos += self._complemento(excerto)
        return RespostaAssistente(
            TipoResposta.RESPONDIDA,
            " ".join(item.texto for item in excertos),
            # Dois excertos da mesma ficha citam-na uma só vez
            fontes=tuple(dict.fromkeys(item.fonte for item in excertos)),
        )

    def _complemento(self, excerto: ExcertoConhecimento) -> list[ExcertoConhecimento]:
        """Outro excerto verificado sobre a mesma obra, autor ou museu, se existir."""
        mesmo_assunto = [
            item.excerto for item in self._indice
            if item.excerto.id != excerto.id
            and (item.excerto.obra_id, item.excerto.autor) == (excerto.obra_id, excerto.autor)
        ]
        return mesmo_assunto[:1]

    def _sem_informacao(
        self,
        faixa_etaria: FaixaEtaria,
        preferidos: list[_ExcertoIndexado] | None = None,
        prefixo: str = "",
    ) -> RespostaAssistente:
        return RespostaAssistente(
            TipoResposta.SEM_INFORMACAO,
            prefixo + mensagem_sem_informacao(faixa_etaria),
            sugestoes=self._sugerir(preferidos),
        )

    def _recusar(self, faixa_etaria: FaixaEtaria) -> RespostaAssistente:
        return RespostaAssistente(
            TipoResposta.FORA_DE_AMBITO,
            MENSAGEM_FORA_DE_AMBITO_CRIANCA
            if faixa_etaria is FaixaEtaria.CRIANCA
            else MENSAGEM_FORA_DE_AMBITO,
            sugestoes=self._sugerir(),
        )

    def _sugerir(self, preferidos: list[_ExcertoIndexado] | None = None) -> tuple[str, ...]:
        # Só perguntas da própria base: garante que as sugestões têm resposta
        perguntas = [
            item.excerto.pergunta_exemplo
            for item in [*(preferidos or []), *self._indice]
            if item.excerto.pergunta_exemplo
        ]
        return tuple(dict.fromkeys(perguntas))[:MAX_SUGESTOES]
