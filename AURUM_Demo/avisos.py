"""Aviso de «pedido listo». Un solo punto de entrada con tres canales.

- manual: el mostrador abre la app de Mensajes con el texto escrito. Activo ya.
- sms: envío automático por un proveedor. Se activa al configurar AURUM_SMS_PROVIDER.
- wallet: actualización del pase. Se activa cuando exista el pase y su servicio.

Orden de preferencia: Wallet si el cliente añadió el pase; si no, SMS automático;
si no hay proveedor, manual. Nunca se avisa por SMS sin consentimiento.
"""
import os

GSM7 = set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
           "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà")

# Sin tildes en las palabras fijas: «á í ó ú» sacan el mensaje del alfabeto GSM-7
# y reducen el segmento de 160 a 70 caracteres (se cobraría doble o triple).
TEMPLATES = {
    'es': 'SANTEVANI: {nombre}, tu pedido {ref} te espera. Muestra tu QR al recogerlo. Responde STOP para no recibir avisos.',
    'en': 'SANTEVANI: {nombre}, your order {ref} is ready. Show your QR at pickup. Reply STOP to opt out.',
}


def message(order):
    language = order.get('customer_language') or 'es'
    # Solo el primer nombre: más cercano y menos riesgo de tildes que dupliquen el costo.
    first = (order['customer_name'] or '').split()[0] if order.get('customer_name') else ''
    return TEMPLATES.get(language, TEMPLATES['es']).format(nombre=first, ref=order['referencia'])


def segments(text):
    """Segmentos que cobraría un proveedor (GSM-7: 160/153; UCS-2: 70/67)."""
    if all(char in GSM7 for char in text):
        return 1 if len(text) <= 160 else -(-len(text) // 153)
    return 1 if len(text) <= 70 else -(-len(text) // 67)


def provider_configured():
    return bool(os.environ.get('AURUM_SMS_PROVIDER'))


def wallet_configured():
    return bool(os.environ.get('AURUM_WALLET_PUSH'))


def channel(order):
    if order.get('wallet_registered') and wallet_configured():
        return 'wallet'
    if not order.get('sms_consent'):
        return None
    return 'sms' if provider_configured() else 'manual'
