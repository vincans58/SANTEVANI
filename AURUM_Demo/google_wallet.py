"""Pase de miembro para Google Wallet: enlace «Guardar en Google Wallet» firmado por el servidor.

El enlace lleva un JWT (RS256) firmado con la cuenta de servicio de Google Cloud del emisor. Google
crea el pase cuando la persona lo abre; el servidor no guarda nada en Google por adelantado.

Variables:
  AURUM_GOOGLE_WALLET_ISSUER_ID     ID de emisor (Google Pay & Wallet Console)
  AURUM_GOOGLE_WALLET_CREDENTIALS   ruta al archivo JSON de la cuenta de servicio (fuera de la carpeta pública)
"""
import base64
import json
import re
import time
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

SAVE_URL = 'https://pay.google.com/gp/v/save/'
CLASS_SUFFIX = 'santevani_miembro'


class GoogleWalletError(Exception):
    pass


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()


class GoogleWallet:
    def __init__(self, credentials_path, issuer_id, public_url, public_root):
        try:
            path = Path(credentials_path).resolve()
            if path.is_relative_to(public_root):
                raise ValueError('las credenciales no pueden estar en la carpeta pública')
            if not re.fullmatch(r'\d{10,25}', issuer_id or ''):
                raise ValueError('ID de emisor inválido')
            credentials = json.loads(path.read_text())
            self.email = credentials['client_email']
            self.key = serialization.load_pem_private_key(credentials['private_key'].encode(), password=None)
            self.issuer, self.origin = issuer_id, public_url
            self.save_url({'token': 'prueba' + '0' * 26, 'numero': 'CA-LAX-0000', 'nombre': 'Prueba', 'created_at': 0})
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise GoogleWalletError(f'Revisa la configuración de Google Wallet: {exc}') from exc

    def jwt(self, claims):
        header = b64(json.dumps({'alg': 'RS256', 'typ': 'JWT'}, separators=(',', ':')).encode())
        body = b64(json.dumps(claims, separators=(',', ':'), ensure_ascii=False).encode())
        signature = self.key.sign(f'{header}.{body}'.encode(), padding.PKCS1v15(), hashes.SHA256())
        return f'{header}.{body}.{b64(signature)}'

    def save_url(self, member, since='', since_en=''):
        class_id = f'{self.issuer}.{CLASS_SUFFIX}'
        text = lambda es, en: {'defaultValue': {'language': 'es-US', 'value': es},
                               'translatedValues': [{'language': 'en-US', 'value': en}]}
        card = {
            'id': f"{self.issuer}.miembro_{member['token']}",
            'classId': class_id,
            'state': 'ACTIVE',
            'cardTitle': text('SANTEVANI CLUB', 'SANTEVANI CLUB'),
            'subheader': text('Miembro', 'Member'),
            'header': {'defaultValue': {'language': 'es-US', 'value': member['nombre']}},
            'textModulesData': [
                {'id': 'numero', 'header': 'Número de miembro', 'body': member['numero'],
                 'localizedHeader': text('Número de miembro', 'Member number')},
                {'id': 'desde', 'header': 'Miembro desde', 'body': since or '-',
                 'localizedHeader': text('Miembro desde', 'Member since'),
                 'localizedBody': text(since or '-', since_en or since or '-')},
            ],
            'barcode': {'type': 'QR_CODE', 'value': member['token'], 'alternateText': member['numero']},
            'hexBackgroundColor': '#1b342d',
            'logo': {'sourceUri': {'uri': f'{self.origin}/assets/wallet-icon@3x.png'},
                     'contentDescription': text('Emblema de Santevani', 'Santevani emblem')},
        }
        claims = {
            'iss': self.email, 'aud': 'google', 'typ': 'savetowallet', 'iat': int(time.time()),
            'origins': [self.origin],
            'payload': {'genericClasses': [{'id': class_id}], 'genericObjects': [card]},
        }
        return SAVE_URL + self.jwt(claims)
