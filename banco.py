"""Um documento por casa. O código de acesso nunca é gravado em texto puro."""

import json
import os
import secrets
import sqlite3
from contextlib import closing
from hashlib import sha256


def conectar():
    db = sqlite3.connect(os.getenv("COZINHE_DB", "cozinhe.sqlite3"))
    db.execute("""CREATE TABLE IF NOT EXISTS casas
                  (id TEXT PRIMARY KEY, versao INTEGER, dados TEXT)""")
    return db


def identificar(codigo):
    return sha256(codigo.strip().encode()).hexdigest()


def criar():
    codigo = secrets.token_urlsafe(24)
    with closing(conectar()) as db, db:
        db.execute(
            "INSERT INTO casas VALUES (?, 0, ?)",
            (identificar(codigo), json.dumps({"itens": [], "compras": {}})),
        )
    return codigo


def ler(casa):
    with closing(conectar()) as db:
        linha = db.execute(
            "SELECT versao, dados FROM casas WHERE id=?", (casa,)
        ).fetchone()
    if linha:
        return linha[0], json.loads(linha[1])


def salvar(casa, versao, dados):
    # Se outro celular já salvou, nunca sobrescrever a alteração mais recente.
    with closing(conectar()) as db, db:
        resultado = db.execute(
            """UPDATE casas SET dados=?, versao=versao+1
                                  WHERE id=? AND versao=?""",
            (json.dumps(dados), casa, versao),
        )
        return resultado.rowcount == 1
