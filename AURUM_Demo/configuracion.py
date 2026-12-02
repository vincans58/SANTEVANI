"""Configuración por variables de entorno. Un mismo código para la demo y para internet.

Modo demo (por defecto): solo en este equipo, pago simulado.
Modo produccion: con dominio propio y HTTPS, pago real con Stripe y mostrador con clave.

Variables:
  AURUM_MODO                    demo | produccion
  AURUM_PUBLIC_URL              https://tu-dominio (obligatoria en produccion)
  AURUM_BIND                    dirección donde escucha el proceso (127.0.0.1 detrás de un proxy; 0.0.0.0 en contenedor)
  AURUM_OWNER_KEY               clave privada del mostrador (obligatoria en produccion)
  AURUM_STRIPE_SECRET_KEY       clave secreta de Stripe (obligatoria en produccion)
  AURUM_STRIPE_WEBHOOK_SECRET   secreto de firma del webhook (obligatoria en produccion)
  AURUM_RUTA_MOSTRADOR          opcional: ruta privada del mostrador (con ella /panel.html no responde)
  AURUM_STRIPE_API_BASE         solo pruebas: servidor falso de Stripe; se ignora salvo con clave sk_test_
"""
import os
import re
from urllib.parse import urlsplit

MODE = os.environ.get('AURUM_MODO', 'demo')
PRODUCTION = MODE == 'produccion'
BIND = os.environ.get('AURUM_BIND', '127.0.0.1')
STRIPE_KEY = os.environ.get('AURUM_STRIPE_SECRET_KEY', '')
STRIPE_WEBHOOK = os.environ.get('AURUM_STRIPE_WEBHOOK_SECRET', '')
_base = os.environ.get('AURUM_STRIPE_API_BASE')
STRIPE_API_BASE = _base if _base and STRIPE_KEY.startswith('sk_test_') else None


def public_url(port):
    value = os.environ.get('AURUM_PUBLIC_URL', '').rstrip('/')
    return value or f'http://127.0.0.1:{port}'


def problems(port, owner_key):
    """Lista de errores de configuración que impiden arrancar en producción."""
    if MODE not in ('demo', 'produccion'):
        return ['AURUM_MODO debe ser demo o produccion.']
    if not PRODUCTION:
        return []
    found = []
    url = public_url(port)
    parts = urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.path:
        found.append('AURUM_PUBLIC_URL debe ser el dominio con https, sin ruta (por ejemplo https://aurum.coffee).')
    if not owner_key or not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', owner_key):
        found.append('AURUM_OWNER_KEY debe ser una clave aleatoria de 43 a 128 caracteres.')
    if not re.fullmatch(r'(sk|rk)_(test|live)_[A-Za-z0-9]+', STRIPE_KEY):
        found.append('AURUM_STRIPE_SECRET_KEY no tiene el formato de una clave de Stripe.')
    if not STRIPE_WEBHOOK.startswith('whsec_'):
        found.append('AURUM_STRIPE_WEBHOOK_SECRET debe empezar por whsec_.')
    path = os.environ.get('AURUM_RUTA_MOSTRADOR', '')
    if path and not re.fullmatch(r'/[A-Za-z0-9_-]{8,64}', path):
        found.append('AURUM_RUTA_MOSTRADOR debe ser como /mostrador-7f3k9q (8 a 64 letras, números, - o _).')
    if os.environ.get('AURUM_DEMO_RECORRIDO') == '1' or os.environ.get('AURUM_STRIPE_CLI'):
        found.append('En produccion no se usan AURUM_DEMO_RECORRIDO ni AURUM_STRIPE_CLI.')
    return found
