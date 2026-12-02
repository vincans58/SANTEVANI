"""Horario de recogida. Sin lugar: el cliente solo elige cuándo.

Valores de demostración, todos configurables aquí. Cambiarlos no requiere tocar la página:
la página pide las franjas al servidor.
"""
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('America/Los_Angeles')
# Lunes=0 … Domingo=6 → (apertura, cierre). None = cerrado ese día.
HOURS = {day: (time(7, 0), time(19, 0)) for day in range(7)}
SLOT_MINUTES = 15          # duración de cada franja
LEAD_MINUTES = 15          # tiempo mínimo de preparación desde que llega el pedido
CAPACITY = 8               # bebidas que se pueden preparar por franja
DAYS_AHEAD = 1             # hoy y mañana
ROUND_MINUTES = 5          # «lo antes posible» se redondea a múltiplos de 5 minutos


def _ms(moment):
    return int(moment.timestamp() * 1000)


def _local(ms):
    return datetime.fromtimestamp(ms / 1000, ZONE)


def _slot_starts(now_ms):
    """Inicios de franja futuros (que aún no terminan) entre hoy y DAYS_AHEAD."""
    now = _local(now_ms)
    for offset in range(DAYS_AHEAD + 1):
        day = (now + timedelta(days=offset)).date()
        hours = HOURS.get(day.weekday())
        if not hours:
            continue
        start = datetime.combine(day, hours[0], ZONE)
        end = datetime.combine(day, hours[1], ZONE)
        while start + timedelta(minutes=SLOT_MINUTES) <= end:
            yield start
            start += timedelta(minutes=SLOT_MINUTES)


PENDING_SHARE = 0.5  # los pedidos sin pagar nunca retienen más de la mitad de una franja (protección contra pedidos falsos)


def _used(conn, now_ms):
    # Pagados: cuentan completos. Pagándose ahora (35 min): cuentan, pero con tope; así nadie puede
    # llenar una franja con pedidos que nunca paga.
    hold = now_ms - 35 * 60_000
    rows = conn.execute("""SELECT pickup_slot,
            SUM(CASE WHEN payment_state IS NULL OR payment_state IN ('simulado', 'pagado') THEN cantidad ELSE 0 END) AS paid,
            SUM(CASE WHEN payment_state = 'pendiente' AND created_at > ? THEN cantidad ELSE 0 END) AS pending
        FROM orders WHERE pickup_slot IS NOT NULL AND refund_blocks_pickup = 0 GROUP BY pickup_slot""", (hold,)).fetchall()
    cap = int(CAPACITY * PENDING_SHARE)
    return {row['pickup_slot']: row['paid'] + min(row['pending'], cap) for row in rows}


def _earliest(now_ms):
    ready = _local(now_ms) + timedelta(minutes=LEAD_MINUTES)
    extra = (-ready.minute) % ROUND_MINUTES
    return (ready + timedelta(minutes=extra)).replace(second=0, microsecond=0)


def options(conn, quantity, now_ms):
    used, earliest = _used(conn, now_ms), _earliest(now_ms)
    slots, soonest = [], None
    for start in _slot_starts(now_ms):
        end = start + timedelta(minutes=SLOT_MINUTES)
        if end <= earliest:
            continue
        key = _ms(start)
        left = CAPACITY - used.get(key, 0)
        fits = left >= quantity
        # Una franja elegible para «elegir hora» debe empezar después del tiempo mínimo de preparación.
        if start >= earliest:
            slots.append({'inicio': key, 'fin': _ms(end), 'disponible': fits})
        if soonest is None and fits:
            estimate = max(earliest, start)
            soonest = {'estimado': _ms(estimate), 'franja': key}
    now = _local(now_ms)
    hours = HOURS.get(now.weekday())
    open_now = bool(hours) and hours[0] <= now.time() < hours[1]
    return {'zona': 'America/Los_Angeles', 'franja_minutos': SLOT_MINUTES, 'pronto': soonest, 'franjas': slots, 'abierto': open_now}


def choose(conn, data, quantity, now_ms):
    """Valida la recogida pedida y devuelve (tipo, pickup_at, pickup_end, pickup_slot)."""
    request = data.get('recogida') or {'tipo': 'pronto'}
    if not isinstance(request, dict) or request.get('tipo') not in ('pronto', 'hora'):
        raise ValueError('Elige cuándo recoges tu pedido.')
    current = options(conn, quantity, now_ms)
    if request['tipo'] == 'pronto':
        soonest = current['pronto']
        if not soonest:
            raise LookupError('Por ahora no hay horarios disponibles. Elige otra hora.')
        return 'pronto', soonest['estimado'], soonest['estimado'] + 10 * 60_000, soonest['franja']
    start = request.get('inicio')
    if type(start) is not int:
        raise ValueError('Elige una hora de la lista.')
    slot = next((s for s in current['franjas'] if s['inicio'] == start), None)
    if not slot:
        raise LookupError('Ese horario ya no está disponible. Elige otro.')
    if not slot['disponible']:
        raise LookupError('Ese horario se llenó. Elige otro.')
    return 'hora', slot['inicio'], slot['fin'], slot['inicio']


def ics(order, reference):
    """Evento de calendario para la recogida (sin lugar: aún no se publica)."""
    stamp = lambda ms: datetime.fromtimestamp(ms / 1000, ZoneInfo('UTC')).strftime('%Y%m%dT%H%M%SZ')
    language = order.get('customer_language') or 'es'
    summary = f'Recoger tu ritual Santevani · {reference}' if language == 'es' else f'Pick up your Santevani ritual · {reference}'
    note = 'Muestra tu QR al recoger.' if language == 'es' else 'Show your QR at pickup.'
    return '\r\n'.join([
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Santevani Specialty Coffee//Recogida//ES', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
        'BEGIN:VEVENT', f"UID:{order['request_id']}@aurum", f'DTSTAMP:{stamp(order["created_at"])}',
        f"DTSTART:{stamp(order['pickup_at'])}", f"DTEND:{stamp(order['pickup_end'])}",
        f'SUMMARY:{summary}', f'DESCRIPTION:{note}',
        'BEGIN:VALARM', 'TRIGGER:-PT10M', 'ACTION:DISPLAY', f'DESCRIPTION:{summary}', 'END:VALARM',
        'END:VEVENT', 'END:VCALENDAR', ''])


def closing_ms(moment_ms):
    """Hora de cierre (en ms) del día local de un momento dado; None si ese día no abre."""
    local = _local(moment_ms)
    hours = HOURS.get(local.date().weekday())
    if not hours:
        return None
    return _ms(datetime.combine(local.date(), hours[1], ZONE))
