"""Datos de quien hace el pedido y a quién va cada bebida.

El texto de consentimiento tiene versión: si cambia la redacción en la página,
sube CONSENT_VERSION para que cada pedido conserve qué texto aceptó la persona.
"""
import re
import unicodedata

CONSENT_VERSION = 'sms-aviso-v1'
NAME_MAX = 60
RECIPIENT_MAX = 40
_NAME = re.compile(r"^[^\W\d_](?:[^\W\d_]|[ '’.\-])*$", re.UNICODE)


def clean_name(value, limit, message):
    if not isinstance(value, str):
        raise ValueError(message)
    text = unicodedata.normalize('NFC', ' '.join(value.split()))
    if not 1 <= len(text) <= limit or not _NAME.fullmatch(text):
        raise ValueError(message)
    return text


def us_phone(value):
    """Devuelve el teléfono en formato E.164 (+1XXXXXXXXXX) o lanza ValueError."""
    if not isinstance(value, str) or len(value) > 25:
        raise ValueError('Escribe un teléfono de EE. UU. de 10 dígitos.')
    if re.search(r'[^\d\s()+.\-]', value):
        raise ValueError('Escribe un teléfono de EE. UU. de 10 dígitos.')
    digits = re.sub(r'\D', '', value)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    # Código de área y central no pueden empezar por 0 o 1 (NANP).
    if not re.fullmatch(r'[2-9]\d{2}[2-9]\d{6}', digits):
        raise ValueError('Escribe un teléfono de EE. UU. de 10 dígitos.')
    return '+1' + digits


def customer(data):
    raw = data.get('cliente')
    if not isinstance(raw, dict):
        raise ValueError('Escribe tu nombre y tu teléfono para confirmar el pedido.')
    name = clean_name(raw.get('nombre'), NAME_MAX, 'Escribe tu nombre como quieres que te llamemos.')
    phone = us_phone(raw.get('telefono'))
    consent = raw.get('avisos_sms')
    if type(consent) is not bool:
        raise ValueError('Indica si quieres recibir el aviso por SMS.')
    language = raw.get('idioma') if raw.get('idioma') in ('es', 'en') else 'es'
    return dict(nombre=name, telefono=phone, avisos_sms=consent, idioma=language)


def recipients(line, quantity, buyer):
    """Un nombre por unidad. Los vacíos toman el nombre de quien pide."""
    names = line.get('para', [])
    if names is None:
        names = []
    if not isinstance(names, list) or len(names) > quantity:
        raise ValueError('Revisa para quién es cada bebida.')
    result = []
    for index in range(quantity):
        value = names[index] if index < len(names) else ''
        if isinstance(value, str) and not value.strip():
            result.append(buyer)
        else:
            result.append(clean_name(value, RECIPIENT_MAX, 'Revisa el nombre de cada bebida.'))
    return result


def masked(phone):
    return '•••• ' + phone[-4:] if phone else None


def formatted(phone):
    if not phone:
        return None
    d = phone[2:]
    return f'({d[:3]}) {d[3:6]}-{d[6:]}'
