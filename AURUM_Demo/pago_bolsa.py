"""Pago real de la bolsa con Stripe Checkout, usando la librería oficial.

El pedido existe antes del pago, pero no llega al mostrador, no tiene QR válido y no
recibe sello hasta que el webhook firmado por Stripe confirma el cobro.
"""
import time

import stripe

SESSION_MINUTES = 31          # Stripe exige al menos 30 minutos de vigencia
HOLD_MINUTES = 35             # la franja queda reservada mientras se paga


class PaymentError(Exception):
    pass


def client(secret_key, api_base=None):
    options = {'base_addresses': {'api': api_base}} if api_base else {}
    return stripe.StripeClient(secret_key, **options)


def create_session(api, order_key, items, public_url, email_hint=None):
    params = {
        'mode': 'payment',
        'line_items': [{
            'price_data': {'currency': 'usd', 'unit_amount': item['precio'], 'product_data': {'name': item['nombre']}},
            'quantity': item['cantidad'],
        } for item in items],
        'client_reference_id': order_key,
        'metadata': {'pedido': order_key},
        'payment_intent_data': {'metadata': {'pedido': order_key}},
        'success_url': f'{public_url}/experiencia.html#pedido={order_key}',
        'cancel_url': f'{public_url}/experiencia.html#cancelado',
        'expires_at': int(time.time()) + SESSION_MINUTES * 60,
    }
    try:
        # Misma clave de idempotencia para el mismo pedido: los reintentos no crean otro cobro.
        session = api.v1.checkout.sessions.create(params, {'idempotency_key': f'aurum-bolsa-{order_key}'})
    except stripe.StripeError as exc:
        raise PaymentError('No pudimos abrir el pago. Vuelve a intentar en un momento.') from exc
    return session.id, session.url


def parse_event(payload, signature, secret):
    """Verifica la firma de Stripe. Lanza ValueError si el evento no es auténtico."""
    try:
        # to_dict(): desde la versión 8 los objetos de Stripe ya no son diccionarios.
        return stripe.Webhook.construct_event(payload, signature, secret).to_dict()
    except (ValueError, stripe.SignatureVerificationError) as exc:
        raise ValueError('Firma de Stripe inválida.') from exc


def refund(api, payment_intent, amount, key):
    """Reembolso (total o parcial) del cobro de un pedido. La clave evita reembolsar dos veces."""
    if not payment_intent:
        raise PaymentError('El pago de este pedido todavía no está confirmado por Stripe.')
    try:
        result = api.v1.refunds.create({'payment_intent': payment_intent, 'amount': amount}, {'idempotency_key': key})
    except stripe.StripeError as exc:
        raise PaymentError('Stripe no pudo hacer el reembolso. Inténtalo de nuevo o hazlo desde el panel de Stripe.') from exc
    return result.id
