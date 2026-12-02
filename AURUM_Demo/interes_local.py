"""Invitaciones y consultas de prueba. Sin correo, reservas ni membresías.

Al unirse al Club o a la lista de apertura, la persona acepta recibir emails de Santevani.
Si cambia la redacción de ese aviso en la página, sube EMAIL_CONSENT_VERSION.
"""
EMAIL_CONSENT_VERSION = 'email-novedades-v1'
import re
from datetime import date


def initialize(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS interest_requests (
        id INTEGER PRIMARY KEY,
        request_id TEXT NOT NULL UNIQUE,
        tipo TEXT NOT NULL CHECK (tipo IN ('club','consulta','espera')),
        nombre TEXT NOT NULL,
        email TEXT NOT NULL,
        evento TEXT NOT NULL,
        fecha TEXT NOT NULL,
        ciudad TEXT NOT NULL,
        invitados INTEGER,
        nota TEXT NOT NULL,
        created_at INTEGER NOT NULL
    )''')
    columns = {row[1] for row in conn.execute('PRAGMA table_info(interest_requests)')}
    if 'email_consent_version' not in columns:
        # Qué texto aceptó la persona y cuándo se dio de baja (si lo hace), para poder demostrarlo.
        conn.execute('ALTER TABLE interest_requests ADD COLUMN email_consent_version TEXT')
        conn.execute('ALTER TABLE interest_requests ADD COLUMN unsubscribed_at INTEGER')
    conn.execute('''CREATE UNIQUE INDEX IF NOT EXISTS interest_waitlist_contact
        ON interest_requests(tipo,email) WHERE tipo IN ('club','espera')''')


def short_text(data, key, maximum, required=False):
    value=data.get(key,'')
    if not isinstance(value,str) or len(value.strip())>maximum or any(ord(c)<32 and c not in '\n\r\t' for c in value):
        raise ValueError('Revisa los datos del formulario.')
    value=value.strip()
    if required and not value:
        raise ValueError('Completa el nombre, el email y la ciudad de tu evento.')
    return value


def fields(data):
    kind=data.get('tipo')
    if kind not in ('club','consulta','espera'):
        raise ValueError('Elige una consulta o una lista de interés.')
    name=short_text(data,'nombre',80,required=True)
    email=short_text(data,'email',254).casefold()
    if len(name)<2:
        raise ValueError('Escribe un nombre de 2 a 80 caracteres.')
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):
        raise ValueError('Escribe un email válido.')
    event=when=city=note=''
    guests=None
    if kind=='consulta':
        event=short_text(data,'evento',40)
        if event not in ('','social','boda','empresa','otro'):
            raise ValueError('Revisa el tipo de evento.')
        when=short_text(data,'fecha',10)
        if when:
            try:
                if date.fromisoformat(when).isoformat()!=when:raise ValueError
            except ValueError:
                raise ValueError('Revisa la fecha de tu evento.') from None
        city=short_text(data,'ciudad',120,required=True)
        guests=data.get('invitados')
        if guests is not None and (type(guests) is not int or not 1<=guests<=100000):
            raise ValueError('Revisa la cantidad de invitados.')
        note=short_text(data,'nota',1000)
    return kind,name,email,event,when,city,guests,note


def confirmation(row):
    return dict(referencia=f"{'CLB' if row['tipo']=='club' else 'EVT'}-{row['id']:04d}",
                tipo=row['tipo'], created_at=row['created_at'], simulado=True)


def inbox(conn):
    return [dict(row) for row in conn.execute('''SELECT id,tipo,nombre,email,evento,fecha,
        ciudad,invitados,nota,created_at FROM interest_requests ORDER BY id DESC LIMIT 200''')]
