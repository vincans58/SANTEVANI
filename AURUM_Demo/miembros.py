"""Miembros de Santevani: quien solicita acceso recibe al momento su número y su pase de Wallet.

El número sigue el formato decidido por el propietario: estado y aeropuerto de la región más un
consecutivo (CA-LAX-0001). El pase se descarga con un token aleatorio que no revela nada del miembro.
"""
import os
import re
import secrets
from datetime import datetime
from zoneinfo import ZoneInfo

PREFIX = os.environ.get('AURUM_MIEMBRO_PREFIJO', 'CA-LAX')
if not re.fullmatch(r'[A-Z]{2}-[A-Z]{3}', PREFIX):
    raise SystemExit('AURUM_MIEMBRO_PREFIJO debe ser como CA-LAX (estado y aeropuerto de la región).')
TOKEN = re.compile(r'[A-Za-z0-9_-]{32}')
MONTHS = {'es': ('ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC'),
          'en': ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')}


def initialize(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY,
        request_id TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        nombre TEXT NOT NULL,
        numero TEXT UNIQUE,
        token TEXT NOT NULL UNIQUE,
        created_at INTEGER NOT NULL
    )''')


def issue(conn, request_id, name, email, created):
    """Crea el miembro y le asigna el siguiente número. Si la solicitud ya existe, la devuelve igual."""
    found = conn.execute('SELECT * FROM members WHERE request_id = ?', (request_id,)).fetchone()
    if found:
        return found
    cursor = conn.execute('INSERT INTO members(request_id, email, nombre, token, created_at) VALUES (?,?,?,?,?)',
                          (request_id, email, name, secrets.token_urlsafe(24), created))
    conn.execute('UPDATE members SET numero = ? WHERE id = ?', (f'{PREFIX}-{cursor.lastrowid:04d}', cursor.lastrowid))
    return conn.execute('SELECT * FROM members WHERE id = ?', (cursor.lastrowid,)).fetchone()


def for_request(conn, request_id):
    return conn.execute('SELECT * FROM members WHERE request_id = ?', (request_id,)).fetchone()


def by_token(conn, token):
    if not TOKEN.fullmatch(token or ''):
        return None
    return conn.execute('SELECT * FROM members WHERE token = ?', (token,)).fetchone()


def since(member, language='es'):
    moment = datetime.fromtimestamp(member['created_at'] / 1000, ZoneInfo('America/Los_Angeles'))
    return f"{MONTHS['en' if language == 'en' else 'es'][moment.month - 1]} {moment.year}"


def public(member):
    """Lo que puede ver el propio miembro en la página (nunca el email ni el token)."""
    return {'numero': member['numero'], 'nombre': member['nombre'], 'desde': since(member), 'since': since(member, 'en')}
