"""Identidades pessoais e acesso a despensas compartilhadas."""

from contextlib import closing
from hashlib import scrypt
import re
import secrets
import time

from banco import conectar, identificar


def abrir():
    db = conectar()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS contas (
        id TEXT PRIMARY KEY, login TEXT UNIQUE, sal BLOB, senha BLOB);
    CREATE TABLE IF NOT EXISTS membros (
        usuario TEXT, casa TEXT, dono INTEGER, PRIMARY KEY(usuario,casa));
    CREATE TABLE IF NOT EXISTS convites (
        codigo TEXT PRIMARY KEY, casa TEXT UNIQUE, expira INTEGER);
    CREATE TABLE IF NOT EXISTS tentativas (
        alvo TEXT PRIMARY KEY, inicio INTEGER, total INTEGER);
    """)
    return db


def limitar(login):
    agora = int(time.time())
    with closing(abrir()) as db, db:
        db.execute("DELETE FROM tentativas WHERE inicio<=?", (agora - 300,))
        db.execute(
            """INSERT INTO tentativas VALUES (?,?,1)
                    ON CONFLICT(alvo) DO UPDATE SET total=total+1""",
            (login, agora),
        )
        total = db.execute(
            "SELECT total FROM tentativas WHERE alvo=?", (login,)
        ).fetchone()[0]
    if total > 8:
        raise ValueError("Muitas tentativas. Aguarde cinco minutos.")


def derivar(senha, sal):
    return scrypt(senha.encode(), salt=sal, n=2**15, r=8, p=3, maxmem=64 * 1024**2)


def autenticar(email, senha, cadastro=False):
    email = email.strip().casefold()
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Revise o endereço de e-mail.")
    login = "email:" + email
    limitar(login)
    with closing(abrir()) as db, db:
        conta = db.execute(
            "SELECT id,sal,senha FROM contas WHERE login=?", (login,)
        ).fetchone()
        if cadastro and not 12 <= len(senha.strip()) <= 128:
            raise ValueError("Escolha uma senha de 12 a 128 caracteres.")
        sal = conta[1] if conta else secrets.token_bytes(16)
        resultado = derivar(senha, sal)
        if cadastro:
            usuario = secrets.token_hex(16)
            if not db.execute(
                "INSERT OR IGNORE INTO contas VALUES(?,?,?,?)",
                (usuario, login, sal, resultado),
            ).rowcount:
                raise ValueError(
                    "Não foi possível cadastrar. Se já tiver uma conta, use Entrar."
                )
        elif conta and secrets.compare_digest(conta[2], resultado):
            usuario = conta[0]
        else:
            raise ValueError("E-mail ou senha incorretos.")
        db.execute("DELETE FROM tentativas WHERE alvo=?", (login,))
        return usuario


def google(sub):
    # O Google identifica a conta pelo sub. Não mesclar com e-mails locais não verificados.
    login = "google:" + sub
    with closing(abrir()) as db, db:
        db.execute(
            "INSERT OR IGNORE INTO contas(id,login) VALUES (?,?)",
            (secrets.token_hex(16), login),
        )
        return db.execute("SELECT id FROM contas WHERE login=?", (login,)).fetchone()[0]


def casas(usuario):
    with closing(abrir()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM contas WHERE id=?", (usuario,)).fetchone():
            return {}
        lista = dict(
            db.execute(
                "SELECT casa,dono FROM membros WHERE usuario=? ORDER BY rowid",
                (usuario,),
            )
        )
        if not lista:
            casa = secrets.token_hex(32)
            db.execute(
                "INSERT INTO casas VALUES(?,0,?)", (casa, '{"itens":[],"compras":{}}')
            )
            db.execute("INSERT INTO membros VALUES(?,?,1)", (usuario, casa))
            lista[casa] = 1
        return lista


def convidar(usuario, casa, cancelar=False):
    with closing(abrir()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute(
            "SELECT 1 FROM membros WHERE usuario=? AND casa=? AND dono=1",
            (usuario, casa),
        ).fetchone():
            raise ValueError("Somente o responsável pode convidar.")
        db.execute("DELETE FROM convites WHERE casa=?", (casa,))
        if not cancelar:
            codigo = secrets.token_hex(6).upper()
            db.execute(
                "INSERT INTO convites VALUES(?,?,?)",
                (identificar(codigo), casa, int(time.time()) + 86400),
            )
            return codigo


def vincular(usuario, codigo, antigo=False):
    limitar("convite:" + usuario)
    codigo = codigo.strip()
    with closing(abrir()) as db, db:
        # A validação e a baixa do convite precisam ocorrer na mesma transação.
        db.execute("BEGIN IMMEDIATE")
        if antigo:
            casa = identificar(codigo)
            if (
                not db.execute("SELECT 1 FROM casas WHERE id=?", (casa,)).fetchone()
                or db.execute("SELECT 1 FROM membros WHERE casa=?", (casa,)).fetchone()
            ):
                raise ValueError(
                    "Código antigo indisponível. Se já foi usado, peça um convite."
                )
        else:
            linha = db.execute(
                "SELECT casa FROM convites WHERE codigo=? AND expira>?",
                (identificar(codigo.upper()), int(time.time())),
            ).fetchone()
            if not linha:
                raise ValueError("Convite inválido, usado ou expirado.")
            casa = linha[0]
        if not db.execute(
            "INSERT OR IGNORE INTO membros VALUES(?,?,?)", (usuario, casa, int(antigo))
        ).rowcount:
            raise ValueError("Essa despensa já está na sua conta.")
        db.execute("DELETE FROM convites WHERE casa=?", (casa,))
        return casa
