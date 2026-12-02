"""Servidor falso de la API de Stripe para pruebas locales. Nunca contacta a Stripe.

Responde a POST /v1/checkout/sessions como lo haría Stripe en modo de prueba, respeta la
cabecera Idempotency-Key y cuenta cuántas sesiones distintas se crearon.
"""
import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

SESSIONS, BY_KEY, REFUNDS = {}, {}, {}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/__sesiones':
            return self.send(200, {'creadas': len(SESSIONS), 'reembolsos': len(REFUNDS),
                                   'reembolsado': sum(r['amount'] for r in REFUNDS.values())})
        self.send(404, {'error': {'message': 'not found'}})

    def do_POST(self):
        if self.path == '/v1/refunds':
            form = parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
            key = self.headers.get('Idempotency-Key')
            if key not in REFUNDS:
                REFUNDS[key] = {'id': 're_test_' + secrets.token_hex(8), 'object': 'refund', 'status': 'succeeded',
                                'amount': int(form['amount'][0]), 'payment_intent': form['payment_intent'][0]}
            return self.send(200, REFUNDS[key])
        if self.path != '/v1/checkout/sessions':
            return self.send(404, {'error': {'message': 'not found'}})
        form = parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
        key = self.headers.get('Idempotency-Key')
        if key in BY_KEY:
            return self.send(200, SESSIONS[BY_KEY[key]])
        total, index = 0, 0
        while f'line_items[{index}][quantity]' in form:
            total += int(form[f'line_items[{index}][price_data][unit_amount]'][0]) * int(form[f'line_items[{index}][quantity]'][0])
            index += 1
        session_id = 'cs_test_' + secrets.token_hex(12)
        SESSIONS[session_id] = {'id': session_id, 'object': 'checkout.session', 'url': f'https://checkout.stripe.com/c/pay/{session_id}',
                                'amount_total': total, 'currency': 'usd', 'payment_status': 'unpaid',
                                'client_reference_id': form.get('client_reference_id', [None])[0]}
        BY_KEY[key] = session_id
        self.send(200, SESSIONS[session_id])


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), Fake).serve_forever()
