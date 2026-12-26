import hashlib
import hmac
import os
import sqlite3


def init_db(db_path: str = "storage/simulados.db") -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_login TEXT UNIQUE NOT NULL,
                roll_no TEXT,
                role TEXT NOT NULL DEFAULT 'aluno',
                salt TEXT NOT NULL,
                pwd_hash TEXT NOT NULL
            )
        """)


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    )
    return salt, dk.hex()


def criar_usuario(
    nome_login: str,
    senha: str,
    role: str = "aluno",
    roll_no: str = "",
    db_path: str = "storage/simulados.db",
) -> None:
    salt, pwd_hash = hash_password(senha)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO usuarios (nome_login, roll_no, role, salt, pwd_hash)
            VALUES (?, ?, ?, ?, ?)
            """,
            (nome_login.strip().lower(), roll_no.strip(), role, salt, pwd_hash),
        )


def autenticar(
    nome_login: str,
    senha: str,
    db_path: str = "storage/simulados.db",
) -> dict | None:
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            "SELECT nome_login, roll_no, role, salt, pwd_hash FROM usuarios WHERE nome_login = ?",
            (nome_login.strip().lower(),),
        )
        row = cur.fetchone()
    if not row:
        return None
    nome_db, roll_no, role, salt, pwd_hash = row
    _, candidate = hash_password(senha, salt)
    if hmac.compare_digest(candidate, pwd_hash):
        return {"nome_login": nome_db, "roll_no": roll_no, "role": role}
    return None
