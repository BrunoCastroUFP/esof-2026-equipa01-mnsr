"""
Modelos de domínio: as "coisas" do museu que todas as camadas partilham.
Pertence à camada de negócio e não importa nada do FastAPI nem da base de dados (ADR-001)
"""

from dataclasses import dataclass
from enum import Enum

# frozen=True
# torna a obra imutável: depois de criada, nenhuma camada lhe pode mudar os dados por engano
# @dataclass gera sozinho o construtor, a comparação (==) e a representação em texto
@dataclass(frozen=True)
class Obra:
    id: str
    titulo: str
    autor: str
    sala_id: str
    destaque: bool = False
    tempo_estimado: int = 10
    categoria: str = ""

@dataclass(frozen=True)
class Roteiro:
    tempo_solicitado: int
    tempo_total_estimado: int
    obras: tuple[Obra, ...]

@dataclass(frozen=True)
class Fonte:
    titulo: str
    url: str

@dataclass(frozen=True)
class ExcertoConhecimento:
    """Texto verificado da base de conhecimento, sempre com a fonte de onde veio.

    Com obra_id fala de uma obra; só com autor, de um artista; sem ambos, do museu.
    """
    id: str
    obra_id: str | None
    autor: str | None
    palavras_chave: tuple[str, ...]
    texto: str
    fonte: Fonte
    pergunta_exemplo: str = ""

class TipoResposta(str, Enum):
    RESPONDIDA = "respondida"
    FORA_DE_AMBITO = "fora_de_ambito"
    OBRA_POR_IDENTIFICAR = "obra_por_identificar"
    SEM_INFORMACAO = "sem_informacao"

@dataclass(frozen=True)
class RespostaAssistente:
    tipo: TipoResposta
    texto: str
    fontes: tuple[Fonte, ...] = ()
    sugestoes: tuple[str, ...] = ()
