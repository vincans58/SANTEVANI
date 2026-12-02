"""Sesiones del único propietario en dispositivos autorizados."""
import hashlib
import re
import secrets
import time

SESSION_SECONDS = 7 * 24 * 60 * 60


def initialize(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS owner_sessions (
            token_hash BLOB PRIMARY KEY,
            key_hash BLOB NOT NULL,
            expires_at INTEGER NOT NULL
        )
    """)


def digest(value):
    return hashlib.sha256(value.encode()).digest()


def authorized(conn, token, owner_key):
    if not re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
        return False
    return conn.execute("""
        SELECT 1 FROM owner_sessions
        WHERE token_hash = ? AND key_hash = ? AND expires_at > ?
    """, (digest(token), digest(owner_key), int(time.time()))).fetchone() is not None


def open_session(conn, key, owner_key):
    if not isinstance(key, str) or not secrets.compare_digest(key, owner_key):
        return None
    token = secrets.token_urlsafe(32)
    stamp = int(time.time())
    conn.execute('DELETE FROM owner_sessions WHERE expires_at <= ? OR key_hash != ?',
                 (stamp, digest(owner_key)))
    conn.execute('INSERT INTO owner_sessions VALUES (?, ?, ?)',
                 (digest(token), digest(owner_key), stamp + SESSION_SECONDS))
    return token


def close_session(conn, token):
    conn.execute('DELETE FROM owner_sessions WHERE token_hash = ?', (digest(token),))
