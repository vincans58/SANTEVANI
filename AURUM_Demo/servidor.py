"""Servidor de prueba para un solo equipo. Nunca escucha fuera de loopback."""
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
from http.cookies import CookieError, SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
from io import BytesIO

import segno
import sys
from urllib.parse import parse_qsl, quote, urlsplit
from uuid import UUID

import acceso_propietario
import acceso_mostrador
import stripe_piloto
import wallet_pedido
import google_wallet
import miembros
import experiencia_pedidos
import club_local
import interes_local
import reembolsos
import limites
import hashlib
import configuracion
import pago_square
import horario
import clientes
import avisos

ROOT = Path(__file__).resolve().parent
RUNTIME = Path(sys.argv[1]).resolve()
PORT = int(sys.argv[2])
ORIGIN = configuracion.public_url(PORT)
SECURE = ORIGIN.startswith('https://')
STAFF_SESSION = secrets.token_urlsafe(32)
MENU = ('Mont Blanc', 'Espresso', 'Flat White')
STRIPE_SECRET = os.environ.get('AURUM_STRIPE_WEBHOOK_SECRET')
STRIPE_ENABLED = bool(STRIPE_SECRET and os.environ.get('AURUM_STRIPE_CLI'))
WALKTHROUGH = os.environ.get('AURUM_DEMO_RECORRIDO') == '1'
PRODUCTION = configuracion.PRODUCTION
# La tienda (bolsa, horario, comprobante, Club) funciona en la demo y en producción; solo cambia el pago.
SHOP = WALKTHROUGH or PRODUCTION
PAYMENTS = (pago_square.client(configuracion.SQUARE_TOKEN, configuracion.SQUARE_LOCATION, configuracion.SQUARE_ENV,
                                configuracion.SQUARE_API_BASE) if PRODUCTION else None)
SQUARE_HOOK_URL = configuracion.square_webhook_url(PORT)
OWNER_KEY = os.environ.get('AURUM_OWNER_KEY')
OWNER_PROTECTED = bool(OWNER_KEY)
COUNTER_MODE = STRIPE_ENABLED or SHOP
OWNER_COOKIE = f'aurum_propietario_{PORT}'
COUNTER_COOKIE = '__Host-aurum_mostrador' if configuracion.PRODUCTION and configuracion.public_url(PORT).startswith('https://') else f'aurum_mostrador_{PORT}'
# Ruta privada opcional del mostrador (por ejemplo /mostrador-7f3k9q). Con ella, /panel.html deja de existir.
COUNTER_PATH = os.environ.get('AURUM_RUTA_MOSTRADOR', '').rstrip('/')
STAFF_REQUIRED = 'Abre el mostrador desde tu enlace privado.' if OWNER_PROTECTED else 'Abre el panel interno para iniciar la sesión simulada.'
WALLET = None
GOOGLE = None  # pase de miembro para Google Wallet (opcional)


@contextmanager
def database(write=False):
    conn = sqlite3.connect(RUNTIME / 'pedidos.sqlite3')
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            if write:
                conn.execute('BEGIN IMMEDIATE')
            yield conn
    finally:
        conn.close()


def now():
    return int(datetime.now(timezone.utc).timestamp() * 1000)


CUSTOMER_COLUMNS = (
    ('customer_name', 'TEXT'), ('customer_phone', 'TEXT'), ('customer_language', 'TEXT'),
    ('sms_consent', 'INTEGER NOT NULL DEFAULT 0'), ('sms_consent_at', 'INTEGER'),
    ('sms_consent_version', 'TEXT'), ('notice_at', 'INTEGER'), ('notice_channel', 'TEXT'),
    ('wallet_registered', 'INTEGER NOT NULL DEFAULT 0'),
    ('arrived_at', 'INTEGER'),
    ('buyer_address', 'TEXT'),
    ('cancelled_at', 'INTEGER'),  # el cliente canceló (reembolso completo) según reembolsos.py  # huella cifrada (no la IP) para limitar pagos abiertos por dirección  # «Estoy aquí»: el cliente avisa que llegó al punto de recogida.
    # Recogida elegida por el cliente: 'pronto' (lo antes posible) u 'hora' (franja). Sin lugar.
    ('pickup_kind', 'TEXT'), ('pickup_at', 'INTEGER'), ('pickup_end', 'INTEGER'), ('pickup_slot', 'INTEGER'),
    # Opinión de un toque tras la entrega: 'volveria' | 'bien' | 'no', nota opcional.
    ('feedback_value', 'TEXT'), ('feedback_note', 'TEXT'), ('feedback_at', 'INTEGER'),
    # Pago: 'simulado' (demo) | 'pendiente' | 'pagado' | 'expirado' | 'reembolsado'. Sin pago confirmado no hay pedido para el mostrador.
    ('payment_state', 'TEXT'), ('paid_at', 'INTEGER'),
    # Square: enlace de pago, orden creada por ese enlace, URL de la página de pago e ID del cobro confirmado.
    ('pago_enlace', 'TEXT'), ('pago_orden', 'TEXT'), ('pago_url', 'TEXT'), ('pago_id', 'TEXT'),
    # Preparado para la logística de entrega; aún sin pantalla.
    ('modalidad', "TEXT NOT NULL DEFAULT 'recogida'"), ('direccion_json', 'TEXT'),
)


PAID_SQL = "(payment_state IS NULL OR payment_state IN ('simulado', 'pagado'))"


def paid(row):
    return row['payment_state'] in (None, 'simulado', 'pagado')


def opinions(rows):
    summary, recent = {}, []
    for row in rows:
        items = json.loads(row['items_json'] or '[]')
        for item in items:
            entry = summary.setdefault(item['id'], {'id': item['id'], 'nombre': item['nombre'], 'volveria': 0, 'bien': 0, 'no': 0})
            entry[row['feedback_value']] += 1
        recent.append({'referencia': f"A-{row['id']:04d}", 'nombre': row['customer_name'], 'valor': row['feedback_value'],
                       'nota': row['feedback_note'], 'fecha': row['feedback_at'],
                       'bebidas': ', '.join(f"{i['cantidad']} × {i['nombre']}" for i in items)})
    ordered = sorted(summary.values(), key=lambda e: (-e['volveria'], e['nombre']))
    return {'resumen': ordered, 'recientes': recent[:30]}


def snapshot(row, staff=False):
    if row is None:
        return None
    order = dict(row)
    phone = order.pop('customer_phone', None)
    for private in ('pago_enlace', 'pago_orden', 'pago_url', 'pago_id'):
        order.pop(private, None)
    order.pop('direccion_json', None)
    order.pop('sms_consent_version', None)
    order['sms_consent'] = bool(order.get('sms_consent'))
    if staff:
        order['telefono'] = clientes.formatted(phone)
        order['canal_aviso'] = avisos.channel(dict(order, sms_consent=order['sms_consent']))
    else:
        order['telefono'] = clientes.masked(phone)
        order.pop('feedback_note', None)
        for private in ('notice_channel', 'wallet_registered', 'modalidad', 'pickup_slot'):
            order.pop(private, None)
    items = order.pop('items_json', None)
    total = order.pop('total_amount', None)
    if items:
        order['items'] = json.loads(items)
        order['total'] = total
    order.pop('request_id')
    order.pop('token')
    order.pop('prepared_by', None)
    order.pop('delivered_by', None)
    order['referencia'] = wallet_pedido.order_reference(order)
    order['estado'] = 'Entregado' if order['delivered_at'] is not None else (
        'Listo' if order['ready_at'] is not None else
        'En preparación' if order.get('preparing_at') is not None else 'Recibido')
    moment = now()
    order['puede_cancelar'] = reembolsos.can_cancel(order, moment) if 'cancelled_at' in order else False
    order['cancelar_hasta'] = reembolsos.cancel_deadline(order) if 'pickup_at' in order else None
    order['vencido'] = reembolsos.expired(order, moment) if 'pickup_at' in order else False
    if order.get('cancelled_at'):
        order['estado'] = 'Cancelado'
    elif order['vencido']:
        order['estado'] = 'No recogido'
    if order.get('refund_blocks_pickup') and order['delivered_at'] is None and not order.get('cancelled_at'):
        order['estado'] = 'Retiro bloqueado por reembolso'
    return order


def member_passes(member):
    """Enlaces para guardar el pase de miembro; None si ese Wallet no está configurado en el servidor."""
    return {'apple': f"/api/pase/miembro/{member['token']}.pkpass" if WALLET is not None else None,
            'google': (GOOGLE.save_url(member, miembros.since(member), miembros.since(member, 'en'))
                       if GOOGLE is not None else None)}


def wallet_url(order):
    if WALLET is None or order['refund_blocks_pickup']:
        return None
    return f"/api/wallet/{order['request_id']}.pkpass"


