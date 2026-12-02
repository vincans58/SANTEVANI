"""Entrada al mostrador en un navegador real: configuración con app autenticadora, sesión, salida y nuevo ingreso.
Uso: python3 pruebas/prueba_navegador_acceso.py   (requiere playwright)
"""
import asyncio, base64, os, secrets, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); import acceso_mostrador
PORT, HOST, OWNER, PATH = 8794, 'aurum.test', secrets.token_urlsafe(32), '/mostrador-prueba7k'

async def main():
    env = {k: v for k, v in os.environ.items() if not k.startswith('AURUM_')}
    server = subprocess.Popen([sys.executable, 'servidor.py', tempfile.mkdtemp(), str(PORT)], cwd=ROOT, env={**env,
        'AURUM_MODO': 'produccion', 'AURUM_PUBLIC_URL': f'https://{HOST}', 'AURUM_OWNER_KEY': OWNER, 'AURUM_RUTA_MOSTRADOR': PATH,
        'AURUM_STRIPE_SECRET_KEY': 'sk_test_x', 'AURUM_STRIPE_WEBHOOK_SECRET': 'whsec_x'})
    time.sleep(1.5); fails = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(); ctx = await browser.new_context(viewport={'width': 1100, 'height': 900}); ctx.set_default_timeout(10000)
            async def local(route):
                r = route.request
                await route.fulfill(response=await route.fetch(url=r.url.replace(f'https://{HOST}', f'http://127.0.0.1:{PORT}'), headers={**r.headers, 'host': HOST}))
            await ctx.route(f'https://{HOST}/**', local)
            page = await ctx.new_page(); errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
            await page.goto(f'https://{HOST}{PATH}', wait_until='load'); await page.wait_for_timeout(1200)
            if not await page.is_visible('#access-setup'): fails.append('no aparece la configuración inicial')
            await page.fill('#setup-key', OWNER); await page.click('#setup-start'); await page.wait_for_timeout(1200)
            await page.screenshot(path=str(ROOT / 'pruebas' / 'ultima_configuracion.png'), full_page=True)
            text = (await page.text_content('#setup-secret')).replace(' ', '')
            secret = base64.b32decode(text + '=' * (-len(text) % 8))
            await page.fill('#setup-password', 'ritual-secreto-2026'); await page.fill('#setup-password2', 'ritual-secreto-2026')
            await page.fill('#setup-code', acceso_mostrador.totp(secret, int(time.time() // 30)))
            await page.click('#access-setup button[type=submit]'); await page.wait_for_load_state('load'); await page.wait_for_timeout(1800)
            if not await page.is_visible('#owner-logout'): fails.append('tras configurar no se abre el mostrador')
            await page.click('#devices-panel summary'); await page.wait_for_timeout(800)
            if 'este dispositivo' not in (await page.text_content('#devices-list')): fails.append('no lista este dispositivo')
            await page.screenshot(path=str(ROOT / 'pruebas' / 'ultima_dispositivos.png'), full_page=True)
            await page.click('#owner-logout'); await page.wait_for_load_state('load'); await page.wait_for_timeout(1500)
            if not await page.is_visible('#access-login'): fails.append('tras salir no aparece el inicio de sesión')
            await page.fill('#access-password', 'ritual-secreto-2026'); await page.fill('#access-code', '000000')
            await page.click('#access-login button[type=submit]'); await page.wait_for_timeout(900)
            if 'incorrectos' not in await page.text_content('#access-status'): fails.append('no avisa del código incorrecto')
            await page.screenshot(path=str(ROOT / 'pruebas' / 'ultima_entrada.png'))
            await page.fill('#access-code', acceso_mostrador.totp(secret, int(time.time() // 30) + 1))
            await page.click('#access-login button[type=submit]'); await page.wait_for_load_state('load'); await page.wait_for_timeout(1800)
            if not await page.is_visible('#owner-logout'): fails.append('el inicio de sesión correcto no abre el mostrador')
            if errors: fails.append('errores JS: ' + '; '.join(errors))
            await browser.close()
    finally:
        server.terminate()
    print('\n'.join('FALLA ' + f for f in fails) or 'Todo correcto: configuración, sesión, dispositivos, salida, rechazo y nuevo ingreso')
    sys.exit(1 if fails else 0)
asyncio.run(main())
