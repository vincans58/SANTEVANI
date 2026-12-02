"""Acceso al mostrador en producción: contraseña + código de app autenticadora (TOTP, RFC 6238).

- La primera configuración exige la clave inicial del servidor (AURUM_OWNER_KEY): solo quien
  controla el servidor puede crear el acceso.
- La contraseña se guarda con scrypt (sal propia). El secreto del segundo factor se guarda cifrado
  (Fernet, clave derivada de AURUM_OWNER_KEY): una copia robada de la base no basta para entrar.
- Cada dispositivo tiene su propia sesión, con nombre, revocable y con caducidad; el token solo se
  guarda como hash.
- Intentos fallidos limitados por dirección y en total; cada acceso queda registrado.
- Restablecer (si se pierde el teléfono o la contraseña): `python3 servidor.py RUNTIME PUERTO --restablecer-acceso`.
"""
import base64
import hashlib
import hmac
import re
import secrets
import struct
import time

from cryptography.fernet import Fernet, InvalidToken

SESSION_SECONDS = 7 * 24 * 3600        # una sesión dura como máximo 7 días
IDLE_SECONDS = 24 * 3600               # y se cierra tras 24 h sin uso
SETUP_SECONDS = 10 * 60                # el código QR de configuración vence en 10 minutos
WINDOW = 15 * 60                       # ventana para contar intentos fallidos
MAX_PER_ADDRESS, MAX_TOTAL = 5, 25     # intentos fallidos permitidos en esa ventana
PASSWORD_MIN = 12
ISSUER = 'Santevani Mostrador'


class AccessError(Exception):
    def __init__(self, message, status=401):
        super().__init__(message)
        self.status = status