class InputError(Exception):
    pass


class StaffRequired(Exception):
    pass


def qr_png(token):
    # Generación portátil (Mac, Windows, Linux): segno es Python puro, sin herramientas de macOS.
    buffer = BytesIO()
    segno.make(token, error='m', micro=False).save(buffer, kind='png', scale=8, border=4)
    return buffer.getvalue()


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.woff2': 'font/woff2'}
    timeout = 20  # una conexión lenta no puede ocupar el servidor indefinidamente

    def reply(self, status, result, content_type='application/json', *, cookie=None, filename=None, retry_after=None):
        body = json.dumps(result, ensure_ascii=False).encode() if content_type == 'application/json' else result
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        if filename:
            self.send_header('Content-Disposition', f'inline; filename="{filename}"')
        if cookie:
            self.send_header('Set-Cookie', cookie)
        if retry_after:
            self.send_header('Retry-After', str(int(retry_after)))
        self.end_headers()
        self.wfile.write(body)

    def address_print(self):
        # Huella de la dirección: sirve para los límites sin guardar la IP en claro.
        secret = (OWNER_KEY or STAFF_SESSION).encode()
        return hashlib.sha256(secret + b'|' + self.client_address_for_limits().encode()).hexdigest()[:32]

    def limited(self, error):
        return self.reply(429, {'mensaje': str(error)}, retry_after=error.retry_after)

    def log_request(self, code='-', size='-'):
        # Avoid recording opaque pickup tokens in access logs.
        pass

    def end_headers(self):
        owner_page = urlsplit(self.path).path == '/panel.html' or (WALKTHROUGH and urlsplit(self.path).path == '/recorrido.html')
        if self.command == 'GET' and owner_page and self.allowed_host():
            if not OWNER_PROTECTED:
                self.send_header('Set-Cookie', f'aurum_demo_staff={STAFF_SESSION}; Path=/api; HttpOnly; SameSite=Strict')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Robots-Tag', 'noindex, nofollow')
        # Cabeceras de seguridad para todas las respuestas.
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'; base-uri 'self'; form-action 'self' https://square.link https://sandbox.square.link https://checkout.square.site https://sandbox.checkout.square.site")
        self.send_header('Permissions-Policy', 'camera=(self), microphone=(), geolocation=()')
        if SECURE:
            self.send_header('Strict-Transport-Security', 'max-age=31536000')
        super().end_headers()

    def owner_token(self):
        try:
            cookie = SimpleCookie(self.headers.get('Cookie', '')).get(OWNER_COOKIE)
            return cookie.value if cookie else ''
        except CookieError:
            return ''

    def counter_token(self):
        try:
            cookie = SimpleCookie(self.headers.get('Cookie', '')).get(COUNTER_COOKIE)
            return cookie.value if cookie else ''
        except CookieError:
            return ''

    def client_address_for_limits(self):
        # Detrás de Caddy, la última dirección de X-Forwarded-For la añade nuestro proxy.
        forwarded = self.headers.get('X-Forwarded-For', '')
        return (forwarded.split(',')[-1].strip() if PRODUCTION and forwarded else self.client_address[0])[:64]

    def counter_cookie(self, token, max_age, body):
        cookie = f'{COUNTER_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Strict' + ('; Secure' if SECURE else '')
        return self.reply(200, body, cookie=cookie)

    def staff(self, conn=None):
        if PRODUCTION:
            if conn is not None:
                return acceso_mostrador.authorized(conn, self.counter_token())
            with database() as conn:
                return self.staff(conn)
        if not OWNER_PROTECTED:
            return 'demo' if f'aurum_demo_staff={STAFF_SESSION}' in self.headers.get('Cookie', '').split('; ') else None
        if conn is not None:
            return acceso_propietario.authorized(conn, self.owner_token(), OWNER_KEY)
        with database() as conn:
            return self.staff(conn)

    def staff_required(self):
        if PRODUCTION:
            return self.reply(401, {'mensaje': 'Inicia sesión en el mostrador con tu contraseña y tu código.'})
        return self.reply(401 if OWNER_PROTECTED else 403, {'mensaje': STAFF_REQUIRED})

    def owner_cookie(self, token, max_age):
        cookie = f'{OWNER_COOKIE}={token}; Path=/api; Max-Age={max_age}; HttpOnly; SameSite=Strict' + ('; Secure' if SECURE else '')
        return self.reply(200, {'ok': True}, cookie=cookie)

    def allowed_host(self):
        # Solo se atiende el dominio configurado (o 127.0.0.1:PUERTO en la demo).
        return self.headers.get('Host') == urlsplit(ORIGIN).netloc

    def static_allowed(self, path):
        return (WALKTHROUGH and path == '/recorrido.html') or (SHOP and path == '/experiencia.html') or path in (
                        '/', '/index.html', '/aurum-v110.css', '/aurum-v110.js',
                        '/pedido.html', '/panel.html', '/demo.css', '/demo.js',
                        '/experiencia.css', '/experiencia.js', '/experiencia-home.js',
                        '/aurum-base.css', '/coleccion.js', '/idioma.js', '/club.css',
                        '/invitaciones.js', '/consultas-panel.js', '/invitaciones.css',
                        '/privacidad.html', '/terminos.html', '/legal.css', '/cliente.js', '/jsqr.js',
                        '/opiniones-panel.js', '/wallet-demo.js', '/modo-real.js', '/acceso-panel.js', '/fuentes.css',
                        '/santevani.css', '/atras.js') or (
                            path.startswith('/assets/') and
                            path != '/assets/foto-carrito-eventos.jpg' and
                            ((ROOT / path.lstrip('/')).resolve().parent == ROOT / 'assets' or
                             (path.endswith('.woff2') and (ROOT / path.lstrip('/')).resolve().parent == ROOT / 'assets' / 'fuentes')))

    def do_HEAD(self):
        if self.allowed_host() and self.static_allowed(urlsplit(self.path).path):
            super().do_HEAD()
        else:
            self.send_error(404)

    def do_GET(self):
        if not self.allowed_host():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if PRODUCTION and COUNTER_PATH:
            # El mostrador vive en una ruta privada; la dirección conocida no responde.
            if path == '/panel.html':
                return self.send_error(404)
            if path == COUNTER_PATH:
                self.path = path = '/panel.html'
        if self.static_allowed(path):
            return super().do_GET()
        if path == '/api/modo':
            return self.reply(200, {'stripe': STRIPE_ENABLED, 'recorrido': SHOP, 'pago': 'square' if PRODUCTION else 'simulado',
                                    'acceso': 'contrasena' if PRODUCTION else ('enlace' if OWNER_PROTECTED else 'demo'),
                                    'propietario': OWNER_PROTECTED, 'precios': stripe_piloto.PRICES,
                                    'wallet': {'apple': WALLET is not None, 'google': GOOGLE is not None},
                                    'sms': avisos.provider_configured() or not PRODUCTION})
        if SHOP and path == '/api/experiencia/catalogo':
            return self.reply(200, experiencia_pedidos.CATALOG)
        if SHOP and path == '/api/experiencia/horarios':
            try:
                quantity = int(dict(parse_qsl(urlsplit(self.path).query)).get('cantidad', '1'))
            except ValueError:
                quantity = 1
            with database() as conn:
                return self.reply(200, horario.options(conn, min(max(quantity, 1), 32), now()))
        match = re.fullmatch(r'/api/experiencia/calendario/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\.ics', path)
        if SHOP and match:
            with database() as conn:
                row = conn.execute('SELECT * FROM orders WHERE request_id = ? AND pickup_at IS NOT NULL', match.groups()).fetchone()
            if not row:
                return self.reply(404, {'mensaje': 'No encontramos ese pedido.'})
            body = horario.ics(dict(row), snapshot(row)['referencia']).encode()
            return self.reply(200, body, 'text/calendar; charset=utf-8', filename=f"aurum-recogida-{row['id']}.ics")
        if SHOP and path == '/api/opiniones':
            with database() as conn:
                conn.execute('BEGIN')
                if not self.staff(conn):
                    return self.staff_required()
                rows = conn.execute('SELECT * FROM orders WHERE feedback_value IS NOT NULL ORDER BY feedback_at DESC').fetchall()
            return self.reply(200, opinions(rows))
        if WALKTHROUGH and path == '/api/club/estado':
            with database() as conn:
                return self.reply(200,club_local.stats(conn))
        if SHOP and path == '/api/interes/disponible':
            return self.reply(200, {'simulado': True})
        if SHOP and path == '/api/interes':
            with database() as conn:
                conn.execute('BEGIN')
                if not self.staff(conn):
                    return self.staff_required()
                return self.reply(200, interes_local.inbox(conn))
        if OWNER_PROTECTED and path == '/api/propietario/estado':
            return self.reply(200, {'autorizado': bool(self.staff())})
        if PRODUCTION and path == '/api/mostrador/estado':
            with database() as conn:
                device = self.staff(conn)
                return self.reply(200, {'configurado': acceso_mostrador.configured(conn), 'autorizado': bool(device),
                                        'dispositivo': device['name'] if device else None})
        if PRODUCTION and path == '/api/mostrador/dispositivos':
            with database() as conn:
                if not self.staff(conn):
                    return self.staff_required()
                return self.reply(200, {'dispositivos': acceso_mostrador.devices(conn, self.counter_token()),
                                        'registro': acceso_mostrador.audit(conn)})
        member_pass = re.fullmatch(r'/api/pase/miembro/([A-Za-z0-9_-]{32})\.pkpass', path)
        if SHOP and member_pass:
            if WALLET is None:
                return self.reply(404, {'mensaje': 'El pase de Apple Wallet todavía no está disponible.'})
            with database() as conn:
                member = miembros.by_token(conn, member_pass[1])
            if member is None:
                return self.reply(404, {'mensaje': 'No encontramos ese pase.'})
            try:
                package = WALLET.build_member(member, miembros.since(member), ORIGIN)
            except wallet_pedido.WalletError:
                return self.reply(503, {'mensaje': 'No se pudo preparar el pase. Vuelve a intentar en un momento.'})
            return self.reply(200, package, 'application/vnd.apple.pkpass', filename=f"santevani-{member['numero']}.pkpass")
        match = re.fullmatch(r'/api/wallet/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\.pkpass', path)
        if match and WALLET is not None:
            with database() as conn:
                row = conn.execute('SELECT * FROM orders WHERE request_id = ?', match.groups()).fetchone()
            if not row:
                return self.reply(404, {'mensaje': 'No se encontró el pedido.'})
            if row['refund_blocks_pickup']:
                return self.reply(409, {'mensaje': 'El pedido fue cancelado.'})
            try:
                package = WALLET.build(row, simulated=True)
            except wallet_pedido.WalletError:
                return self.reply(503, {'mensaje': 'No se pudo preparar el pase. Puedes usar el QR del comprobante.'})
            return self.reply(200, package, 'application/vnd.apple.pkpass', filename=f"aurum-pedido-{row['id']}.pkpass")
        if path == '/api/pedidos':
            with database() as conn:
                conn.execute('BEGIN')
                if not self.staff(conn):
                    return self.staff_required()
                rows = conn.execute("""
                    SELECT o.*, CASE WHEN a.unit_amount > 0 AND o.refunded > 0
                        AND o.refund_pending = 0 AND o.refunded % a.unit_amount = 0
                        AND o.refunded < a.unit_amount * o.cantidad
                        THEN o.cantidad - o.refunded / a.unit_amount END AS suggested_pickup_quantity
                    FROM orders o LEFT JOIN checkout_attempts a USING(request_id)
                    WHERE (o.payment_state IS NULL OR o.payment_state IN ('simulado', 'pagado'))
                    ORDER BY o.id DESC
                    """).fetchall()
            return self.reply(200, [snapshot(row, staff=True) for row in rows])
        match = re.fullmatch(r'/api/qr/([A-Za-z0-9_-]{24})\.png', path)
        if match:
            with database() as conn:
                found = conn.execute(f'SELECT 1 FROM orders WHERE token = ? AND refund_blocks_pickup = 0 AND {PAID_SQL}', match.groups()).fetchone()
            if found:
                return self.reply(200, qr_png(match[1]), 'image/png')
        self.send_error(404)

    def do_POST(self):
        hook = urlsplit(self.path).path
        if PRODUCTION and hook == '/api/square/webhook' and self.allowed_host():
            return self.square_webhook()
        if not PRODUCTION and hook == '/api/stripe/webhook' and self.allowed_host():
            return self.stripe_webhook()
        if not self.allowed_host() or self.headers.get('Origin') != ORIGIN:
            return self.reply(403, {'mensaje': 'Abre la demo desde su URL local.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            path = urlsplit(self.path).path
            image_paths = ('/api/leer', '/api/escanear-entrega')
            staff_paths = (*image_paths, '/api/listo', '/api/entregar', '/api/ajustar-retiro',
                           '/api/buscar-retiro', '/api/preparar', '/api/entrega-directa', '/api/avisar')
            if path in staff_paths and not self.staff():
                return self.staff_required()
            if not 0 < length <= (8_000_000 if path in image_paths else 4096):
                raise InputError('Envía un PNG o JPG de hasta 8 MB para leer el QR.')
            body = self.rfile.read(length)
            if path in image_paths:
                direct = path == '/api/escanear-entrega'
                if direct and not COUNTER_MODE:
                    return self.reply(404, {'mensaje': 'Acción no disponible.'})
                return self.scan(body, direct=direct)
            if self.headers.get_content_type() != 'application/json':
                raise InputError('Formato de solicitud inválido.')
            data = json.loads(body)
            if not isinstance(data, dict):
                raise InputError('Solicitud inválida.')
            if PRODUCTION and path.startswith('/api/mostrador/'):
                return self.counter_access(path.rsplit('/', 1)[1], data)
            if OWNER_PROTECTED and path == '/api/propietario/abrir':
                if PRODUCTION:
                    return self.reply(404, {'mensaje': 'Acción no disponible.'})
                with database(write=True) as conn:
                    token = acceso_propietario.open_session(conn, data.get('clave'), OWNER_KEY)
                    if token:
                        acceso_propietario.close_session(conn, self.owner_token())
                if not token:
                    return self.staff_required()
                return self.owner_cookie(token, acceso_propietario.SESSION_SECONDS)
            if OWNER_PROTECTED and path == '/api/propietario/cerrar':
                with database(write=True) as conn:
                    acceso_propietario.close_session(conn, self.owner_token())
                return self.owner_cookie('', 0)
            if path == '/api/registrar':
                if PRODUCTION:
                    return self.reply(404, {'mensaje': 'Acción no disponible.'})
                if STRIPE_ENABLED:
                    return self.reply(403, {'mensaje': 'Este piloto requiere pago de prueba.'})
                return self.register(data)
            if SHOP and path == '/api/experiencia/llegue':
                return self.arrival(data)
            if SHOP and path == '/api/experiencia/opinion':
                return self.feedback(data)
            if SHOP and path == '/api/experiencia/cancelar':
                return self.cancel_order(data)
            if SHOP and path == '/api/reembolsar':
                return self.refund_drink(data)
            if SHOP and path in ('/api/experiencia/registrar', '/api/experiencia/estado'):
                return self.experience_order(data, create=path.endswith('/registrar'))
            if WALKTHROUGH and path in ('/api/club/registrar','/api/club/miembro'):
                return self.club_registration(data,create=path.endswith('/registrar'))
            if SHOP and path in ('/api/interes/registrar','/api/interes/estado'):
                return self.interest_registration(data,create=path.endswith('/registrar'))
            if STRIPE_ENABLED and path in ('/api/stripe/iniciar', '/api/stripe/estado'):
                return self.stripe_checkout(data, start=path.endswith('/iniciar'))
            if path == '/api/buscar-retiro':
                order_id = data.get('id')
                if type(order_id) is not int or not 1 <= order_id < 2**63:
                    raise InputError('Número de pedido inválido.')
                with database() as conn:
                    conn.execute('BEGIN')
                    if not self.staff(conn):
                        raise StaffRequired
                    row = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
                return self.pickup_candidate(row, 'Pedido desconocido.')
            if path == '/api/ajustar-retiro':
                return self.adjust_pickup(data)
            if COUNTER_MODE and path == '/api/preparar':
                return self.transition(data.get('id'), delivery=False, preparing=True)
            if COUNTER_MODE and path == '/api/entrega-directa':
                return self.transition(data.get('token'), delivery=True, direct=True)
            if path == '/api/listo':
                return self.transition(data.get('id'), delivery=False)
            if SHOP and path == '/api/avisar':
                return self.notify(data.get('id'))
            if path == '/api/entregar':
                return self.transition(data.get('token'), delivery=True)
            return self.reply(404, {'mensaje': 'Acción desconocida.'})
        except StaffRequired:
            self.staff_required()
        except InputError as exc:
            self.reply(400, {'mensaje': str(exc)})
        except (ValueError, TypeError):
            self.reply(400, {'mensaje': 'Solicitud inválida.'})

    def stripe_checkout(self, data, start):
        key = str(UUID(str(data.get('clave'))))
        if start:
            drink, qty = data.get('bebida'), data.get('cantidad')
            if drink not in MENU or type(qty) is not int or not 1 <= qty <= 8:
                raise InputError('Selecciona una bebida y una cantidad de 1 a 8.')
            with database(write=True) as conn:
                conn.execute(
                    "INSERT OR IGNORE INTO checkout_attempts "
                    "(request_id, bebida, cantidad, unit_amount, created_at) VALUES (?, ?, ?, ?, ?)",
                    (key, drink, qty, stripe_piloto.PRICES[drink], now()))
        with database() as conn:
            attempt = conn.execute('SELECT * FROM checkout_attempts WHERE request_id = ?', (key,)).fetchone()
            order = conn.execute('SELECT * FROM orders WHERE request_id = ?', (key,)).fetchone()
        if order and attempt:
            return self.reply(200, {
                'pedido': snapshot(order),
                'qr': None if order['refund_blocks_pickup'] else f"/api/qr/{order['token']}.png",
                'wallet': wallet_url(order),
                'total': attempt['unit_amount'] * attempt['cantidad'],
                'mensaje': 'Pago de prueba confirmado.'
            })
        if not attempt:
            return self.reply(404, {'mensaje': 'No se encontró el intento de pago.'})
        if attempt['state'] != 'pending':
            return self.reply(200, {'cerrado': True, 'mensaje': 'El pago no se completó. Prepara otro pedido.'})
        if not start:
            return self.reply(202, {'mensaje': 'Esperando confirmación de Stripe.'})
        if attempt['session_url']:
            return self.reply(200, {'checkout': attempt['session_url']})
        # Stripe retains idempotency keys for at least 24 hours.
        if now() - attempt['created_at'] >= 23 * 3600 * 1000:
            return self.reply(409, {'mensaje': 'El intento venció. Prepara otro pedido.'})
        try:
            session = stripe_piloto.create_session(attempt, ORIGIN)
        except stripe_piloto.StripeError:
            return self.reply(502, {'mensaje': 'Stripe no pudo abrir el pago de prueba. Reintenta con el mismo pedido.'})
        with database(write=True) as conn:
            conn.execute('UPDATE checkout_attempts SET session_id = ?, session_url = ? WHERE request_id = ?',
                         (session['id'], session['url'], key))
        self.reply(200, {'checkout': session['url']})

    def stripe_webhook(self):
        if not STRIPE_ENABLED:
            return self.send_error(404)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 1_000_000:
                raise ValueError
            event = stripe_piloto.verified_event(self.rfile.read(length),
                                                self.headers.get('Stripe-Signature', ''), STRIPE_SECRET)
        except (ValueError, stripe_piloto.StripeError):
            return self.reply(400, {'mensaje': 'Notificación inválida.'})
        if event.get('type') in stripe_piloto.REFUND_EVENTS:
            return self.stripe_refund(event)
        if event.get('type') not in stripe_piloto.EVENTS:
            return self.reply(200, {'ok': True})
        session = event['data']['object']
        key = (session.get('metadata') or {}).get('aurum_attempt')
        with database(write=True) as conn:
            attempt = conn.execute('SELECT * FROM checkout_attempts WHERE request_id = ?', (key,)).fetchone()
            if attempt:
                if not attempt['session_id']:
                    return self.reply(503, {'mensaje': 'Sesión todavía no registrada.'})
                if (session.get('id') != attempt['session_id'] or session.get('livemode') is not False or
                        session.get('amount_total') != attempt['unit_amount'] * attempt['cantidad'] or
                        session.get('currency') != stripe_piloto.CURRENCY or session.get('mode') != 'payment'):
                    return self.reply(400, {'mensaje': 'La sesión no coincide con el pedido.'})
                if event['type'] in ('checkout.session.async_payment_failed', 'checkout.session.expired'):
                    conn.execute("UPDATE checkout_attempts SET state = 'closed' WHERE request_id = ? AND state = 'pending'", (key,))
                elif session.get('payment_status') == 'paid':
                    conn.execute(
                        'INSERT OR IGNORE INTO orders(request_id, token, bebida, cantidad, created_at) VALUES(?,?,?,?,?)',
                        (key, secrets.token_urlsafe(18), attempt['bebida'], attempt['cantidad'], now()))
                    conn.execute("UPDATE checkout_attempts SET state = 'paid', payment_intent = COALESCE(?, payment_intent) WHERE request_id = ?",
                                 (session.get('payment_intent'), key))
                    self.update_refund_totals(conn, key)
        self.reply(200, {'ok': True})

    def stripe_refund(self, event):
        refund = event['data']['object']
        intent = refund.get('payment_intent')
        status = refund.get('status')
        amount = refund.get('amount')
        if not isinstance(intent, str) or not re.fullmatch(r'pi_[A-Za-z0-9]+', intent):
            return self.reply(200, {'ok': True})
        if (refund.get('currency') != stripe_piloto.CURRENCY or type(amount) is not int or amount <= 0
                or status not in ('pending', 'requires_action', 'succeeded', 'failed', 'canceled')):
            return self.reply(200, {'ok': True})
        with database() as conn:
            attempt = conn.execute('SELECT * FROM checkout_attempts WHERE payment_intent = ?', (intent,)).fetchone()
        if not attempt:
            try:
                session_id = stripe_piloto.session_for_payment(intent)
            except stripe_piloto.StripeError:
                return self.reply(503, {'mensaje': 'No se pudo consultar la sesión en Stripe.'})
            with database() as conn:
                attempt = conn.execute('SELECT * FROM checkout_attempts WHERE session_id = ?', (session_id,)).fetchone()
        if attempt and amount <= attempt['unit_amount'] * attempt['cantidad']:
            key = attempt['request_id']
            with database(write=True) as conn:
                conn.execute("""
                    INSERT INTO stripe_refunds (id, request_id, amount, status, event_time)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET status = excluded.status, event_time = excluded.event_time
                    WHERE excluded.event_time > stripe_refunds.event_time
                       OR (excluded.event_time = stripe_refunds.event_time
                           AND (CASE excluded.status WHEN 'failed' THEN 3 WHEN 'canceled' THEN 3
                                WHEN 'succeeded' THEN 2 ELSE 1 END)
                            >= (CASE stripe_refunds.status WHEN 'failed' THEN 3 WHEN 'canceled' THEN 3
                                WHEN 'succeeded' THEN 2 ELSE 1 END))
                    """, (refund['id'], key, amount, status, event['created']))
                conn.execute('UPDATE checkout_attempts SET payment_intent = ? WHERE request_id = ?', (intent, key))
                self.update_refund_totals(conn, key)
        self.reply(200, {'ok': True})

    def update_refund_totals(self, conn, key):
        totals = conn.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN status = 'succeeded' THEN amount END), 0),
                COALESCE(SUM(CASE WHEN status IN ('pending', 'requires_action') THEN amount END), 0),
                COALESCE(SUM(CASE WHEN status IN ('failed', 'canceled') THEN amount END), 0)
            FROM stripe_refunds WHERE request_id = ?
            """, (key,)).fetchone()
        conn.execute("""
            UPDATE orders SET refunded = ?, refund_pending = ?, refund_failed = ?,
                refund_blocks_pickup = (? + ? >=
                    (SELECT unit_amount * cantidad FROM checkout_attempts WHERE request_id = ?))
            WHERE request_id = ?
            """, (*totals, totals[0], totals[1], key, key))
        conn.execute("""
            UPDATE wallet_ready_notices SET state = 'superseded'
            WHERE order_id IN (SELECT id FROM orders WHERE request_id = ? AND refund_blocks_pickup = 1)
                AND state = 'pending_activation'
            """, (key,))

    def interest_registration(self,data,create):
        key=str(UUID(str(data.get('clave'))))
        with database(write=create) as conn:
            row=conn.execute('SELECT * FROM interest_requests WHERE request_id=?',(key,)).fetchone()
            existed=row is not None
            if row is None:
                if not create:
                    return self.reply(404,{'mensaje':'No encontramos esa consulta local.'})
                if data.get('sitio_web'):
                    # Trampa para robots: un campo invisible que una persona nunca llena. Se finge éxito y no se guarda nada.
                    return self.reply(201,{'referencia':'CLB' if data.get('tipo')=='club' else 'EVT','tipo':data.get('tipo'),'created_at':now(),'simulado':True})
                try:
                    values=interes_local.fields(data)
                except ValueError as exc:
                    raise InputError(str(exc)) from exc
                if limites.enabled(PRODUCTION):
                    try:
                        limites.check(conn,'registro',self.address_print())
                    except limites.LimitError as exc:
                        return self.limited(exc)
                if values[0] in ('club','espera') and conn.execute(
                    'SELECT 1 FROM interest_requests WHERE tipo=? AND email=?',(values[0],values[2])).fetchone():
                    # Misma respuesta que un registro nuevo: no se revela si un email ya está en la lista.
                    return self.reply(201,{'referencia':'CLB' if values[0]=='club' else 'EVT','tipo':values[0],'created_at':now(),'simulado':True})
                consent=interes_local.EMAIL_CONSENT_VERSION if values[0] in ('club','espera') else None
                conn.execute('''INSERT INTO interest_requests
                    (request_id,tipo,nombre,email,evento,fecha,ciudad,invitados,nota,created_at,email_consent_version)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(key,*values,now(),consent))
                row=conn.execute('SELECT * FROM interest_requests WHERE request_id=?',(key,)).fetchone()
            result=interes_local.confirmation(row)
            if row['tipo']=='club':
                # Quien solicita acceso recibe al momento su número y su pase de miembro.
                member=(miembros.issue(conn,key,row['nombre'],row['email'],row['created_at']) if create
                        else miembros.for_request(conn,key))
                if member is not None:
                    result.update(miembro=miembros.public(member),pase=member_passes(member))
        return self.reply(200 if existed else 201,result)

    def club_registration(self,data,create):
        key=str(UUID(str(data.get('clave'))))
        with database(write=create) as conn:
            row=conn.execute('SELECT * FROM club_members WHERE request_id=?',(key,)).fetchone()
            existed=row is not None
            if row is None:
                if not create:
                    return self.reply(404,{'mensaje':'No encontramos ese registro de prueba.'})
                try:
                    name,email,phone=club_local.fields(data)
                except ValueError as exc:
                    raise InputError(str(exc)) from exc
                if conn.execute('SELECT 1 FROM club_members WHERE email=? OR telefono=?',(email,phone)).fetchone():
                    return self.reply(409,{'mensaje':'Ese contacto ya tiene un registro local. Conserva el navegador donde lo creaste.'})
                conn.execute('INSERT INTO club_members(request_id,nombre,email,telefono,created_at) VALUES(?,?,?,?,?)',
                             (key,name,email,phone,now()))
                row=conn.execute('SELECT * FROM club_members WHERE request_id=?',(key,)).fetchone()
            result=dict(miembro=club_local.member(row),**club_local.stats(conn))
        return self.reply(200 if existed else 201,result)

    def experience_order(self, data, create):
        key = str(UUID(str(data.get('clave'))))
        with database(write=create) as conn:
            row = conn.execute('SELECT * FROM orders WHERE request_id = ? AND items_json IS NOT NULL', (key,)).fetchone()
            repeated = row is not None
            if row is None:
                if not create:
                    return self.reply(404, {'mensaje': 'No encontramos ese pedido. Puedes volver a tus bebidas.'})
                if conn.execute('SELECT 1 FROM orders WHERE request_id = ?', (key,)).fetchone():
                    return self.reply(409, {'mensaje': 'Esta referencia pertenece a otra prueba. Vuelve a revisar tus bebidas.'})
                try:
                    buyer = clientes.customer(data)
                    items = experiencia_pedidos.items_for_request(data, buyer['nombre'])
                except ValueError as exc:
                    raise InputError(str(exc)) from exc
                total = sum(item['precio'] * item['cantidad'] for item in items)
                quantity = sum(item['cantidad'] for item in items)
                title = items[0]['nombre'] if len(items) == 1 else f'{len(items)} bebidas diferentes'
                created = now()
                if limites.enabled(PRODUCTION):
                    try:
                        address = self.address_print()
                        if PRODUCTION:
                            limites.check_pending(conn, address, created, 35 * 60_000)
                        limites.check(conn, 'pedido', address)
                    except limites.LimitError as exc:
                        return self.limited(exc)
                try:
                    pickup = horario.choose(conn, data, quantity, created)
                except ValueError as exc:
                    raise InputError(str(exc)) from exc
                except LookupError as exc:
                    return self.reply(409, {'mensaje': str(exc), 'horario': True})
                consent = buyer['avisos_sms'] and (avisos.provider_configured() or not PRODUCTION)
                conn.execute('INSERT INTO orders(request_id,token,bebida,cantidad,created_at,items_json,total_amount,'
                             'customer_name,customer_phone,customer_language,sms_consent,sms_consent_at,sms_consent_version,'
                             'pickup_kind,pickup_at,pickup_end,pickup_slot)'
                             ' VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                             (key, secrets.token_urlsafe(18), title, quantity, created, json.dumps(items), total,
                              buyer['nombre'], buyer['telefono'], buyer['idioma'], int(consent),
                              created if consent else None, clientes.CONSENT_VERSION if consent else None, *pickup))
                conn.execute('UPDATE orders SET payment_state = ?, paid_at = ?, buyer_address = ? WHERE request_id = ?',
                             ('pendiente' if PRODUCTION else 'simulado', None if PRODUCTION else created,
                              self.address_print() if limites.enabled(PRODUCTION) else None, key))
                row = conn.execute('SELECT * FROM orders WHERE request_id = ?', (key,)).fetchone()
        if PRODUCTION and create:
            return self.checkout_for(row, repeated)
        if PRODUCTION and row['payment_state'] == 'pendiente':
            row = self.reconcile(row)
        return self.reply(200 if repeated else 201, {
            'pedido': snapshot(row), 'total': row['total_amount'],
            'confirmacion': 'square' if PRODUCTION else 'simulada',
            'qr': f"/api/qr/{row['token']}.png",
            'mensaje': 'Pedido recuperado.' if repeated else 'Pedido de prueba confirmado.'
        })

    def counter_access(self, action, data):
        address = self.client_address_for_limits()
        cookie = None  # (token, max_age) si la respuesta debe fijar o borrar la sesión
        # 1) Todo se decide y se guarda dentro de la transacción. Los rechazos también se guardan
        #    (intentos fallidos y registro), porque el error se atrapa dentro y no se deshace.
        # 2) La respuesta se envía DESPUÉS de confirmar la transacción: si se enviara antes, una petición
        #    inmediata del mismo cliente podría ver el estado anterior (p. ej. una sesión recién cerrada).
        with database(write=True) as conn:
            try:
                if action == 'preparar':
                    status, body = 200, acceso_mostrador.prepare(conn, OWNER_KEY, data.get('clave_inicial'), address)
                    body['qr'] = segno.make(body['enlace'], error='m').png_data_uri(scale=5, border=2)
                elif action == 'configurar':
                    token = acceso_mostrador.configure(conn, OWNER_KEY, data.get('clave_inicial'), data.get('contrasena'),
                                                       data.get('codigo'), data.get('dispositivo'), address)
                    status, body, cookie = 200, {'ok': True}, (token, acceso_mostrador.SESSION_SECONDS)
                elif action == 'entrar':
                    token = acceso_mostrador.login(conn, OWNER_KEY, data.get('contrasena'), data.get('codigo'),
                                                   data.get('dispositivo'), address)
                    acceso_mostrador.logout(conn, self.counter_token())
                    status, body, cookie = 200, {'ok': True}, (token, acceso_mostrador.SESSION_SECONDS)
                elif action == 'salir':
                    acceso_mostrador.logout(conn, self.counter_token(), address)
                    status, body, cookie = 200, {'ok': True}, ('', 0)
                elif action == 'revocar':
                    target = data.get('id')
                    if not self.staff(conn):
                        status, body = 401, {'mensaje': 'Inicia sesión en el mostrador con tu contraseña y tu código.'}
                    elif data.get('todos') is True:
                        acceso_mostrador.revoke(conn, None, self.counter_token(), everyone=True, address=address)
                        status, body, cookie = 200, {'ok': True, 'cerrada': True}, ('', 0)
                    elif type(target) is not int:
                        status, body = 400, {'mensaje': 'Dispositivo inválido.'}
                    else:
                        acceso_mostrador.revoke(conn, target, self.counter_token(), address=address)
                        status, body = 200, {'ok': True}
                else:
                    status, body = 404, {'mensaje': 'Acción no disponible.'}
            except acceso_mostrador.AccessError as exc:
                status, body = exc.status, {'mensaje': str(exc)}
        if cookie is not None:
            return self.counter_cookie(cookie[0], cookie[1], body)
        return self.reply(status, body)

    def square_webhook(self):
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if not 0 < length <= 512_000:
            return self.reply(400, {'mensaje': 'Evento inválido.'})
        payload = self.rfile.read(length)  # cuerpo sin modificar: la firma se calcula sobre estos bytes
        try:
            event = pago_square.parse_event(payload, self.headers.get('x-square-hmacsha256-signature'),
                                            configuracion.SQUARE_WEBHOOK_KEY, SQUARE_HOOK_URL)
        except ValueError:
            return self.reply(400, {'mensaje': 'Firma inválida.'})
        kind = event['type']
        obj = ((event.get('data') or {}).get('object') or {})
        with database(write=True) as conn:
            # Square puede repetir un aviso: cada event_id se procesa una sola vez.
            if conn.execute('SELECT 1 FROM webhook_events WHERE event_id = ?', (event['event_id'],)).fetchone():
                return self.reply(200, {'recibido': True, 'repetido': True})
            conn.execute('INSERT INTO webhook_events(event_id, kind, received_at) VALUES (?,?,?)',
                         (event['event_id'], kind, now()))
            if kind in ('payment.created', 'payment.updated'):
                found = obj.get('payment') or {}
                row = conn.execute('SELECT * FROM orders WHERE pago_orden = ?', (found.get('order_id'),)).fetchone()
                # Se acredita solo si el cobro corresponde a este pedido: misma orden, ubicación, importe y moneda.
                if row and pago_square.credits(found, row['pago_orden'], row['total_amount'], configuracion.SQUARE_LOCATION):
                    conn.execute("UPDATE orders SET payment_state = 'pagado', paid_at = COALESCE(paid_at, ?), pago_id = ? "
                                 "WHERE id = ? AND payment_state IN ('pendiente', 'expirado')", (now(), found['id'], row['id']))
            elif kind in ('refund.created', 'refund.updated'):
                found = obj.get('refund') or {}
                if found.get('status') == 'COMPLETED' and found.get('payment_id'):
                    try:
                        full = pago_square.refunded_in_full(PAYMENTS, found['payment_id'])
                    except pago_square.PaymentError:
                        # Sin respuesta de Square no se decide nada; Square reintentará el aviso.
                        conn.execute('DELETE FROM webhook_events WHERE event_id = ?', (event['event_id'],))
                        return self.reply(503, {'mensaje': 'No se pudo consultar el pago en Square.'})
                    if full:
                        conn.execute("UPDATE orders SET payment_state = 'reembolsado', refund_blocks_pickup = 1 "
                                     "WHERE pago_id = ?", (found['payment_id'],))
        return self.reply(200, {'recibido': True})

    def reconcile(self, row):
        """Pedido pendiente: vence si pasó la reserva; si no, pregunta a Square si ya se pagó (por si el aviso tarda)."""
        if row['created_at'] < now() - pago_square.HOLD_MINUTES * 60_000:
            pago_square.delete_link(PAYMENTS, row['pago_enlace'])
            with database(write=True) as conn:
                conn.execute("UPDATE orders SET payment_state = 'expirado' WHERE id = ? AND payment_state = 'pendiente'", (row['id'],))
                return conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()
        if not row['pago_orden']:
            return row
        found = pago_square.paid_payment_for(PAYMENTS, row['pago_orden'], row['total_amount'])
        if found is None:
            return row
        with database(write=True) as conn:
            conn.execute("UPDATE orders SET payment_state = 'pagado', paid_at = COALESCE(paid_at, ?), pago_id = ? "
                         "WHERE id = ? AND payment_state IN ('pendiente', 'expirado')", (now(), found['id'], row['id']))
            return conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()

    def checkout_for(self, row, repeated):
        if row['payment_state'] == 'pendiente':
            row = self.reconcile(row)
        state = row['payment_state']
        if state == 'expirado':
            return self.reply(409, {'mensaje': 'Tu reserva de pago venció. Vuelve a confirmar tu pedido.', 'pago_vencido': True})
        if state == 'pendiente':
            url = row['pago_url']
            if not url:
                try:
                    link_id, order_id, url = pago_square.create_link(PAYMENTS, row['request_id'], json.loads(row['items_json']), ORIGIN)
                except pago_square.PaymentError as exc:
                    return self.reply(502, {'mensaje': str(exc), 'codigo': exc.code})
                with database(write=True) as conn:
                    conn.execute('UPDATE orders SET pago_enlace = ?, pago_orden = ?, pago_url = ? WHERE id = ? AND pago_orden IS NULL',
                                 (link_id, order_id, url, row['id']))
                    url = conn.execute('SELECT pago_url FROM orders WHERE id = ?', (row['id'],)).fetchone()['pago_url']
            return self.reply(200 if repeated else 201, {'pedido': snapshot(row), 'pago_url': url,
                                                         'mensaje': 'Te llevamos al pago seguro de Square.'})
        return self.reply(200, {'pedido': snapshot(row), 'total': row['total_amount'], 'confirmacion': 'square',
                                'qr': f"/api/qr/{row['token']}.png", 'mensaje': 'Pedido recuperado.'})

    def arrival(self, data):
        key = str(UUID(str(data.get('clave'))))
        with database(write=True) as conn:
            if limites.enabled(PRODUCTION):
                try:
                    limites.check(conn, 'cliente', self.address_print())
                except limites.LimitError as exc:
                    return self.limited(exc)
            row = conn.execute('SELECT * FROM orders WHERE request_id = ? AND items_json IS NOT NULL', (key,)).fetchone()
            if row is None:
                return self.reply(404, {'mensaje': 'No encontramos ese pedido.'})
            if row['delivered_at'] is not None:
                return self.reply(409, {'mensaje': 'Este pedido ya fue entregado.'})
            if row['refund_blocks_pickup']:
                return self.reply(409, {'mensaje': 'Este pedido fue cancelado.'})
            if not paid(row):
                return self.reply(409, {'mensaje': 'Tu pago aún no se confirma.'})
            first = row['arrived_at'] is None
            if first:
                # La hora se escribe una sola vez; tocar de nuevo no la cambia.
                conn.execute('UPDATE orders SET arrived_at = ? WHERE id = ?', (max(now(), row['created_at']), row['id']))
                row = conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()
        return self.reply(200, {'pedido': snapshot(row), 'total': row['total_amount'], 'confirmacion': 'simulada',
                                'qr': f"/api/qr/{row['token']}.png",
                                'mensaje': 'Avisamos al mostrador que llegaste.' if first else 'El mostrador ya sabe que llegaste.'})

    def cancel_order(self, data):
        key = str(UUID(str(data.get('clave'))))
        with database(write=True) as conn:
            if limites.enabled(PRODUCTION):
                try:
                    limites.check(conn, 'cliente', self.address_print())
                except limites.LimitError as exc:
                    return self.limited(exc)
            row = conn.execute('SELECT * FROM orders WHERE request_id = ? AND items_json IS NOT NULL', (key,)).fetchone()
            if row is None:
                return self.reply(404, {'mensaje': 'No encontramos ese pedido.'})
            moment = now()
            if not reembolsos.can_cancel(row, moment):
                if row['cancelled_at'] is not None:
                    reason = 'Este pedido ya está cancelado.'
                elif row['preparing_at'] is not None or row['ready_at'] is not None or row['delivered_at'] is not None:
                    reason = 'Ya empezamos a preparar tu pedido; ya no se puede cancelar.'
                elif not reembolsos.paid(row):
                    reason = 'Tu pago aún no se confirma.'
                else:
                    reason = 'Faltan menos de 15 minutos para tu recogida; ya no se puede cancelar.'
                return self.reply(409, {'mensaje': reason})
            amount, refund_id = reembolsos.refundable(row), None
            if PRODUCTION and amount:
                try:
                    refund_id = pago_square.refund(PAYMENTS, row['pago_id'], amount, f'cancelar-{key}')
                except pago_square.PaymentError as exc:
                    return self.reply(502, {'mensaje': str(exc)})
            conn.execute("UPDATE orders SET cancelled_at = ?, refunded = refunded + ?, refund_blocks_pickup = 1, "
                         "payment_state = CASE WHEN payment_state = 'pagado' THEN 'reembolsado' ELSE payment_state END WHERE id = ?",
                         (moment, amount, row['id']))
            conn.execute('INSERT INTO refunds(order_id, amount, reason, stripe_refund, created_at) VALUES (?,?,?,?,?)',
                         (row['id'], amount, 'cancelación del cliente', refund_id, moment))
            row = conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()
        money = f'${amount / 100:.2f}'
        message = (f'Cancelamos tu pedido y te devolvimos {money}. Puede tardar de 5 a 10 días hábiles en verse en tu tarjeta.'
                   if PRODUCTION else f'Cancelamos tu pedido. En la demo, el reembolso de {money} es simulado.')
        return self.reply(200, {'pedido': snapshot(row), 'mensaje': message})

    def refund_drink(self, data):
        order_id, line = data.get('id'), data.get('linea')
        if type(order_id) is not int or type(line) is not int:
            raise InputError('Pedido o bebida inválidos.')
        with database(write=True) as conn:
            if not self.staff(conn):
                return self.staff_required()
            row = conn.execute('SELECT * FROM orders WHERE id = ? AND items_json IS NOT NULL', (order_id,)).fetchone()
            if row is None or not reembolsos.paid(row) or row['cancelled_at'] is not None:
                return self.reply(409, {'mensaje': 'Este pedido no admite reembolsos.'})
            items = json.loads(row['items_json'])
            if not 0 <= line < len(items):
                raise InputError('Bebida inválida.')
            item = items[line]
            done = item.get('reembolsadas', 0)
            if done >= item['cantidad']:
                return self.reply(409, {'mensaje': f"Ya se reembolsaron todas las unidades de {item['nombre']}."})
            amount = item['precio']
            if amount > reembolsos.refundable(row):
                return self.reply(409, {'mensaje': 'El importe supera lo que queda por reembolsar.'})
            refund_id = None
            if PRODUCTION:
                try:
                    refund_id = pago_square.refund(PAYMENTS, row['pago_id'], amount,
                                                   f"bebida-{row['request_id']}-{line}-{done + 1}")
                except pago_square.PaymentError as exc:
                    return self.reply(502, {'mensaje': str(exc)})
            item['reembolsadas'] = done + 1
            total_refunded = (row['refunded'] or 0) + amount
            full = total_refunded >= row['total_amount']
            conn.execute("UPDATE orders SET items_json = ?, refunded = ?, "
                         "refund_blocks_pickup = CASE WHEN ? AND delivered_at IS NULL THEN 1 ELSE refund_blocks_pickup END, "
                         "payment_state = CASE WHEN ? AND payment_state = 'pagado' THEN 'reembolsado' ELSE payment_state END WHERE id = ?",
                         (json.dumps(items), total_refunded, int(full), int(full), row['id']))
            conn.execute('INSERT INTO refunds(order_id, amount, reason, stripe_refund, created_at) VALUES (?,?,?,?,?)',
                         (row['id'], amount, f"bebida: {item['nombre']}", refund_id, now()))
            row = conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()
        return self.reply(200, {'pedido': snapshot(row, staff=True),
                                'mensaje': f"Reembolso de ${amount / 100:.2f} por {item['nombre']}" + ('.' if PRODUCTION else ' (simulado en la demo).')})

    def feedback(self, data):
        key = str(UUID(str(data.get('clave'))))
        value, note = data.get('valor'), data.get('nota', '')
        if value not in ('volveria', 'bien', 'no'):
            raise InputError('Elige una de las tres opciones.')
        if not isinstance(note, str) or len(note) > 500 or any(ord(c) < 32 and c not in '\n\r\t' for c in note):
            raise InputError('Revisa tu comentario (máximo 500 caracteres).')
        with database(write=True) as conn:
            if limites.enabled(PRODUCTION):
                try:
                    limites.check(conn, 'cliente', self.address_print())
                except limites.LimitError as exc:
                    return self.limited(exc)
            row = conn.execute('SELECT * FROM orders WHERE request_id = ? AND items_json IS NOT NULL', (key,)).fetchone()
            if row is None:
                return self.reply(404, {'mensaje': 'No encontramos ese pedido.'})
            if row['delivered_at'] is None:
                return self.reply(409, {'mensaje': 'Podrás opinar cuando recojas tu pedido.'})
            if row['feedback_value'] is None:
                # Una sola opinión por pedido; repetir no la cambia.
                conn.execute('UPDATE orders SET feedback_value = ?, feedback_note = ?, feedback_at = ? WHERE id = ?',
                             (value, note.strip() or None, now(), row['id']))
                row = conn.execute('SELECT * FROM orders WHERE id = ?', (row['id'],)).fetchone()
                message = 'Gracias. Lo tomamos en cuenta para tu próximo ritual.'
            else:
                message = 'Ya recibimos tu opinión. Gracias.'
        return self.reply(200, {'pedido': snapshot(row), 'mensaje': message})

    def notify(self, order_id):
        if type(order_id) is not int or not 1 <= order_id < 2**63:
            raise InputError('Número de pedido inválido.')
        with database(write=True) as conn:
            if not self.staff(conn):
                raise StaffRequired
            row = conn.execute('SELECT * FROM orders WHERE id = ? AND items_json IS NOT NULL', (order_id,)).fetchone()
            if row is None or not paid(row):
                return self.reply(404, {'mensaje': 'Pedido desconocido.'})
            order = snapshot(row, staff=True)
            if row['ready_at'] is None or row['delivered_at'] is not None or row['refund_blocks_pickup']:
                return self.reply(409, {'mensaje': 'Solo se avisa cuando el pedido está listo y sin entregar.'})
            channel = order['canal_aviso']
            if channel is None:
                return self.reply(409, {'mensaje': 'Este cliente no aceptó avisos por SMS. Consultará su comprobante.'})
            text = avisos.message(order)
            if channel != 'manual':
                # sms y wallet existen en el diseño pero no se activan sin autorización del propietario.
                return self.reply(503, {'mensaje': 'Este canal todavía no está activado.'})
            moment = now()
            conn.execute('INSERT INTO notices(order_id, channel, message, created_at) VALUES(?,?,?,?)',
                         (row['id'], channel, text, moment))
            conn.execute('UPDATE orders SET notice_at = ?, notice_channel = ? WHERE id = ?', (moment, channel, row['id']))
        return self.reply(200, {
            'canal': channel, 'mensaje_sms': text, 'segmentos': avisos.segments(text),
            'enlace': f"sms:{row['customer_phone']}?&body=" + quote(text),
            'mensaje': f"Aviso preparado para {row['customer_name']}. Envíalo desde Mensajes."
        })

    def register(self, data):
        key = str(UUID(str(data.get('clave'))))
        drink = data.get('bebida')
        qty = data.get('cantidad')
        if drink not in MENU or type(qty) is not int or not 1 <= qty <= 8:
            raise InputError('Selecciona una bebida y una cantidad de 1 a 8.')
        with database(write=True) as conn:
            row = conn.execute('SELECT * FROM orders WHERE request_id = ?', (key,)).fetchone()
            repeated = row is not None
            if not repeated:
                conn.execute('INSERT INTO orders(request_id, token, bebida, cantidad, created_at) VALUES(?,?,?,?,?)',
                             (key, secrets.token_urlsafe(18), drink, qty, now()))
                row = conn.execute('SELECT * FROM orders WHERE request_id = ?', (key,)).fetchone()
        self.reply(200 if repeated else 201, {
            'pedido': snapshot(row), 'qr': f"/api/qr/{row['token']}.png",
            'wallet': wallet_url(row),
            'total': stripe_piloto.PRICES[row['bebida']] * row['cantidad'] if WALKTHROUGH else None,
            'mensaje': 'Se recuperó el pedido original.' if repeated else 'Pedido simulado registrado.'
        })

    def scan(self, image, direct=False):
        # La lectura del QR ahora ocurre en el navegador del mostrador (cámara, imagen o lector USB),
        # que envía solo el código a /api/entrega-directa. Se conserva la ruta por compatibilidad.
        if direct:
            return self.reply(200, {'detectado': False})
        raise InputError('Lee el QR con la cámara del mostrador, el lector o una imagen desde el panel.')
        token = ''
        with database() as conn:
            conn.execute('BEGIN')
            if not self.staff(conn):
                raise StaffRequired
            row = conn.execute('SELECT * FROM orders WHERE token = ?', (token,)).fetchone()
        return self.pickup_candidate(row, 'QR desconocido. Revisa el código e inténtalo de nuevo.')

    def pickup_candidate(self, row, missing_message):
        if not row:
            return self.reply(404, {'mensaje': missing_message})
        if row['refund_blocks_pickup']:
            return self.reply(409, {'mensaje': 'Retiro bloqueado por reembolso total.'})
        if row['delivered_at'] is not None:
            return self.reply(200, {'pedido': snapshot(row), 'mensaje': 'Este pedido ya fue entregado.'})
        if row['ready_at'] is None:
            return self.reply(409, {'mensaje': 'El pedido aún no está listo. Márcalo como Listo y vuelve a verificar el retiro.'})
        self.reply(200, {'pedido': snapshot(row), 'token': row['token'],
                         'mensaje': 'Pedido listo. Confirma la entrega al entregarlo.'})

    def adjust_pickup(self, data):
        order_id, quantity = data.get('id'), data.get('cantidad')
        if type(order_id) is not int or not 1 <= order_id < 2**63 or type(quantity) is not int:
            raise InputError('Pedido o cantidad inválidos.')
        with database(write=True) as conn:
            if not self.staff(conn):
                raise StaffRequired
            row = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
            if not row:
                return self.reply(404, {'mensaje': 'Pedido desconocido.'})
            if not row['refunded'] or row['refund_blocks_pickup'] or row['delivered_at'] is not None:
                return self.reply(409, {'mensaje': 'El pedido ya no permite ajustar el retiro.'})
            if not 1 <= quantity <= row['cantidad']:
                raise InputError('El retiro debe incluir entre una bebida y la cantidad original.')
            previous = row['pickup_quantity'] or row['cantidad']
            if quantity != previous:
                conn.execute(
                    'UPDATE orders SET pickup_quantity = ?, ready_at = ? WHERE id = ?',
                    (quantity, None if quantity > previous else row['ready_at'], order_id))
                if quantity > previous:
                    conn.execute("UPDATE wallet_ready_notices SET state = 'superseded' WHERE order_id = ? AND state = 'pending_activation'",
                                 (order_id,))
            updated = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
        self.reply(200, {'pedido': snapshot(updated), 'mensaje': 'Cantidad de retiro actualizada.'})

    def transition(self, identifier, delivery, *, direct=False, preparing=False):
        if delivery:
            if not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9_-]{24}', identifier):
                raise InputError('QR inválido.')
            query = 'SELECT * FROM orders WHERE token = ?'
            column = 'delivered_at'
        else:
            if type(identifier) is not int or not 1 <= identifier < 2**63:
                raise InputError('Número de pedido inválido.')
            query = 'SELECT * FROM orders WHERE id = ?'
            column = 'preparing_at' if preparing else 'ready_at'
        with database(write=True) as conn:
            if not self.staff(conn):
                raise StaffRequired
            row = conn.execute(query, (identifier,)).fetchone()
            if not row or not paid(row):
                return self.reply(404, {'mensaje': 'QR desconocido.' if delivery else 'Pedido desconocido.'})
            if delivery and row['delivered_at'] is not None:
                return self.reply(200, {'pedido': snapshot(row), 'mensaje': 'Este pedido ya fue entregado.'})
            if row['refund_blocks_pickup']:
                return self.reply(409, {'mensaje': 'Retiro bloqueado por reembolso total.'})
            if delivery and (not direct or SHOP) and row['ready_at'] is None:
                return self.reply(409, {'mensaje': 'El pedido aún no está listo.'})
            if row[column] is None:
                if not delivery and (row['delivered_at'] is not None or (preparing and row['ready_at'] is not None)):
                    return self.reply(409, {'mensaje': 'La preparación ya concluyó.'})
                stamp = max(now(), row['ready_at'] or row['created_at'], row['preparing_at'] or 0)
                if column == 'ready_at':
                    previous_notice = conn.execute(
                        'SELECT MAX(ready_at) FROM wallet_ready_notices WHERE order_id = ?', (row['id'],)).fetchone()[0]
                    stamp = max(stamp, (previous_notice or 0) + 1)
                conn.execute(f'UPDATE orders SET {column} = ? WHERE id = ?', (stamp, row['id']))
                row = conn.execute(query, (identifier,)).fetchone()
                if column == 'ready_at':
                    conn.execute(
                        "INSERT INTO wallet_ready_notices(order_id, ready_at, message, state) VALUES (?, ?, ?, 'pending_activation')",
                        (row['id'], stamp, wallet_pedido.ready_change_message(row).replace('%@', 'Listo')))
                if delivery:
                    conn.execute("UPDATE wallet_ready_notices SET state = 'superseded' WHERE order_id = ? AND state = 'pending_activation'",
                                 (row['id'],))
            message = ('Entrega confirmada.' if delivery else
                       'Pedido en preparación.' if preparing else 'Pedido marcado como Listo.')
            if column == 'ready_at' and SHOP:
                message += ' El estado se actualiza en la página del pedido.'
        self.reply(200, {'pedido': snapshot(row), 'mensaje': message})


def migrate_orders(conn):
    # The legacy schema required a ready timestamp even for a direct handoff.
    if conn.execute('PRAGMA user_version').fetchone()[0] >= 1:
        return
    existing = {row['name'] for row in conn.execute('PRAGMA table_info(orders)')}
    if existing:
        conn.execute('ALTER TABLE orders RENAME TO legacy_orders')
    conn.execute("""CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            request_id TEXT NOT NULL UNIQUE,
            token TEXT NOT NULL UNIQUE,
            bebida TEXT NOT NULL,
            cantidad INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            preparing_at INTEGER CHECK (preparing_at >= created_at),
            ready_at INTEGER CHECK (ready_at >= created_at),
            delivered_at INTEGER CHECK (delivered_at >= COALESCE(ready_at, preparing_at, created_at)),
            refunded INTEGER NOT NULL DEFAULT 0,
            refund_pending INTEGER NOT NULL DEFAULT 0,
            refund_failed INTEGER NOT NULL DEFAULT 0,
            refund_blocks_pickup INTEGER NOT NULL DEFAULT 0,
            pickup_quantity INTEGER
        )""")
    if existing:
        current = [row['name'] for row in conn.execute('PRAGMA table_info(orders)')]
        columns = ', '.join(column for column in current if column in existing)
        conn.execute(f'INSERT INTO orders ({columns}) SELECT {columns} FROM legacy_orders')
        conn.execute('DROP TABLE legacy_orders')
    conn.execute('PRAGMA user_version = 1')


if __name__ == '__main__':
    issues = configuracion.problems(PORT, OWNER_KEY)
    if issues:
        sys.exit('No se puede arrancar en modo produccion:\n- ' + '\n- '.join(issues))
    if WALKTHROUGH and (STRIPE_SECRET or os.environ.get('AURUM_STRIPE_CLI')):
        sys.exit('El recorrido de demostración requiere un entorno separado de Stripe.')
    if OWNER_PROTECTED and not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', OWNER_KEY):
        sys.exit('Configura una clave privada aleatoria para el propietario.')
    with database(write=True) as conn:
        migrate_orders(conn)
        if SHOP:
            club_local.initialize(conn)
            interes_local.initialize(conn)
            miembros.initialize(conn)
        columns = {row['name'] for row in conn.execute('PRAGMA table_info(orders)')}
        for name, kind in (('items_json', 'TEXT'), ('total_amount', 'INTEGER'), *CUSTOMER_COLUMNS):
            if name not in columns:
                conn.execute(f'ALTER TABLE orders ADD COLUMN {name} {kind}')
        limites.initialize(conn)
        conn.execute('CREATE TABLE IF NOT EXISTS webhook_events (event_id TEXT PRIMARY KEY, kind TEXT NOT NULL, received_at INTEGER NOT NULL)')
        conn.execute('''CREATE TABLE IF NOT EXISTS refunds (
            id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), amount INTEGER NOT NULL,
            reason TEXT NOT NULL, stripe_refund TEXT, created_at INTEGER NOT NULL)''')
        conn.execute("""CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES orders(id),
            channel TEXT NOT NULL CHECK (channel IN ('manual', 'sms', 'wallet')),
            message TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )""")
        if OWNER_PROTECTED:
            acceso_propietario.initialize(conn)
        if PRODUCTION:
            acceso_mostrador.initialize(conn)
            if '--restablecer-acceso' in sys.argv[3:]:
                acceso_mostrador.reset(conn)
                print('Acceso al mostrador restablecido. Vuelve a configurarlo con la clave inicial.', flush=True)
        conn.execute("""CREATE TABLE IF NOT EXISTS checkout_attempts (
            request_id TEXT PRIMARY KEY,
            bebida TEXT NOT NULL,
            cantidad INTEGER NOT NULL,
            unit_amount INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            session_id TEXT UNIQUE,
            session_url TEXT,
            state TEXT NOT NULL DEFAULT 'pending'
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS stripe_refunds (
            id TEXT PRIMARY KEY, request_id TEXT NOT NULL, amount INTEGER NOT NULL,
            status TEXT NOT NULL, event_time INTEGER NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS wallet_ready_notices (
            order_id INTEGER NOT NULL REFERENCES orders(id),
            ready_at INTEGER NOT NULL,
            message TEXT NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('pending_activation', 'superseded')),
            PRIMARY KEY (order_id, ready_at)
        )""")
        if 'payment_intent' not in {row['name'] for row in conn.execute('PRAGMA table_info(checkout_attempts)')}:
            conn.execute('ALTER TABLE checkout_attempts ADD COLUMN payment_intent TEXT')
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS checkout_payment_intent ON checkout_attempts(payment_intent)')
    if os.environ.get('AURUM_WALLET_CONFIG'):
        try:
            WALLET = wallet_pedido.PassIssuer(os.environ['AURUM_WALLET_CONFIG'], ROOT)
        except wallet_pedido.WalletError as exc:
            sys.exit(str(exc))
    if os.environ.get('AURUM_GOOGLE_WALLET_CREDENTIALS'):
        try:
            GOOGLE = google_wallet.GoogleWallet(os.environ['AURUM_GOOGLE_WALLET_CREDENTIALS'],
                                                os.environ.get('AURUM_GOOGLE_WALLET_ISSUER_ID', ''), ORIGIN, ROOT)
        except google_wallet.GoogleWalletError as exc:
            sys.exit(str(exc))
    with ThreadingHTTPServer((configuracion.BIND, PORT), partial(Handler, directory=ROOT)) as server:
        entry='/' if SHOP else '/pedido.html'
        print(f'Santevani · {ORIGIN}{entry} · {ORIGIN}/panel.html', flush=True)
        server.serve_forever()
