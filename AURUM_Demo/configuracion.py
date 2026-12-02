"""Configuración por variables de entorno. Un mismo código para la demo y para internet.

Modo demo (por defecto): solo en este equipo, pago simulado.
Modo produccion: con dominio propio y HTTPS, pago real con Square y mostrador con clave.

Variables:
  AURUM_MODO                    demo | produccion
  AURUM_PUBLIC_URL              https://tu-dominio (obligatoria en produccion)
  AURUM_BIND                    dirección donde escucha el proceso (127.0.0.1 detrás de un proxy; 0.0.0.0 en contenedor)
  AURUM_OWNER_KEY               clave privada del mostrador (obligatoria en produccion)
  AURUM_SQUARE_ENV              sandbox (pruebas, sin dinero real) | production
  AURUM_SQUARE_ACCESS_TOKEN     token de acceso de la aplicación de Square del mismo entorno (obligatorio)
  AURUM_SQUARE_LOCATION_ID      ID de la ubicación de Square del mismo entorno (obligatorio)
  AURUM_SQUARE_WEBHOOK_KEY      clave de firma de la suscripción de webhooks en Square (obligatoria)
  AURUM_SQUARE_WEBHOOK_URL      opcional: URL exacta registrada en Square (por defecto PUBLIC_URL/api/square/webhook)
  AURUM_RUTA_MOSTRADOR          opcional: ruta privada del mostrador (con ella /panel.html no responde)
  AURUM_SQUARE_API_BASE         solo pruebas: servidor falso de Square; se ignora salvo en sandbox
"""
import os
import re
from urllib.parse import urlsplit

MODE = os.environ.get('AURUM_MODO', 'demo')
PRODUCTION = MODE == 'produccion'
BIND = os.environ.get('AURUM_BIND', '127.0.0.1')
SQUARE_ENV = os.environ.get('AURUM_SQUARE_ENV', 'sandbox')
SQUARE_TOKEN = os.environ.get('AURUM_SQUARE_ACCESS_TOKEN', '')
SQUARE_LOCATION = os.environ.get('AURUM_SQUARE_LOCATION_ID', '')
SQUARE_WEBHOOK_KEY = os.environ.get('AURUM_SQUARE_WEBHOOK_KEY', '')
_base = os.environ.get('AURUM_SQUARE_API_BASE')
SQUARE_API_BASE = _base if _base and SQUARE_ENV == 'sandbox' else None


def square_webhook_url(port):
    return os.environ.get('AURUM_SQUARE_WEBHOOK_URL') or public_url(port) + '/api/square/webhook'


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
    if SQUARE_ENV not in ('sandbox', 'production'):
        found.append('AURUM_SQUARE_ENV debe ser sandbox o production.')
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,}', SQUARE_TOKEN):
        found.append('AURUM_SQUARE_ACCESS_TOKEN falta o no tiene el formato de un token de Square.')
    if not re.fullmatch(r'[A-Z0-9]{8,32}', SQUARE_LOCATION):
        found.append('AURUM_SQUARE_LOCATION_ID falta o no tiene el formato de un ID de ubicación de Square.')
    if len(SQUARE_WEBHOOK_KEY) < 16:
        found.append('AURUM_SQUARE_WEBHOOK_KEY falta (es la clave de firma de la suscripción de webhooks).')
    if not square_webhook_url(port).startswith(url + '/'):
        found.append('AURUM_SQUARE_WEBHOOK_URL debe estar en el mismo dominio que AURUM_PUBLIC_URL.')
    path = os.environ.get('AURUM_RUTA_MOSTRADOR', '')
    if path and not re.fullmatch(r'/[A-Za-z0-9_-]{8,64}', path):
        found.append('AURUM_RUTA_MOSTRADOR debe ser como /mostrador-7f3k9q (8 a 64 letras, números, - o _).')
    if os.environ.get('AURUM_DEMO_RECORRIDO') == '1' or os.environ.get('AURUM_STRIPE_CLI'):
        found.append('En produccion no se usan AURUM_DEMO_RECORRIDO ni AURUM_STRIPE_CLI.')
    return found
