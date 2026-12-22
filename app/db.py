# DB 연결과 초기화 (SQLite)
import sqlite3

from flask import g
from werkzeug.security import generate_password_hash

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'user'
);
CREATE TABLE IF NOT EXISTS posts (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  author     TEXT NOT NULL,
  title      TEXT NOT NULL,
  body       TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS secrets (
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  secret TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  ip           TEXT NOT NULL,
  username     TEXT NOT NULL,
  attempted_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_login_attempts_ip_user
  ON login_attempts (ip, username, attempted_at);
"""


def get_db():
    """요청 하나 동안 DB 연결 하나를 재사용한다 (Flask의 g에 보관)."""
    if "db" not in g:
        g.db = sqlite3.connect(config.DB_PATH)
        g.db.row_factory = sqlite3.Row  # row["username"]처럼 이름으로 꺼내기
    return g.db


def close_db(exc=None):
    """요청이 끝나면 연결을 닫는다."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """테이블을 만들고, 계정이 없으면 admin·user1을 만든다. 여러 번 실행해도 안전하다."""
    db = sqlite3.connect(config.DB_PATH)
    db.executescript(SCHEMA)
    for username, password, role in [
        ("admin", config.ADMIN_PASSWORD, "admin"),
        ("user1", config.USER1_PASSWORD, "user"),
    ]:
        # INSERT OR IGNORE: 같은 username이 이미 있으면 건너뜀
        db.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role),
        )
    # V2 FLAG: SQL 인젝션으로만 꺼낼 수 있는 자리 (secrets 테이블)
    db.execute(
        "INSERT INTO secrets (secret) SELECT ? WHERE NOT EXISTS (SELECT 1 FROM secrets)",
        ("FLAG{sql_injection_success}",),
    )
    db.commit()
    db.close()
