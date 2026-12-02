"""Pago real del pedido con Square (Checkout API: página de pago alojada por Square).

El pedido existe antes del pago, pero no llega al mostrador, no tiene QR válido y no recibe
sello hasta que el aviso firmado de Square (webhook) confirma el cobro, o hasta que el
servidor lo comprueba consultando a Square. El navegador nunca decide si un pedido está pagado.

Solo usa la librería estándar de Python: no agrega dependencias.
"""
import base64
import hashlib
import hmac
import json
import sys
import urllib.error
import urllib.request

VERSION = '2026-08-19'           # versión de la API de Square con la que se probó
HOSTS = {'sandbox': 'https://connect.squareupsandbox.com', 'production': 'https://connect.squareup.com'}
HOLD_MINUTES = 35                # la franja queda reservada mientras se paga; después el enlace se anula
CURRENCY = 'USD'


class PaymentError(Exception):
    def __init__(self, message, code=''):
        super().__init__(message)
        self.code = code  # código de Square (p. ej. UNAUTHORIZED), sin datos sensibles


class Square:
    def __init__(self, token, location, environment, api_base=None):
        self.token, self.location, self.environment = token, location, environment
        self.base = (api_base or HOSTS[environment]).rstrip('/')

    def call(self, method, path, body=None, timeout=15):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method, headers={
            'Authorization': f'Bearer {self.token}', 'Square-Version': VERSION,
            'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                errors = json.loads(raw).get('errors') or []
            except ValueError:
                errors = []
            codes = ','.join(e.get('code', '?') for e in errors) or str(exc.code)
            detail = '; '.join(f"{e.get('code', '?')} {e.get('field', '')} {e.get('detail', '')}".strip() for e in errors)[:400]
            print(f'Square {method} {path.split("?")[0]} → {exc.code}: {detail or codes}', file=sys.stderr, flush=True)
            raise PaymentError(f'Square respondió {exc.code} ({codes}).', f'{exc.code} {codes}') from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f'Square {method} {path.split("?")[0]} → sin conexión: {exc}', file=sys.stderr, flush=True)
            raise PaymentError('No pudimos comunicarnos con Square.', 'sin conexión') from exc
        return json.loads(raw) if raw else {}


def client(token, location, environment, api_base=None):
    return Square(token, location, environment, api_base)


def idempotency(*parts):
    """Clave estable y corta (Square limita algunas a 45 caracteres): el mismo intento da la misma clave."""
    return hashlib.sha256('|'.join(str(p) for p in parts).encode()).hexdigest()[:40]


def create_link(api, order_key, items, public_url):
    """Crea la orden en Square y su página de pago. Devuelve (id del enlace, id de la orden, URL).

    Misma clave de idempotencia para el mismo pedido: reintentar no crea otra orden ni otro cobro.
    """
    body = {
        'idempotency_key': idempotency('santevani-pedido', order_key),
        'order': {
            'location_id': api.location,
            'reference_id': order_key,
            'line_items': [{
                'name': item['nombre'][:255],
                'quantity': str(item['cantidad']),
                'base_price_money': {'amount': item['precio'], 'currency': CURRENCY},
            } for item in items],
            'metadata': {'pedido': order_key},
        },
        'checkout_options': {
            'redirect_url': f'{public_url}/experiencia.html#pedido={order_key}',
            'ask_for_shipping_address': False,
            'allow_tipping': False,
        },
    }
    try:
        link = api.call('POST', '/v2/online-checkout/payment-links', body)['payment_link']
        return link['id'], link['order_id'], link['url']
    except (PaymentError, KeyError, TypeError) as exc:
        code = getattr(exc, 'code', '') or f'respuesta inesperada ({type(exc).__name__})'
        print(f'Square: no se creó el enlace de pago: {code}', file=sys.stderr, flush=True)
        raise PaymentError('No pudimos abrir el pago. Vuelve a intentar en un momento.', code) from exc


def delete_link(api, link_id):
    """Anula la página de pago de un pedido vencido. Si ya no existe, no pasa nada."""
    if not link_id:
        return
    try:
        api.call('DELETE', f'/v2/online-checkout/payment-links/{link_id}')
    except PaymentError:
        pass


def signature_for(payload, key, notification_url):
    digest = hmac.new(key.encode(), notification_url.encode() + payload, hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def parse_event(payload, signature, key, notification_url):
    """Verifica la firma de Square (HMAC-SHA256 de URL + cuerpo sin modificar). ValueError si no es auténtica."""
    if not signature or not key or not hmac.compare_digest(signature_for(payload, key, notification_url), signature):
        raise ValueError('Firma de Square inválida.')
    try:
        event = json.loads(payload)
    except ValueError as exc:
        raise ValueError('Evento inválido.') from exc
    if not isinstance(event, dict) or not event.get('event_id') or not event.get('type'):
        raise ValueError('Evento inválido.')
    return event


def payment(api, payment_id):
    return api.call('GET', f'/v2/payments/{payment_id}')['payment']


def order(api, order_id):
    return api.call('GET', f'/v2/orders/{order_id}')['order']


def credits(found, expected_order, total, location):
    """True si un pago de Square corresponde exactamente a este pedido y ya se cobró."""
    money = found.get('amount_money') or {}
    return (found.get('status') == 'COMPLETED' and found.get('order_id') == expected_order
            and found.get('location_id') == location
            and money.get('amount') == total and money.get('currency') == CURRENCY)


def paid_payment_for(api, order_id, total):
    """Consulta a Square si la orden ya se pagó (por si el aviso tarda o se pierde). Devuelve el pago o None."""
    try:
        found = order(api, order_id)
        for tender in found.get('tenders') or []:
            candidate = tender.get('payment_id') or tender.get('id')
            if candidate:
                checked = payment(api, candidate)
                if credits(checked, order_id, total, api.location):
                    return checked
    except (PaymentError, KeyError, TypeError):
        return None
    return None


def refunded_in_full(api, payment_id):
    """True si Square ya devolvió todo el cobro (por ejemplo, un reembolso hecho desde el panel de Square)."""
    found = payment(api, payment_id)
    paid_amount = (found.get('amount_money') or {}).get('amount') or 0
    refunded = (found.get('refunded_money') or {}).get('amount') or 0
    return paid_amount > 0 and refunded >= paid_amount


def refund(api, payment_id, amount, key):
    """Reembolso (total o parcial) del cobro de un pedido. La clave evita reembolsar dos veces."""
    if not payment_id:
        raise PaymentError('El pago de este pedido todavía no está confirmado por Square.')
    body = {'idempotency_key': idempotency('santevani-reembolso', key), 'payment_id': payment_id,
            'amount_money': {'amount': amount, 'currency': CURRENCY}, 'reason': 'Santevani'}
    try:
        return api.call('POST', '/v2/refunds', body)['refund']['id']
    except (PaymentError, KeyError, TypeError) as exc:
        raise PaymentError('Square no pudo hacer el reembolso. Inténtalo de nuevo o hazlo desde el panel de Square.') from exc
