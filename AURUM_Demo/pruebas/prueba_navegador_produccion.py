"""Recorrido del cliente en modo producción, en un navegador real (Playwright).

El navegador cree estar en https://aurum.test; las peticiones se desvían al servidor local
y la salida a la página de pago de Square se intercepta: se simula el cobro en el Square falso,
se firma el aviso (webhook) y se vuelve a la página.
Uso: python3 pruebas/prueba_navegador_produccion.py   (requiere playwright)
"""
import asyncio, base64, hashlib, hmac, http.client, json, os, re, secrets, sqlite3, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT, FAKE, HOST = 8792, 12112, 'aurum.test'
WEBHOOK = secrets.token_urlsafe(24)
LOCATION = 'LNAVEGADOR8X'
RUNTIME = tempfile.mkdtemp()
SPANISH = re.compile(r'[¿¡ñáéíóú]|\b(tu|tus|de la|el pedido|para|pedido|bebidas|recoger|pago)\b', re.I)


def webhook(key):
    """Cobra la orden de Square del pedido en el Square falso y manda el aviso firmado al servidor."""
    order_id = sqlite3.connect(Path(RUNTIME) / 'pedidos.sqlite3').execute(
        'SELECT pago_orden FROM orders WHERE request_id = ?', (key,)).fetchone()[0]
    conn = http.client.HTTPConnection('127.0.0.1', FAKE)
    conn.request('POST', '/__pagar', body=json.dumps({'order_id': order_id}).encode(), headers={'Content-Type': 'application/json'})
    payment = json.loads(conn.getresponse().read())['payment']
    event = {'merchant_id': 'M', 'type': 'payment.updated', 'event_id': str(uuid.uuid4()),
             'data': {'type': 'payment', 'id': payment['id'], 'object': {'payment': payment}}}
    payload = json.dumps(event).encode()
    url = f'https://{HOST}/api/square/webhook'
    sig = base64.b64encode(hmac.new(WEBHOOK.encode(), url.encode() + payload, hashlib.sha256).digest()).decode()
    conn = http.client.HTTPConnection('127.0.0.1', PORT)
    conn.request('POST', '/api/square/webhook', body=payload, headers={'Host': HOST, 'Content-Type': 'application/json',
                                                                       'x-square-hmacsha256-signature': sig})
    return conn.getresponse().status


async def main():
    env = {k: v for k, v in os.environ.items() if not k.startswith('AURUM_')}
    fake = subprocess.Popen([sys.executable, str(ROOT / 'pruebas' / 'square_falso.py'), str(FAKE)])
    server = subprocess.Popen([sys.executable, 'servidor.py', RUNTIME, str(PORT)], cwd=ROOT, env={**env,
        'AURUM_MODO': 'produccion', 'AURUM_PUBLIC_URL': f'https://{HOST}', 'AURUM_OWNER_KEY': secrets.token_urlsafe(32),
        'AURUM_SQUARE_ENV': 'sandbox', 'AURUM_SQUARE_ACCESS_TOKEN': 'EAAAnavegador' + secrets.token_hex(16),
        'AURUM_SQUARE_LOCATION_ID': LOCATION, 'AURUM_SQUARE_WEBHOOK_KEY': WEBHOOK,
        'AURUM_SQUARE_API_BASE': f'http://127.0.0.1:{FAKE}'})
    time.sleep(1.5)
    fails = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            ctx = await browser.new_context(viewport={'width': 390, 'height': 844}); ctx.set_default_timeout(10000)
            await ctx.add_init_script("try{if(!localStorage.getItem('aurum.language'))localStorage.setItem('aurum.language','es')}catch{}")
            async def local(route):
                request = route.request
                url = request.url.replace(f'https://{HOST}', f'http://127.0.0.1:{PORT}')
                response = await route.fetch(url=url, headers={**request.headers, 'host': HOST})
                await route.fulfill(response=response)
            await ctx.route(f'https://{HOST}/**', local)
            paid = {}
            async def square_checkout(route):
                key = paid['key']
                await asyncio.sleep(0.2)
                paid['status'] = webhook(key)
                # Square redirige al redirect_url; se imita con una página que vuelve al sitio.
                back = f'https://{HOST}/experiencia.html#pedido={key}'
                await route.fulfill(status=200, content_type='text/html', body=f'<script>location.replace({json.dumps(back)})</script>')
            await ctx.route('https://sandbox.square.link/**', square_checkout)
            page = await ctx.new_page(); errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            await page.goto(f'https://{HOST}/#bebidas', wait_until='load'); await page.wait_for_timeout(900)
            hint = await page.locator('.aurum-preview-availability').text_content() if await page.locator('.aurum-preview-availability').count() else ''
            await page.click('[data-id="mont"]'); await page.wait_for_timeout(500); await page.click('#add'); await page.wait_for_timeout(500)
            await page.click('#customer-review'); await page.wait_for_load_state('load'); await page.wait_for_timeout(1200)
            button = await page.locator('#customer-confirm').text_content()
            if 'pago seguro' not in button.lower(): fails.append(f'botón de pago: {button}')
            if await page.locator('text=SIN COBROS').count(): fails.append('quedan avisos de demo en la revisión')
            await page.fill('#customer-name', 'Ana María'); await page.fill('#customer-phone', '9095550123')
            if await page.locator('#customer-sms').is_visible(): fails.append('se ofrece SMS sin proveedor configurado')
            if await page.locator('.customer-how', has_text='SMS').count(): fails.append('los pasos aún mencionan SMS')
            paid['amount'] = 550
            paid['key'] = None
            async def remember(response):
                if response.url.endswith('/api/experiencia/registrar'):
                    paid['key'] = json.loads(response.request.post_data)['clave']
            page.on('response', lambda r: asyncio.ensure_future(remember(r)))
            await page.click('#customer-confirm')
            await page.wait_for_url(re.compile(r'experiencia\.html#pedido='), timeout=15000)
            await page.wait_for_timeout(5500)
            title = await page.locator('#customer-receipt-title').text_content()
            if paid.get('status') != 200: fails.append(f'webhook {paid.get("status")}')
            if 'Ana' not in title: fails.append(f'comprobante: {title}')
            qr = await page.locator('#customer-qr').get_attribute('src')
            if not qr or '/api/qr/' not in qr: fails.append('sin QR tras el pago')
            kind = await page.locator('.receipt-confirmation-kind').text_content()
            if 'CONFIRMADO' not in kind: fails.append(f'tipo de confirmación: {kind}')
            await page.screenshot(path=str(ROOT / 'pruebas' / 'ultima_produccion.png'), full_page=True)
            # Detector de textos sin traducir: la misma página en inglés.
            await page.evaluate("localStorage.setItem('aurum.language','en')"); await page.reload(); await page.wait_for_timeout(2500)
            leftovers = await page.evaluate("""() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
              while (w.nextNode()) { const n = w.currentNode, el = n.parentElement, t = n.nodeValue.trim();
                if (!t || !el || el.closest('[data-no-translate],script,style,[hidden]') || !el.offsetParent) continue; out.push(t); } return out; }""")
            spanish = [t for t in leftovers if SPANISH.search(t) and 'SANTEVANI' not in t and 'Ana' not in t]
            if spanish: fails.append('sin traducir: ' + ' | '.join(spanish[:6]))
            if errors: fails.append('errores JS: ' + '; '.join(errors))
            await browser.close()
    finally:
        server.terminate(); fake.terminate()
    print('\n'.join('FALLA ' + f for f in fails) or 'Todo correcto: pago, regreso, sello, QR y textos en inglés')
    sys.exit(1 if fails else 0)

asyncio.run(main())
