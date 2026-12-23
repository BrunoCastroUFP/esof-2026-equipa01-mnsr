"""Repositório da base de conhecimento do assistente em SQLite."""

import json
import sqlite3

from src.business.modelos import ExcertoConhecimento, Fonte

SQL_CRIAR_TABELA = """
CREATE TABLE IF NOT EXISTS conhecimento (
    posicao INTEGER PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    obra_id TEXT,
    autor TEXT,
    palavras_chave TEXT NOT NULL,
    texto TEXT NOT NULL,
    fonte_titulo TEXT NOT NULL,
    fonte_url TEXT NOT NULL,
    pergunta_exemplo TEXT NOT NULL DEFAULT '',
    texto_crianca TEXT NOT NULL DEFAULT ''
)
"""


class ConhecimentoRepositorySQLite:
    def __init__(self, ligacao: sqlite3.Connection):
        self._ligacao = ligacao

    def criar_tabela(self) -> None:
        self._ligacao.execute(SQL_CRIAR_TABELA)
        # Uma base criada antes da US-09 não tem esta coluna, e o CREATE não a acrescenta
        colunas = {linha[1] for linha in self._ligacao.execute("PRAGMA table_info(conhecimento)")}
        if "texto_crianca" not in colunas:
            self._ligacao.execute(
                "ALTER TABLE conhecimento ADD COLUMN texto_crianca TEXT NOT NULL DEFAULT ''"
            )

    def substituir_todos(self, excertos: list[ExcertoConhecimento]) -> None:
        # Apaga e volta a gravar numa só transação: um excerto retirado do JSON
        # por estar errado não pode continuar a ser usado nas respostas
        with self._ligacao:
            self._ligacao.execute("DELETE FROM conhecimento")
            self._ligacao.executemany(
                "INSERT INTO conhecimento VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        posicao,
                        excerto.id,
                        excerto.obra_id,
                        excerto.autor,
                        json.dumps(excerto.palavras_chave, ensure_ascii=False),
                        excerto.texto,
                        excerto.fonte.titulo,
                        excerto.fonte.url,
                        excerto.pergunta_exemplo,
                        excerto.texto_crianca,
                    )
                    for posicao, excerto in enumerate(excertos)
                ],
            )

    def listar_todos(self) -> list[ExcertoConhecimento]:
        linhas = self._ligacao.execute(
            "SELECT id, obra_id, autor, palavras_chave, texto, fonte_titulo, fonte_url, "
            "pergunta_exemplo, texto_crianca FROM conhecimento ORDER BY posicao"
        ).fetchall()
        return [
            ExcertoConhecimento(
                id=excerto_id,
                obra_id=obra_id,
                autor=autor,
                palavras_chave=tuple(json.loads(palavras_chave)),
                texto=texto,
                fonte=Fonte(fonte_titulo, fonte_url),
                pergunta_exemplo=pergunta_exemplo,
                texto_crianca=texto_crianca,
            )
            for (
                excerto_id, obra_id, autor, palavras_chave, texto,
                fonte_titulo, fonte_url, pergunta_exemplo, texto_crianca,
            ) in linhas
        ]
