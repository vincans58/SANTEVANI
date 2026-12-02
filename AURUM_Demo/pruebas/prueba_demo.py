"""Prueba del modo demo: pedido con cliente, horario, aviso, llegada y opinión.
Uso: python3 pruebas/prueba_demo.py
"""
import http.client, json, os, subprocess, sys, tempfile, time, uuid
from pathlib import Path

ROOT, PORT = Path(__file__).resolve().parent.parent, 8793
FAILS = []
def check(label, ok):
    print(('OK   ' if ok else 'FALLA') + ' ' + label)
    if not ok: FAILS.append(label)
COOKIE = {}
def call(method, path, body=None):
    conn = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
    headers = {'Host': f'127.0.0.1:{PORT}'}
    if body is not None: headers.update({'Content-Type': 'application/json', 'Origin': f'http://127.0.0.1:{PORT}'})
    if COOKIE: headers['Cookie'] = COOKIE['v']
    conn.request(method, path, json.dumps(body).encode() if body is not None else None, headers)
    r = conn.getresponse(); data = r.read()
    if r.getheader('Set-Cookie'): COOKIE['v'] = r.getheader('Set-Cookie').split(';')[0]
    try: return r.status, json.loads(data)
    except ValueError: return r.status, data
def order(key, qty=1, **extra):
    return {'clave': key, 'items': [{'id': 'mont', 'cantidad': qty, 'para': ['', 'Luis'][:qty]}],
            'cliente': {'nombre': 'Ana María', 'telefono': '(909) 555-0123', 'avisos_sms': True}, **extra}

env = {k: v for k, v in os.environ.items() if not k.startswith('AURUM_')}
server = subprocess.Popen([sys.executable, 'servidor.py', tempfile.mkdtemp(), str(PORT)], cwd=ROOT,
                          env={**env, 'AURUM_DEMO_RECORRIDO': '1'}, stdout=subprocess.DEVNULL)
try:
    time.sleep(1.5)
    check('Sin datos del cliente no hay pedido', call('POST', '/api/experiencia/registrar', {'clave': str(uuid.uuid4()), 'items': [{'id': 'mont', 'cantidad': 1}]})[0] == 400)
    bad = order(str(uuid.uuid4())); bad['cliente']['telefono'] = '123'
    check('Teléfono inválido rechazado', call('POST', '/api/experiencia/registrar', bad)[0] == 400)
    key = str(uuid.uuid4())
    status, r = call('POST', '/api/experiencia/registrar', order(key, 2))
    check('Pedido con nombres por bebida', status == 201 and r['pedido']['items'][0]['para'] == ['Ana María', 'Luis'])
    check('Teléfono enmascarado para el cliente', r['pedido']['telefono'] == '•••• 0123')
    check('Reintento conserva el pedido', call('POST', '/api/experiencia/registrar', order(key, 2))[0] == 200)
    slots = call('GET', '/api/experiencia/horarios?cantidad=1')[1]['franjas']
    check('Hay franjas de recogida', len(slots) > 0)
    check('Hora inventada rechazada', call('POST', '/api/experiencia/registrar', order(str(uuid.uuid4()), recogida={'tipo': 'hora', 'inicio': slots[0]['inicio'] + 1}))[0] == 409)
    call('GET', '/panel.html')
    oid = r['pedido']['id']
    check('Aviso antes de Listo rechazado', call('POST', '/api/avisar', {'id': oid})[0] == 409)
    check('Listo', call('POST', '/api/listo', {'id': oid})[0] == 200)
    status, notice = call('POST', '/api/avisar', {'id': oid})
    check('Aviso de un SMS con el primer nombre', status == 200 and notice['segmentos'] == 1 and notice['mensaje_sms'].startswith('SANTEVANI: Ana,'))
    first = call('POST', '/api/experiencia/llegue', {'clave': key})[1]['pedido']['arrived_at']
    time.sleep(1.1)
    check('La hora de llegada no cambia al repetir', call('POST', '/api/experiencia/llegue', {'clave': key})[1]['pedido']['arrived_at'] == first)
    check('No se opina antes de recoger', call('POST', '/api/experiencia/opinion', {'clave': key, 'valor': 'bien'})[0] == 409)
    token = r['qr'].split('/')[-1][:-4]
    check('Entrega por QR', call('POST', '/api/entrega-directa', {'token': token})[0] == 200)
    check('Opinión tras recoger', call('POST', '/api/experiencia/opinion', {'clave': key, 'valor': 'volveria'})[0] == 200)
    check('Resumen de opiniones', call('GET', '/api/opiniones')[1]['resumen'][0]['volveria'] == 1)
    check('QR generado en PNG', call('GET', r['qr'])[1][:8] == b'\x89PNG\r\n\x1a\n')
    k3 = str(uuid.uuid4())
    call('POST', '/api/experiencia/registrar', {'clave': k3, 'items': [{'id': 'chai-coco-16', 'cantidad': 1}], 'cliente': {'nombre': 'Sol', 'telefono': '9095550199', 'avisos_sms': False}})
    status, c = call('POST', '/api/experiencia/cancelar', {'clave': k3})
    check('Cancelar antes de la preparación', status == 200 and c['pedido']['estado'] == 'Cancelado' and c['pedido']['refunded'] == 575)
    status, x = call('POST', '/api/reembolsar', {'id': oid, 'linea': 0})
    check('Reembolso de una bebida entregada', status == 200 and x['pedido']['refunded'] == 550)
finally:
    server.terminate()
print(f'\n{len(FAILS)} fallas' if FAILS else '\nTodo correcto'); sys.exit(1 if FAILS else 0)
