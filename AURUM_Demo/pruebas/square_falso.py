"""Servidor falso de la API de Square para pruebas locales. Nunca contacta a Square.

Imita lo necesario de Checkout, Orders, Payments y Refunds en modo sandbox: respeta las
claves de idempotencia y permite simular el cobro de una orden con POST /__pagar.
"""
import json
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LINKS, ORDERS, PAYMENTS, REFUNDS = {}, {}, {}, {}
LINK_BY_KEY, REFUND_BY_KEY = {}, {}
DELETED = set()


def new_id(prefix=''):
    return prefix + secrets.token_hex(8).upper()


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

    def body(self):
        length = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(length)) if length else {}

    def authorized(self):
        if not self.headers.get('Authorization', '').startswith('Bearer ') or not self.headers.get('Square-Version'):
            self.send(401, {'errors': [{'code': 'UNAUTHORIZED'}]})
            return False
        return True

    def do_GET(self):
        if self.path == '/__estado':
            return self.send(200, {'enlaces': len(LINKS), 'anulados': len(DELETED), 'reembolsos': len(REFUNDS),
                                   'reembolsado': sum(r['amount_money']['amount'] for r in REFUNDS.values())})
        if not self.authorized():
            return
        kind, _, ident = self.path.strip('/').partition('/')[2].partition('/')
        if kind == 'orders' and ident in ORDERS:
            return self.send(200, {'order': ORDERS[ident]})
        if kind == 'payments' and ident in PAYMENTS:
            return self.send(200, {'payment': PAYMENTS[ident]})
        self.send(404, {'errors': [{'code': 'NOT_FOUND'}]})

    def do_DELETE(self):
        if not self.authorized():
            return
        ident = self.path.rsplit('/', 1)[1]
        if ident not in LINKS:
            return self.send(404, {'errors': [{'code': 'NOT_FOUND'}]})
        DELETED.add(ident)
        self.send(200, {'id': ident})

    def do_POST(self):
        if self.path == '/__pagar':
            data = self.body()
            order = ORDERS[data['order_id']]
            amount = data.get('amount', order['total_money']['amount'])
            payment = {'id': new_id('PAY'), 'status': 'COMPLETED', 'order_id': order['id'],
                       'location_id': data.get('location_id', order['location_id']),
                       'amount_money': {'amount': amount, 'currency': 'USD'}, 'refunded_money': {'amount': 0, 'currency': 'USD'}}
            PAYMENTS[payment['id']] = payment
            order['tenders'].append({'id': new_id('TND'), 'payment_id': payment['id'],
                                     'amount_money': {'amount': amount, 'currency': 'USD'}})
            return self.send(200, {'payment': payment})
        if not self.authorized():
            return
        data = self.body()
        if self.path == '/v2/online-checkout/payment-links':
            key = data['idempotency_key']
            if key in LINK_BY_KEY:
                return self.send(200, {'payment_link': LINKS[LINK_BY_KEY[key]]})
            source = data['order']
            total = sum(int(i['quantity']) * i['base_price_money']['amount'] for i in source['line_items'])
            order = {'id': new_id('ORD'), 'location_id': source['location_id'], 'reference_id': source.get('reference_id'),
                     'line_items': source['line_items'], 'state': 'OPEN', 'tenders': [],
                     'total_money': {'amount': total, 'currency': 'USD'}, 'created_at': time.time()}
            ORDERS[order['id']] = order
            link_id = new_id('LNK')
            LINKS[link_id] = {'id': link_id, 'order_id': order['id'], 'version': 1,
                              'url': f'https://sandbox.square.link/u/{link_id}',
                              'checkout_options': data.get('checkout_options', {})}
            LINK_BY_KEY[key] = link_id
            return self.send(200, {'payment_link': LINKS[link_id]})
        if self.path == '/v2/refunds':
            key = data['idempotency_key']
            if len(key) > 45:
                return self.send(400, {'errors': [{'code': 'VALUE_TOO_LONG', 'field': 'idempotency_key'}]})
            if key not in REFUND_BY_KEY:
                payment = PAYMENTS[data['payment_id']]
                amount = data['amount_money']['amount']
                refund = {'id': new_id('RFD'), 'status': 'COMPLETED', 'payment_id': payment['id'],
                          'amount_money': {'amount': amount, 'currency': 'USD'}}
                payment['refunded_money']['amount'] += amount
                REFUNDS[refund['id']] = refund
                REFUND_BY_KEY[key] = refund['id']
            return self.send(200, {'refund': REFUNDS[REFUND_BY_KEY[key]]})
        self.send(404, {'errors': [{'code': 'NOT_FOUND'}]})


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), Fake).serve_forever()
