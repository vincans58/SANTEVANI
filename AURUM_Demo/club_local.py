"""Registro de demostración. No envía mensajes ni emite pases de Wallet."""
import re


def initialize(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS club_members (
        id INTEGER PRIMARY KEY,
        request_id TEXT NOT NULL UNIQUE,
        nombre TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        telefono TEXT NOT NULL UNIQUE,
        created_at INTEGER NOT NULL
    )''')


def fields(data):
    name = data.get('nombre')
    email = data.get('email')
    phone = data.get('telefono')
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 80 or any(ord(c)<32 for c in name):
        raise ValueError('Escribe un nombre de 2 a 80 caracteres.')
    if not isinstance(email, str) or len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email.strip()):
        raise ValueError('Escribe un email válido.')
    if not isinstance(phone,str):
        raise ValueError('Escribe un teléfono válido con código de país.')
    phone = re.sub(r'[\s().-]','',phone)
    if re.fullmatch(r'\d{10}',phone):phone='+1'+phone
    if re.fullmatch(r'1\d{10}',phone):phone='+'+phone
    if not re.fullmatch(r'\+[1-9]\d{7,14}',phone):
        raise ValueError('Escribe un teléfono válido con código de país.')
    return name.strip(),email.strip().casefold(),phone


def member(row):
    return dict(nombre=row['nombre'], numero=f"CA-LAX-{row['id']:04d}",
                founding=row['id']<=100, nivel='Member', created_at=row['created_at'],
                simulado=True)


def stats(conn):
    count=conn.execute('SELECT COUNT(*) FROM club_members').fetchone()[0]
    return dict(founding=min(count,100), limite=100, simulado=True)
