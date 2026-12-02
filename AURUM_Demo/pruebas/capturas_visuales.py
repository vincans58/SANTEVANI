"""Capturas deterministas (animaciones congeladas, video oculto) de 10 estados en teléfono, tableta y computadora.
Uso: con la demo corriendo en el puerto 8773 → python3 pruebas/capturas_visuales.py CARPETA
Luego: python3 pruebas/comparar_capturas.py CARPETA_ANTES CARPETA_DESPUES
Diferencias esperadas sin cambio real: unos pocos píxeles en los relojes de los tickets del mostrador."""
import asyncio, sys, json
from playwright.async_api import async_playwright
B=sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:8773'; OUT=sys.argv[1]
FREEZE="""*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}
video{visibility:hidden!important} html{scroll-behavior:auto!important}"""
async def prep(pg):
    await pg.add_style_tag(content=FREEZE)
    await pg.evaluate("document.querySelectorAll('video').forEach(v=>{try{v.pause()}catch(e){}})")
    await pg.wait_for_timeout(350)
async def shot(pg,name,full=True):
    await prep(pg); await pg.screenshot(path=f'{OUT}/{name}.png',full_page=full)
async def run(b,w,h,tag):
    ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,reduced_motion='reduce'); ctx.set_default_timeout(10000)
    await ctx.add_init_script("""try{localStorage.setItem('aurum.language','es');
      localStorage.setItem('aurum.customer.profile.v1',JSON.stringify({nombre:'Ana María',telefono:'9095550123',avisos_sms:true}));
      localStorage.setItem('aurum.customer.ritual.v1',JSON.stringify({nombre:'Ana María',items:[{id:'mont',nombre:'Mont Blanc',cantidad:2,para:['Ana María','Luis']}]}));}catch{}
      Math.random=()=>0.42;""")
    pg=await ctx.new_page()
    await pg.goto(B+'/',wait_until='load'); await pg.wait_for_timeout(1500)
    await pg.evaluate("scrollTo(0,0)"); await shot(pg,f'{tag}_01_portada')
    await pg.click('[data-id="mont"]'); await pg.wait_for_timeout(700); await shot(pg,f'{tag}_02_detalle',False)
    await pg.click('#add'); await pg.wait_for_timeout(700); await shot(pg,f'{tag}_03_bolsa',False)
    await pg.click('#closebag'); await pg.wait_for_timeout(500)
    await pg.goto(B+'/#club',wait_until='load'); await pg.wait_for_timeout(1200)
    if await pg.locator('#bag.on').count(): await pg.click('#closebag'); await pg.wait_for_timeout(500)
    await pg.locator('#club-open').scroll_into_view_if_needed(); await pg.click('#club-open'); await pg.wait_for_timeout(600); await shot(pg,f'{tag}_04_club',False)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    if await pg.locator('#eventlink').count():
        try:
            await pg.locator('#eventlink').first.click(); await pg.wait_for_timeout(600); await shot(pg,f'{tag}_05_evento',False)
            await pg.keyboard.press('Escape')
        except Exception as e: print('evento', e)
    if await pg.locator('.aurum-menu-trigger').count():
        try:
            await pg.locator('.aurum-menu-trigger').first.click(); await pg.wait_for_timeout(600); await shot(pg,f'{tag}_06_menu',False)
        except Exception as e: print('menu', e)
    await pg.goto(B+'/experiencia.html',wait_until='load'); await pg.wait_for_timeout(1500)
    await pg.click('#customer-recipients summary'); await pg.check('input[name=recogida][value=hora]'); await pg.wait_for_timeout(300)
    await shot(pg,f'{tag}_07_revision')
    await pg.click('#customer-confirm'); await pg.wait_for_timeout(5600)
    await pg.evaluate("document.getElementById('customer-pickup-when').textContent='Recogida: Mañana, 7:00 a.m. – 7:15 a.m.'")
    await pg.evaluate("document.querySelectorAll('#customer-qr').forEach(i=>i.style.visibility='hidden')")
    await shot(pg,f'{tag}_08_comprobante')
    st=await ctx.new_page(); await st.goto(B+'/panel.html',wait_until='load'); await st.wait_for_timeout(1800)
    await st.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); await st.wait_for_timeout(900)
    await st.evaluate("document.querySelectorAll('.order-meta,.ticket-timing,.ticket-pickup,.ticket-contact,.interest-entry-meta,.devices-audit,#panel-status,.queue-sync').forEach(e=>e.style.visibility='hidden')")
    await shot(st,f'{tag}_09_mostrador')
    await pg.goto(B+'/privacidad.html',wait_until='load'); await pg.wait_for_timeout(600); await shot(pg,f'{tag}_10_privacidad',False)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h,tag in ((390,844,'m'),(820,1180,'t'),(1280,860,'d')): await run(b,w,h,tag)
        await b.close()
asyncio.run(main())
