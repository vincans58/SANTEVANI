"""Stripe Checkout adapter for the local Santevani sandbox."""
import hashlib
import hmac
import json
import os
import subprocess
import time
from urllib.parse import urlsplit

PRICES = {'Mont Blanc': 550, 'Espresso': 350, 'Flat White': 500}
CURRENCY = 'usd'
REFUND_EVENTS = {"refund.created", "refund.updated", "refund.failed"}
EVENTS = {
    'checkout.session.completed',
    'checkout.session.async_payment_succeeded',
    'checkout.session.async_payment_failed',
    'checkout.session.expired',
}


class StripeError(Exception):
    pass


def create_session(attempt, origin):
    fields = {
        'mode': 'payment',
        'managed_payments[enabled]': 'false',
        'success_url': origin + '/pedido.html?stripe=regreso',
        'cancel_url': origin + '/pedido.html?stripe=cancelado',
        'metadata[aurum_attempt]': attempt['request_id'],
        'line_items[0][quantity]': attempt['cantidad'],
        'line_items[0][price_data][currency]': CURRENCY,
        'line_items[0][price_data][unit_amount]': attempt['unit_amount'],
        'line_items[0][price_data][product_data][name]': attempt['bebida'],
        'integration_identifier': 'aurum-pilot-hkfvwdms',
    }
    command = [
        os.environ['AURUM_STRIPE_CLI'], 'post', '/v1/checkout/sessions', '--confirm',
        '--stripe-version', '2026-09-30.endive', '--idempotency',
        'aurum-pilot-' + attempt['request_id'],
    ]
    for name, value in fields.items():
        command.extend(('-d', f'{name}={value}'))
    try:
        result = subprocess.run(command, capture_output=True, check=True, timeout=20)
        session = json.loads(result.stdout)
        url = urlsplit(session.get('url') or '')
        if (session.get('livemode') is not False or
                not session.get('id', '').startswith('cs_test_') or
                url.scheme != 'https' or url.netloc != 'checkout.stripe.com'):
            raise StripeError
        return session
    except (ValueError, subprocess.SubprocessError, OSError) as error:
        raise StripeError from error


def verified_event(body, header, secret):
    try:
        fields = [part.split('=', 1) for part in header.split(',')]
        timestamp = next(value for name, value in fields if name == 't')
        if abs(time.time() - int(timestamp)) > 300:
            raise ValueError
        expected = hmac.new(secret.encode(), timestamp.encode() + b'.' + body,
                            hashlib.sha256).hexdigest()
        if not any(hmac.compare_digest(value, expected) for name, value in fields if name == 'v1'):
            raise ValueError
        event = json.loads(body)
        if event.get('livemode') is not False:
            raise ValueError
        return event
    except (ValueError, StopIteration, AttributeError) as error:
        raise StripeError from error


def session_for_payment(payment_intent):
    """Recover the session for payments created before the local mapping existed."""
    try:
        result = subprocess.run(
            [os.environ['AURUM_STRIPE_CLI'], 'get', '/v1/checkout/sessions',
             '-d', 'payment_intent=' + payment_intent, '-d', 'limit=2'],
            capture_output=True, check=True, timeout=12)
        sessions = json.loads(result.stdout)['data']
        return next((s['id'] for s in sessions if s.get('livemode') is False and
                     s.get('payment_intent') == payment_intent), None)
    except (ValueError, KeyError, subprocess.SubprocessError, OSError) as error:
        raise StripeError from error
