"""Empaqueta la demo de AURUM en un único HTML publicable, con el servidor simulado."""
import base64, json, mimetypes, re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / 'aurum-vista-previa.html'
PAGES = {'/': 'index.html', '/experiencia.html': 'experiencia.html', '/panel.html': 'panel.html',
         '/privacidad.html': 'privacidad.html', '/terminos.html': 'terminos.html'}

PATCHES = {
    'coleccion.js': [("if(location.hash==='#bolsa')openBag();", "if(window.AurumHash()==='bolsa')openBag();")],
    'experiencia-home.js': [("location.href = '/experiencia.html'", "window.AurumGo('/experiencia.html')")],
    'experiencia.js': [
        ("if (location.protocol === 'file:') {", "if (false) {"),
        ("new URLSearchParams(location.hash.slice(1)).get('pedido')", "new URLSearchParams(window.AurumHash()).get('pedido')"),
        ("history.replaceState(null,'',location.pathname+'#pedido='+activeKey);", "window.AurumSetHash('pedido='+activeKey);"),
        ("if (Cliente.repeat(again)) location.href = '/experiencia.html';", "if (Cliente.repeat(again)) window.AurumGo('/experiencia.html');"),
        ("      $('customer-qr').src = result.qr;", "      $('customer-qr').src = window.AurumQR(result.qr);"),
        ("    $('customer-download').href = result.qr;", "    $('customer-download').href = window.AurumQR(result.qr);"),
        ("$('customer-qr').src=$('customer-qr').dataset.path+'?reintento='+Date.now();", "$('customer-qr').src=window.AurumQR($('customer-qr').dataset.path);"),
        ("$('customer-calendar').href = `/api/experiencia/calendario/${activeKey}.ics`;", "$('customer-calendar').href = window.AurumICS(activeKey);"),
    ],
    'demo.js': [
        ("          if (result.canal === 'manual') location.href = result.enlace;\n", ""),
        ("        article.append(notify);\n      }", """        article.append(notify);
      }
      // Vista previa: no hay cámara ni lector; se simula la lectura del QR del cliente.
      if (window.AURUM_PREVIEW && order._token && order.ready_at !== null && order.delivered_at === null && !order.refund_blocks_pickup) {
        const simulate = document.createElement('button');
        simulate.className = 'order-action secondary';
        simulate.textContent = 'Simular lectura del QR';
        simulate.addEventListener('click', () => verifyPickup('entrega-directa', {token: order._token}));
        article.append(simulate);
      }"""),
    ],
    'panel.html': [('<div class="reader-tools">', '<div class="reader-tools"><p class="preview-reader-note">Vista previa: sin cámara ni lector. Cuando un pedido esté Listo, usa «Simular lectura del QR» en su ticket.</p>')],
}

BOOT = r"""<script>
window.AURUM_PREVIEW = true;
(() => {
  const P = parent.AurumPreview, pane = frameElement.dataset.pane;
  window.AurumHash = () => P.hashOf(pane);
  window.AurumSetHash = hash => P.setHash(pane, hash);
  window.AurumGo = path => { const u = new URL(path, 'https://aurum.local/'); P.go(pane, u.pathname, u.hash.slice(1)); };
  window.AurumQR = path => P.qr(path);
  window.AurumICS = key => P.ics(key);
  window.fetch = async (url, options = {}) => {
    const r = P.api(String(url), options.method || 'GET', options.body);
    return new Response(r.text, {status: r.status, headers: {'Content-Type': 'application/json'}});
  };
  document.addEventListener('click', event => {
    const link = event.target.closest && event.target.closest('a[href]');
    if (!link || event.defaultPrevented || link.hasAttribute('download')) return;
    const href = link.getAttribute('href');
    if (/^(sms|mailto|tel):/i.test(href)) return;
    if (/^https?:/i.test(href)) { if (href.includes('127.0.0.1')) event.preventDefault(); else { link.target = '_blank'; link.rel = 'noopener'; } return; }
    event.preventDefault();
    if (href.startsWith('#')) {
      const id = decodeURIComponent(href.slice(1));
      const target = id && id !== 'top' ? document.getElementById(id) : null;
      if (target) target.scrollIntoView({behavior: 'smooth'}); else scrollTo({top: 0, behavior: 'smooth'});
      return;
    }
    const u = new URL(href, 'https://aurum.local' + P.pathOf(pane));
    P.go(pane, u.pathname, u.hash.slice(1));
  });
  addEventListener('DOMContentLoaded', () => {
    const hash = P.hashOf(pane);
    if (hash && !hash.includes('=') && hash !== 'bolsa') setTimeout(() => document.getElementById(hash)?.scrollIntoView(), 400);
  });
})();
</script><style>#camera,#image-options{display:none!important}.preview-reader-note{margin:0 0 12px;font-size:.85rem;line-height:1.45;color:#5b4a42}</style>"""

def read(name):
    text = (SRC / name).read_text(encoding='utf-8')
    for old, new in PATCHES.get(name, []):
        assert text.count(old) == 1, (name, old[:60], text.count(old))
        text = text.replace(old, new)
    return text

def bundle(page):
    html = read(page)
    scripts = []
    def style(m):
        return '<style>\n' + read(m.group(1)) + '\n</style>'
    html = re.sub(r'<link rel="stylesheet" href="([^"?]+)(?:\?[^"]*)?">', style, html)
    def script(m):
        scripts.append(read(m.group(1))); return ''
    html = re.sub(r'<script defer src="([^"?]+)(?:\?[^"]*)?"></script>', script, html)
    tail = ''.join('<script>\n' + s + '\n</script>' for s in scripts)
    # El arranque de la vista previa va antes de cualquier otro script de la página.
    if '<head>' in html:
        html = html.replace('<head>', '<head>%%AURUM_BOOT%%', 1)
    else:
        html = re.sub(r'(<html[^>]*>)', r'\1%%AURUM_BOOT%%', html, count=1)
    assert '%%AURUM_BOOT%%' in html, page
    html = html.replace('</body>', tail + '</body>') if '</body>' in html else html + tail
    return html

pages = {path: bundle(name) for path, name in PAGES.items()}
mock = (Path(__file__).parent / 'mock.js').read_text()
used = set(re.findall(r'assets/[A-Za-z0-9@._/-]+', ''.join(pages.values()) + mock))
assets = {}
for ref in sorted(used):
    file = SRC / ref
    if not file.is_file():
        continue
    kind = 'font/woff2' if file.suffix == '.woff2' else (mimetypes.guess_type(file.name)[0] or ('image/webp' if file.suffix == '.webp' else 'application/octet-stream'))
    assets[ref] = f'data:{kind};base64,' + base64.b64encode(file.read_bytes()).decode()

def js(value):
    return json.dumps(value, ensure_ascii=False).replace('</', '<\\/').replace('<!--', '<\\!--')

qrlib = (Path(__file__).parent / 'qrcode.js').read_text()
shell = (Path(__file__).parent / 'shell.html').read_text()
shell = (shell.replace('/*QRLIB*/', qrlib.replace('</', '<\\/'))
              .replace('/*MOCK*/', mock)
              .replace('/*DATA*/', f'const ASSETS = {js(assets)};\nconst PAGES = {js(pages)};\nconst BOOT = {js(BOOT)};'))
OUT.write_text(shell, encoding='utf-8')
print(OUT, round(OUT.stat().st_size / 1e6, 2), 'MB', len(assets), 'recursos')