def initialize(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS counter_credentials (
            id INTEGER PRIMARY KEY CHECK (id = 1), password_hash BLOB NOT NULL, salt BLOB NOT NULL,
            totp_secret BLOB NOT NULL, last_counter INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS counter_setup (
            id INTEGER PRIMARY KEY CHECK (id = 1), totp_secret BLOB NOT NULL, expires_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS counter_devices (
            id INTEGER PRIMARY KEY, token_hash BLOB UNIQUE NOT NULL, name TEXT NOT NULL,
            created_at INTEGER NOT NULL, last_seen INTEGER NOT NULL, expires_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS counter_attempts (address TEXT NOT NULL, at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS counter_audit (
            id INTEGER PRIMARY KEY, at INTEGER NOT NULL, event TEXT NOT NULL, device TEXT, address TEXT);
    """)


def _fernet(owner_key):
    key = hashlib.sha256(b'aurum-mostrador-totp:' + owner_key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def _hash_password(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)


def _digest(token):
    return hashlib.sha256(token.encode()).digest()


def totp(secret, counter):
    """Código de 6 dígitos para un contador de 30 s (RFC 6238 con HMAC-SHA1, como las apps autenticadoras)."""
    mac = hmac.new(secret, struct.pack('>Q', counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    return f"{(struct.unpack('>I', mac[offset:offset + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def _match_code(secret, code, last_counter, now):
    """Acepta el código del intervalo actual o uno adyacente, una sola vez (sin reutilizar)."""
    if not isinstance(code, str) or not re.fullmatch(r'\d{6}', code.strip()):
        return None
    code = code.strip()
    current = int(now // 30)
    for counter in (current, current - 1, current + 1):
        if counter > last_counter and hmac.compare_digest(totp(secret, counter), code):
            return counter
    return None


def _audit(conn, event, device=None, address=None):
    conn.execute('INSERT INTO counter_audit(at, event, device, address) VALUES (?,?,?,?)', (int(time.time()), event, device, address))
    conn.execute('DELETE FROM counter_audit WHERE id NOT IN (SELECT id FROM counter_audit ORDER BY id DESC LIMIT 500)')


def _throttle(conn, address, now):
    conn.execute('DELETE FROM counter_attempts WHERE at <= ?', (now - WINDOW,))
    mine = conn.execute('SELECT COUNT(*) FROM counter_attempts WHERE address = ?', (address,)).fetchone()[0]
    total = conn.execute('SELECT COUNT(*) FROM counter_attempts').fetchone()[0]
    if mine >= MAX_PER_ADDRESS or total >= MAX_TOTAL:
        raise AccessError('Demasiados intentos. Espera 15 minutos antes de volver a intentarlo.', 429)


def _failed(conn, address, now):
    conn.execute('INSERT INTO counter_attempts(address, at) VALUES (?,?)', (address, now))
    _audit(conn, 'intento fallido', address=address)


def _device_name(value):
    name = ' '.join(str(value or '').split())[:40]
    return name or 'Dispositivo sin nombre'


def configured(conn):
    return conn.execute('SELECT 1 FROM counter_credentials').fetchone() is not None


def _check_initial_key(conn, owner_key, given, address, now):
    _throttle(conn, address, now)
    if configured(conn):
        raise AccessError('El acceso ya está configurado. Entra con tu contraseña y tu código.', 409)
    if not isinstance(given, str) or not secrets.compare_digest(given, owner_key):
        _failed(conn, address, now)
        raise AccessError('La clave inicial no es correcta.')


def prepare(conn, owner_key, given, address):
    """Paso 1: con la clave inicial, genera el secreto del segundo factor y su enlace para la app."""
    now = int(time.time())
    _check_initial_key(conn, owner_key, given, address, now)
    secret = secrets.token_bytes(20)
    conn.execute('INSERT OR REPLACE INTO counter_setup(id, totp_secret, expires_at) VALUES (1, ?, ?)',
                 (_fernet(owner_key).encrypt(secret), now + SETUP_SECONDS))
    text = base64.b32encode(secret).decode().rstrip('=')
    uri = f'otpauth://totp/{ISSUER.replace(" ", "%20")}:SANTEVANI?secret={text}&issuer={ISSUER.replace(" ", "%20")}&digits=6&period=30'
    return {'secreto': ' '.join(text[i:i + 4] for i in range(0, len(text), 4)), 'enlace': uri}


def configure(conn, owner_key, given, password, code, device, address):
    """Paso 2: guarda la contraseña y el segundo factor (comprobado con un código real) y abre sesión."""
    now = int(time.time())
    _check_initial_key(conn, owner_key, given, address, now)
    if not isinstance(password, str) or len(password) < PASSWORD_MIN or len(password) > 200:
        raise AccessError(f'La contraseña debe tener al menos {PASSWORD_MIN} caracteres.', 400)
    row = conn.execute('SELECT totp_secret, expires_at FROM counter_setup WHERE id = 1').fetchone()
    if not row or row['expires_at'] <= now:
        raise AccessError('El código QR venció. Vuelve a empezar la configuración.', 409)
    secret = _fernet(owner_key).decrypt(row['totp_secret'])
    counter = _match_code(secret, code, 0, now)
    if counter is None:
        _failed(conn, address, now)
        raise AccessError('El código de la app no coincide. Revisa la hora del teléfono e inténtalo de nuevo.')
    salt = secrets.token_bytes(16)
    conn.execute('INSERT INTO counter_credentials(id, password_hash, salt, totp_secret, last_counter, created_at) VALUES (1,?,?,?,?,?)',
                 (_hash_password(password, salt), salt, _fernet(owner_key).encrypt(secret), counter, now))
    conn.execute('DELETE FROM counter_setup')
    _audit(conn, 'acceso configurado', _device_name(device), address)
    return _open(conn, device, address, now)


def login(conn, owner_key, password, code, device, address):
    now = int(time.time())
    _throttle(conn, address, now)
    row = conn.execute('SELECT * FROM counter_credentials WHERE id = 1').fetchone()
    if not row:
        raise AccessError('El acceso todavía no está configurado.', 409)
    good_password = isinstance(password, str) and len(password) <= 200 and hmac.compare_digest(
        _hash_password(password, row['salt']), row['password_hash'])
    try:
        secret = _fernet(owner_key).decrypt(row['totp_secret'])
    except InvalidToken:
        raise AccessError('La clave del servidor cambió. Restablece el acceso desde el servidor.', 409)
    counter = _match_code(secret, code, row['last_counter'], now) if good_password else None
    if counter is None:
        _failed(conn, address, now)
        # Mismo mensaje para contraseña o código incorrectos: no se revela cuál falló.
        raise AccessError('Contraseña o código incorrectos.')
    conn.execute('UPDATE counter_credentials SET last_counter = ? WHERE id = 1', (counter,))
    return _open(conn, device, address, now)


def _open(conn, device, address, now):
    token = secrets.token_urlsafe(32)
    name = _device_name(device)
    conn.execute('INSERT INTO counter_devices(token_hash, name, created_at, last_seen, expires_at) VALUES (?,?,?,?,?)',
                 (_digest(token), name, now, now, now + SESSION_SECONDS))
    _audit(conn, 'inicio de sesión', name, address)
    return token


def authorized(conn, token):
    """Devuelve el dispositivo si la sesión es válida y la renueva (uso reciente)."""
    if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
        return None
    now = int(time.time())
    row = conn.execute('SELECT * FROM counter_devices WHERE token_hash = ?', (_digest(token),)).fetchone()
    if not row or row['expires_at'] <= now or row['last_seen'] <= now - IDLE_SECONDS:
        return None
    if now - row['last_seen'] > 60:
        conn.execute('UPDATE counter_devices SET last_seen = ? WHERE id = ?', (now, row['id']))
    return dict(row)


def devices(conn, current_token):
    now = int(time.time())
    conn.execute('DELETE FROM counter_devices WHERE expires_at <= ? OR last_seen <= ?', (now, now - IDLE_SECONDS))
    current = _digest(current_token) if current_token else b''
    return [{'id': row['id'], 'nombre': row['name'], 'desde': row['created_at'] * 1000, 'ultimo_uso': row['last_seen'] * 1000,
             'este': row['token_hash'] == current}
            for row in conn.execute('SELECT * FROM counter_devices ORDER BY last_seen DESC')]


def revoke(conn, device_id, current_token, everyone=False, address=None):
    if everyone:
        conn.execute('DELETE FROM counter_devices')
        _audit(conn, 'sesiones cerradas en todos los dispositivos', address=address)
        return
    row = conn.execute('SELECT name FROM counter_devices WHERE id = ?', (device_id,)).fetchone()
    conn.execute('DELETE FROM counter_devices WHERE id = ?', (device_id,))
    if row:
        _audit(conn, 'dispositivo revocado', row['name'], address)


def logout(conn, token, address=None):
    if isinstance(token, str):
        row = conn.execute('SELECT name FROM counter_devices WHERE token_hash = ?', (_digest(token),)).fetchone()
        conn.execute('DELETE FROM counter_devices WHERE token_hash = ?', (_digest(token),))
        if row:
            _audit(conn, 'cierre de sesión', row['name'], address)


def audit(conn, limit=30):
    return [{'fecha': row['at'] * 1000, 'evento': row['event'], 'dispositivo': row['device'], 'direccion': row['address']}
            for row in conn.execute('SELECT * FROM counter_audit ORDER BY id DESC LIMIT ?', (limit,))]


def reset(conn):
    conn.executescript('DELETE FROM counter_credentials; DELETE FROM counter_setup; DELETE FROM counter_devices; DELETE FROM counter_attempts;')
    _audit(conn, 'acceso restablecido desde el servidor')
