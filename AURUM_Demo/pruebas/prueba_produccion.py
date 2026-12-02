"""Prueba del modo producción sin internet: Square falso, dominio simulado y webhook firmado.

Uso: python3 pruebas/prueba_produccion.py
Sale con código 0 si todo pasa.
"""
import base64, hashlib, hmac, http.client, json, os, secrets, sqlite3, subprocess, sys, tempfile, time, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import acceso_mostrador

ROOT = Path(__file__).resolve().parent.parent
PORT, FAKE = 8791, 12111
HOST = 'aurum.test'
OWNER = secrets.token_urlsafe(32)
WEBHOOK = secrets.token_urlsafe(24)
HOOK_URL = f'https://{HOST}/api/square/webhook'
LOCATION = 'LPRUEBA8XKGY'
FAILS = []


def check(label, condition, detail=''):
    print(('OK   ' if condition else 'FALLA') + ' ' + label + (f' · {detail}' if detail and not condition else ''))
    if not condition:
        FAILS.append(label)


def request(method, path, body=None, cookie=None, host=HOST, origin=f'https://{HOST}', headers=None, raw=None):
    conn = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {'Host': host}
    if origin and method == 'POST' and raw is None:
        h['Origin'] = origin
    if data is not None and raw is None:
        h['Content-Type'] = 'application/json'
    if cookie:
        h['Cookie'] = cookie
    h.update(headers or {})
    conn.request(method, path, body=data, headers=h)
    response = conn.getresponse()
    content = response.read()
    try:
        payload = json.loads(content)
    except ValueError:
        payload = content
    return response.status, payload, response


def signed(event):
    payload = json.dumps(event).encode()
    signature = base64.b64encode(hmac.new(WEBHOOK.encode(), HOOK_URL.encode() + payload, hashlib.sha256).digest()).decode()
    return payload, {'x-square-hmacsha256-signature': signature, 'Content-Type': 'application/json'}


def event(kind, obj_type, obj):
    return {'merchant_id': 'MPRUEBA', 'type': kind, 'event_id': str(uuid.uuid4()), 'created_at': '2026-12-01T00:00:00Z',
            'data': {'type': obj_type, 'id': obj.get('id'), 'object': {obj_type: obj}}}


def fake(method, path, body=None):
    conn = http.client.HTTPConnection('127.0.0.1', FAKE, timeout=10)
    conn.request(method, path, body=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json'})
    return json.loads(conn.getresponse().read())


def pay(order_id, **extra):
    """Simula el cobro en Square y devuelve el pago, como lo mandaría Square en su aviso."""
    return fake('POST', '/__pagar', {'order_id': order_id, **extra})['payment']


def hook(kind, obj_type, obj):
    payload, headers = signed(event(kind, obj_type, obj))
    return request('POST', '/api/square/webhook', raw=payload, headers=headers, origin=None)


def wallet_fixtures(folder):
    """Certificados de prueba (no son de Apple) con la forma que exige el emisor de pases, y una cuenta de servicio falsa de Google."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    folder = Path(folder)
    run = lambda *a: subprocess.run(['openssl', *a], check=True, capture_output=True, cwd=folder)
    run('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', 'wwdr.key', '-out', 'wwdr.pem', '-days', '2',
        '-subj', '/CN=WWDR de prueba')
    run('req', '-newkey', 'rsa:2048', '-nodes', '-keyout', 'pase.key', '-out', 'pase.csr',
        '-subj', '/UID=pass.com.santevani.prueba/CN=Pass Type ID de prueba/OU=ABCDE12345/O=Santevani/C=US')
    run('x509', '-req', '-in', 'pase.csr', '-CA', 'wwdr.pem', '-CAkey', 'wwdr.key', '-CAcreateserial', '-out', 'pase.pem', '-days', '2')
    (folder / 'wallet.json').write_text(json.dumps({'pass_type_identifier': 'pass.com.santevani.prueba', 'team_identifier': 'ABCDE12345',
        'certificate': 'pase.pem', 'private_key': 'pase.key', 'wwdr_certificate': 'wwdr.pem'}))
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    (folder / 'google.json').write_text(json.dumps({'type': 'service_account', 'client_email': 'wallet@santevani-prueba.iam.gserviceaccount.com',
                                                    'private_key': pem}))
    return folder / 'wallet.json', folder / 'google.json', key.public_key()


def jwt_from(url, public_key):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    token = url.rsplit('/', 1)[1]
    header, body, signature = token.split('.')
    pad = lambda x: x + '=' * (-len(x) % 4)
    public_key.verify(base64.urlsafe_b64decode(pad(signature)), f'{header}.{body}'.encode(), padding.PKCS1v15(), hashes.SHA256())
    return json.loads(base64.urlsafe_b64decode(pad(body)))


def order_payload(key, drink='mont', quantity=1):
    return {'clave': key, 'items': [{'id': drink, 'cantidad': quantity}],
            'cliente': {'nombre': 'Ana María', 'telefono': '9095550123', 'avisos_sms': True}, 'recogida': {'tipo': 'pronto'}}


def main():
    env = {k: v for k, v in os.environ.items() if not k.startswith('AURUM_')}
    runtime = tempfile.mkdtemp()
    # 1. Producción sin configuración: debe negarse a arrancar.
    bad = subprocess.run([sys.executable, 'servidor.py', runtime, str(PORT)], cwd=ROOT, capture_output=True, text=True,
                         env={**env, 'AURUM_MODO': 'produccion'}, timeout=20)
    check('Producción sin configuración no arranca', bad.returncode != 0 and 'AURUM_PUBLIC_URL' in bad.stderr, bad.stderr[-200:])

    fake_server = subprocess.Popen([sys.executable, str(ROOT / 'pruebas' / 'square_falso.py'), str(FAKE)])
    wallet_config, google_credentials, google_public = wallet_fixtures(tempfile.mkdtemp())
    server = subprocess.Popen([sys.executable, 'servidor.py', runtime, str(PORT)], cwd=ROOT, env={**env,
        'AURUM_MODO': 'produccion', 'AURUM_PUBLIC_URL': f'https://{HOST}', 'AURUM_OWNER_KEY': OWNER,
        'AURUM_SQUARE_ENV': 'sandbox', 'AURUM_SQUARE_ACCESS_TOKEN': 'EAAAprueba' + secrets.token_hex(16),
        'AURUM_SQUARE_LOCATION_ID': LOCATION, 'AURUM_SQUARE_WEBHOOK_KEY': WEBHOOK,
        'AURUM_SQUARE_API_BASE': f'http://127.0.0.1:{FAKE}', 'AURUM_RUTA_MOSTRADOR': '/mostrador-prueba7k',
        'AURUM_WALLET_CONFIG': str(wallet_config), 'AURUM_GOOGLE_WALLET_CREDENTIALS': str(google_credentials),
        'AURUM_GOOGLE_WALLET_ISSUER_ID': '3388000000022222222'},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(50):
            try:
                request('GET', '/api/modo'); break
            except OSError:
                time.sleep(0.2)
        status, mode, response = request('GET', '/api/modo')
        check('Modo producción con pago real', mode.get('pago') == 'square' and mode.get('propietario') is True)
        check('HSTS y protección contra incrustación', response.getheader('Strict-Transport-Security') and response.getheader('X-Frame-Options') == 'DENY')
        check('Otro dominio es rechazado', request('GET', '/api/modo', host='evil.test')[0] == 403)
        check('POST sin el origen del dominio es rechazado', request('POST', '/api/experiencia/estado', {'clave': str(uuid.uuid4())}, origin='https://evil.test')[0] == 403)

        # --- Solicitar acceso: número de miembro y pase al momento ---
        import io, zipfile
        join = lambda clave, nombre, email: request('POST', '/api/interes/registrar', {'clave': clave, 'tipo': 'club', 'nombre': nombre, 'email': email})
        first_key = str(uuid.uuid4())
        status, joined, _ = join(first_key, 'Ana María', 'ana@example.com')
        member = joined.get('miembro') or {}
        passes = joined.get('pase') or {}
        check('Solicitar acceso entrega número de miembro', status == 201 and member.get('numero') == 'CA-LAX-0001', str(joined)[:200])
        check('Y los dos pases: Apple y Google', str(passes.get('apple', '')).startswith('/api/pase/miembro/') and
              str(passes.get('google', '')).startswith('https://pay.google.com/gp/v/save/'))
        check('La respuesta no expone el email', 'ana@example.com' not in json.dumps(joined))
        status, package, response = request('GET', passes.get('apple', '/x'))
        files = zipfile.ZipFile(io.BytesIO(package)) if status == 200 else None
        check('El pase de Apple se descarga como .pkpass', status == 200 and response.getheader('Content-Type') == 'application/vnd.apple.pkpass')
        if files:
            info = json.loads(files.read('pass.json'))
            manifest = json.loads(files.read('manifest.json'))
            hashes_ok = all(hashlib.sha1(files.read(name)).hexdigest() == digest for name, digest in manifest.items())
            check('El pase lleva nombre, número y QR del miembro', info['generic']['primaryFields'][0]['value'] == 'Ana María'
                  and info['generic']['secondaryFields'][0]['value'] == 'CA-LAX-0001' and info['barcodes'][0]['altText'] == 'CA-LAX-0001'
                  and info['serialNumber'].startswith('miembro-'))
            check('El manifiesto coincide con cada archivo del pase', hashes_ok and {'icon.png', 'logo.png', 'pass.json'} <= set(manifest))
            sigdir = tempfile.mkdtemp()
            Path(sigdir, 'manifest.json').write_bytes(files.read('manifest.json')); Path(sigdir, 'signature').write_bytes(files.read('signature'))
            verified = subprocess.run(['openssl', 'smime', '-verify', '-binary', '-noverify', '-inform', 'DER', '-in', 'signature',
                                       '-content', 'manifest.json', '-out', '/dev/null'], cwd=sigdir, capture_output=True)
            check('La firma del pase corresponde al manifiesto', verified.returncode == 0, verified.stderr.decode()[-200:])
        claims = jwt_from(passes['google'], google_public) if passes.get('google') else {}
        card = (claims.get('payload') or {}).get('genericObjects', [{}])[0]
        check('El enlace de Google está firmado y lleva el número', claims.get('typ') == 'savetowallet' and claims.get('origins') == [f'https://{HOST}']
              and any(m.get('body') == 'CA-LAX-0001' for m in card.get('textModulesData', [])) and card.get('header', {}).get('defaultValue', {}).get('value') == 'Ana María')
        again = join(first_key, 'Ana María', 'ana@example.com')[1]
        check('Repetir la misma solicitud no crea otro miembro', (again.get('miembro') or {}).get('numero') == 'CA-LAX-0001')
        other = join(str(uuid.uuid4()), 'Otra Persona', 'ana@example.com')[1]
        check('Un email ya registrado no revela el pase de otra persona', 'miembro' not in other and 'pase' not in other)
        second = join(str(uuid.uuid4()), 'Luis', 'luis@example.com')[1]
        check('El siguiente miembro recibe el siguiente número', (second.get('miembro') or {}).get('numero') == 'CA-LAX-0002')
        check('Un token inventado no descarga ningún pase', request('GET', '/api/pase/miembro/' + 'A' * 32 + '.pkpass')[0] == 404)
        check('El modo avisa qué Wallets están activos', request('GET', '/api/modo')[1].get('wallet') == {'apple': True, 'google': True})

        key = str(uuid.uuid4())
        status, created, _ = request('POST', '/api/experiencia/registrar', order_payload(key))
        check('El pedido crea una página de pago de Square', status == 201 and str(created.get('pago_url', '')).startswith('https://sandbox.square.link/'), str(created))
        check('El pedido queda pendiente de pago', created.get('pedido', {}).get('payment_state') == 'pendiente')
        again = request('POST', '/api/experiencia/registrar', order_payload(key))[1]
        count = fake('GET', '/__estado')['enlaces']
        check('Reintentar no crea otro cobro', again.get('pago_url') == created.get('pago_url') and count == 1, f'enlaces={count}')

        # --- Acceso al mostrador: contraseña + app autenticadora ---
        check('El mostrador exige iniciar sesión', request('GET', '/api/pedidos')[0] == 401)
        check('La dirección conocida del mostrador no responde', request('GET', '/panel.html')[0] == 404)
        check('El mostrador responde en su ruta privada', request('GET', '/mostrador-prueba7k')[0] == 200)
        check('El enlace secreto antiguo ya no abre sesión', request('POST', '/api/propietario/abrir', {'clave': OWNER})[0] == 404)
        check('Al inicio el acceso no está configurado', request('GET', '/api/mostrador/estado')[1]['configurado'] is False)
        check('Configurar exige la clave inicial', request('POST', '/api/mostrador/preparar', {'clave_inicial': 'otra'}, headers={'X-Forwarded-For': '10.0.0.9'})[0] == 401)
        setup = request('POST', '/api/mostrador/preparar', {'clave_inicial': OWNER})[1]
        secret = base64.b32decode(setup['secreto'].replace(' ', '') + '=' * (-len(setup['secreto'].replace(' ', '')) % 8))
        code = lambda offset=0: acceso_mostrador.totp(secret, int(time.time() // 30) + offset)
        check('La configuración entrega QR para la app', setup['qr'].startswith('data:image/png;base64,') and setup['enlace'].startswith('otpauth://totp/'))
        check('Contraseña corta rechazada', request('POST', '/api/mostrador/configurar', {'clave_inicial': OWNER, 'contrasena': 'corta', 'codigo': code(), 'dispositivo': 'iPad'})[0] == 400)
        check('Código equivocado rechazado', request('POST', '/api/mostrador/configurar', {'clave_inicial': OWNER, 'contrasena': 'ritual-secreto-2026', 'codigo': '000000' if code() != '000000' else '111111', 'dispositivo': 'iPad'}, headers={'X-Forwarded-For': '10.0.0.9'})[0] == 401)
        used = code()
        status, _, opened = request('POST', '/api/mostrador/configurar', {'clave_inicial': OWNER, 'contrasena': 'ritual-secreto-2026', 'codigo': used, 'dispositivo': 'iPad del mostrador'})
        set_cookie = opened.getheader('Set-Cookie', '')
        cookie = set_cookie.split(';')[0]
        check('Configuración correcta abre sesión', status == 200)
        check('Cookie del mostrador segura (__Host-, Secure, HttpOnly, SameSite)', set_cookie.startswith('__Host-aurum_mostrador=') and all(x in set_cookie for x in ('Secure', 'HttpOnly', 'SameSite=Strict', 'Path=/')))
        check('No se puede volver a configurar', request('POST', '/api/mostrador/preparar', {'clave_inicial': OWNER})[0] == 409)
        check('Con sesión, el mostrador responde', request('GET', '/api/pedidos', cookie=cookie)[0] == 200)
        check('Un código ya usado no sirve otra vez', request('POST', '/api/mostrador/entrar', {'contrasena': 'ritual-secreto-2026', 'codigo': used, 'dispositivo': 'Teléfono'}, headers={'X-Forwarded-For': '10.0.0.7'})[0] == 401)
        # El siguiente intervalo siempre es posterior al ya usado, aunque el reloj avance durante la prueba.
        status, _, second_login = request('POST', '/api/mostrador/entrar', {'contrasena': 'ritual-secreto-2026', 'codigo': code(1), 'dispositivo': 'Teléfono'}, headers={'X-Forwarded-For': '10.0.0.7'})
        phone = second_login.getheader('Set-Cookie', '').split(';')[0]
        check('Segundo dispositivo entra con un código nuevo', status == 200)
        wrong = [request('POST', '/api/mostrador/entrar', {'contrasena': 'adivinanza-1234', 'codigo': '123456'}, headers={'X-Forwarded-For': '203.0.113.5'})[0] for _ in range(6)]
        check('Tras 5 intentos fallidos se bloquea esa dirección', wrong[:5] == [401] * 5 and wrong[5] == 429, str(wrong))
        devices = request('GET', '/api/mostrador/dispositivos', cookie=cookie)[1]
        check('La lista muestra los dos dispositivos', len(devices['dispositivos']) == 2 and any(d['este'] for d in devices['dispositivos']))
        check('El registro anota accesos e intentos fallidos', any(e['evento'] == 'intento fallido' for e in devices['registro']) and any(e['evento'] == 'inicio de sesión' for e in devices['registro']))
        phone_id = next(d['id'] for d in devices['dispositivos'] if d['nombre'] == 'Teléfono')
        request('POST', '/api/mostrador/revocar', {'id': phone_id}, cookie=cookie)
        check('Un dispositivo revocado pierde el acceso', request('GET', '/api/pedidos', cookie=phone)[0] == 401 and request('GET', '/api/pedidos', cookie=cookie)[0] == 200)
        check('Los datos del mostrador exigen sesión', request('GET', '/api/mostrador/dispositivos')[0] == 401)
        listed = request('GET', '/api/pedidos', cookie=cookie)[1]
        check('Un pedido sin pagar no aparece en el mostrador', isinstance(listed, list) and not listed, str(listed)[:120])
        token = created['pedido'] and None
        status_qr = request('GET', '/api/qr/' + 'x' * 24 + '.png')[0]
        check('Sin pago no hay QR', status_qr == 404)

        payload, headers = signed(event('payment.updated', 'payment', {'id': 'x'}))
        check('Webhook con firma falsa es rechazado', request('POST', '/api/square/webhook', raw=payload,
              headers={**headers, 'x-square-hmacsha256-signature': base64.b64encode(b'falsa').decode()}, origin=None)[0] == 400)

        db = sqlite3.connect(Path(runtime) / 'pedidos.sqlite3')
        order_id = db.execute('SELECT pago_orden FROM orders WHERE request_id = ?', (key,)).fetchone()[0]
        wrong = pay(order_id, amount=1)
        hook('payment.updated', 'payment', wrong)
        state = request('POST', '/api/experiencia/estado', {'clave': key})[1]['pedido']['payment_state']
        check('Un importe distinto no acredita el pago', state == 'pendiente', state)
        other_place = pay(order_id, location_id='OTRAUBICACION')
        hook('payment.updated', 'payment', other_place)
        state = request('POST', '/api/experiencia/estado', {'clave': key})[1]['pedido']['payment_state']
        check('Un cobro de otra ubicación no acredita el pago', state == 'pendiente', state)

        right = pay(order_id)
        right_event = event('payment.updated', 'payment', right)
        payload, headers = signed(right_event)
        status = request('POST', '/api/square/webhook', raw=payload, headers=headers, origin=None)[0]
        result = request('POST', '/api/experiencia/estado', {'clave': key})[1]
        check('El aviso correcto de Square confirma el pago', status == 200 and result['pedido']['payment_state'] == 'pagado' and result['pedido']['paid_at'])
        check('Con pago confirmado hay QR', request('GET', result['qr'])[0] == 200)
        listed = request('GET', '/api/pedidos', cookie=cookie)[1]
        check('Con pago confirmado llega al mostrador', len(listed) == 1 and listed[0]['customer_name'] == 'Ana María')
        check('Los datos de Square no salen al navegador', not any(k in result['pedido'] for k in ('pago_url', 'pago_orden', 'pago_id'))
              and not any(k in listed[0] for k in ('pago_url', 'pago_orden', 'pago_id')))
        repeated = request('POST', '/api/square/webhook', raw=payload, headers=headers, origin=None)[1]
        check('Un aviso repetido se reconoce y no cambia nada', repeated.get('repetido') is True and
              request('POST', '/api/experiencia/estado', {'clave': key})[1]['pedido']['paid_at'] == result['pedido']['paid_at'])

        # Si el aviso de Square tarda o se pierde, el servidor consulta a Square al revisar el estado.
        key_late = str(uuid.uuid4())
        request('POST', '/api/experiencia/registrar', order_payload(key_late, 'saffron'))
        late_order = db.execute('SELECT pago_orden FROM orders WHERE request_id = ?', (key_late,)).fetchone()[0]
        pay(late_order)
        late = request('POST', '/api/experiencia/estado', {'clave': key_late})[1]['pedido']['payment_state']
        check('Sin aviso, el servidor confirma el pago consultando a Square', late == 'pagado', late)

        key2 = str(uuid.uuid4())
        request('POST', '/api/experiencia/registrar', order_payload(key2, 'saffron'))
        with db:
            db.execute('UPDATE orders SET created_at = created_at - 40 * 60000 WHERE request_id = ?', (key2,))
        status, body, _ = request('POST', '/api/experiencia/registrar', order_payload(key2, 'saffron'))
        check('Una reserva de pago vencida pide confirmar de nuevo y anula la página de pago',
              status == 409 and body.get('pago_vencido') is True and fake('GET', '/__estado')['anulados'] == 1, f'{status} {body}')

        # Reembolso total hecho desde el panel de Square: bloquea la entrega.
        conn_fake = http.client.HTTPConnection('127.0.0.1', FAKE, timeout=10)
        conn_fake.request('POST', '/v2/refunds', body=json.dumps({'idempotency_key': 'panel-' + secrets.token_hex(8), 'payment_id': right['id'],
                          'amount_money': {'amount': 550, 'currency': 'USD'}}).encode(),
                          headers={'Authorization': 'Bearer x', 'Square-Version': '2026-08-19', 'Content-Type': 'application/json'})
        panel_refund = json.loads(conn_fake.getresponse().read())['refund']
        hook('refund.updated', 'refund', panel_refund)
        refunded = request('POST', '/api/experiencia/estado', {'clave': key})[1]['pedido']
        check('Un reembolso total bloquea la entrega', refunded['payment_state'] == 'reembolsado' and refunded['refund_blocks_pickup'] == 1)
        check('El pedido viejo de una bebida no existe en producción', request('POST', '/api/registrar', {'clave': str(uuid.uuid4())})[0] == 404)
        check('La ruta de Stripe ya no existe en producción', request('POST', '/api/stripe/webhook', raw=b'{}', origin=None,
              headers={'Content-Type': 'application/json'})[0] in (403, 404))
        # --- Cancelación y reembolso por bebida con Square (falso) ---
        def paid_order(drinks):
            new_key = str(uuid.uuid4())
            payload = order_payload(new_key); payload['items'] = drinks
            request('POST', '/api/experiencia/registrar', payload)
            square_order = db.execute('SELECT pago_orden FROM orders WHERE request_id = ?', (new_key,)).fetchone()[0]
            hook('payment.updated', 'payment', pay(square_order))
            return new_key
        def fake_refunds():
            return fake('GET', '/__estado')
        key3 = paid_order([{'id': 'americano', 'cantidad': 1}])
        before = fake_refunds()
        status, cancelled, _ = request('POST', '/api/experiencia/cancelar', {'clave': key3})
        after = fake_refunds()
        check('Cancelar a tiempo reembolsa el total en Square', status == 200 and cancelled['pedido']['estado'] == 'Cancelado'
              and after['reembolsado'] - before['reembolsado'] == 375 and cancelled['pedido']['payment_state'] == 'reembolsado', str(cancelled)[:160])
        check('No se cancela dos veces', request('POST', '/api/experiencia/cancelar', {'clave': key3})[0] == 409)
        key4 = paid_order([{'id': 'mont', 'cantidad': 2}, {'id': 'latte-16', 'cantidad': 1}])
        state4 = request('POST', '/api/experiencia/estado', {'clave': key4})[1]
        order4 = next(o for o in request('GET', '/api/pedidos', cookie=cookie)[1] if o['customer_name'] and o['referencia'] == state4['pedido']['referencia'])
        request('POST', '/api/preparar', {'id': order4['id']}, cookie=cookie)
        check('Durante la preparación ya no se cancela', request('POST', '/api/experiencia/cancelar', {'clave': key4})[0] == 409)
        request('POST', '/api/listo', {'id': order4['id']}, cookie=cookie)
        token4 = state4['qr'].split('/')[-1][:-4]
        request('POST', '/api/entrega-directa', {'token': token4}, cookie=cookie)
        before = fake_refunds()
        r1 = request('POST', '/api/reembolsar', {'id': order4['id'], 'linea': 0}, cookie=cookie)
        r2 = request('POST', '/api/reembolsar', {'id': order4['id'], 'linea': 0}, cookie=cookie)
        r3 = request('POST', '/api/reembolsar', {'id': order4['id'], 'linea': 0}, cookie=cookie)
        after = fake_refunds()
        check('Reembolso por bebida: una unidad a la vez y nunca más de las pedidas', (r1[0], r2[0], r3[0]) == (200, 200, 409)
              and after['reembolsado'] - before['reembolsado'] == 1100, f'{r1[0]} {r2[0]} {r3[0]} {r1[1]}')
        check('Reembolsar exige sesión del mostrador', request('POST', '/api/reembolsar', {'id': order4['id'], 'linea': 1})[0] == 401)
        # --- Protección contra abuso ---
        def new_order(address, qty=1, pickup=None):
            payload = order_payload(str(uuid.uuid4()), 'einsp', qty)
            if pickup: payload['recogida'] = pickup
            return request('POST', '/api/experiencia/registrar', payload, headers={'X-Forwarded-For': address})
        firsts = [new_order('198.51.100.7')[0] for _ in range(2)]
        status, body, third = new_order('198.51.100.7')
        check('Más de 2 pagos abiertos por dirección se rechazan', firsts == [201, 201] and status == 429 and third.getheader('Retry-After'), f'{firsts} {status}')
        check('Otra dirección sí puede pedir', new_order('198.51.100.8')[0] == 201)
        slot = request('GET', '/api/experiencia/horarios?cantidad=1')[1]['franjas'][5]['inicio']
        for address in ('192.0.2.1', '192.0.2.2', '192.0.2.3'):
            new_order(address, 2, {'tipo': 'hora', 'inicio': slot})
        slots = {x['inicio']: x for x in request('GET', '/api/experiencia/horarios?cantidad=4')[1]['franjas']}
        check('Pedidos sin pagar no pueden llenar una franja (solo retienen la mitad)', slots[slot]['disponible'] is True)
        club = lambda email, address, trap='': request('POST', '/api/interes/registrar', {'clave': str(uuid.uuid4()), 'tipo': 'club', 'nombre': 'Prueba Bot',
                                                         'email': email, 'sitio_web': trap}, headers={'X-Forwarded-For': address})
        results = [club(f'persona{i}@example.com', '203.0.113.40')[0] for i in range(6)]
        check('Más de 5 registros por hora desde una dirección se rechazan', results[:5] == [201] * 5 and results[5] == 429, str(results))
        check('Un email repetido no revela que ya está registrado', club('persona0@example.com', '203.0.113.41')[0] == 201)
        before = len(request('GET', '/api/interes', cookie=cookie)[1])
        trapped = club('robot@example.com', '203.0.113.42', 'https://spam.example')
        after = len(request('GET', '/api/interes', cookie=cookie)[1])
        check('La trampa para robots finge éxito y no guarda nada', trapped[0] == 201 and after == before, f'{before}->{after}')
        hits = [request('POST', '/api/experiencia/llegue', {'clave': key}, headers={'X-Forwarded-For': '203.0.113.60'})[0] for _ in range(31)]
        check('Acciones del cliente con límite holgado (31.ª rechazada)', hits[-1] == 429 and 429 not in hits[:30], str(hits[-3:]))
        revoked = request('POST', '/api/mostrador/revocar', {'todos': True}, cookie=cookie)
        after_all = request('GET', '/api/pedidos', cookie=cookie)
        check('Cerrar sesión en todos deja fuera incluso a este dispositivo', after_all[0] == 401, f'revocar={revoked[0]} {revoked[1]} · después={after_all[0]}')
    finally:
        server.terminate(); fake_server.terminate()
        server.wait(5); fake_server.wait(5)
    print(f'\n{len(FAILS)} fallas' if FAILS else '\nTodo correcto')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
