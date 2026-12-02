"""Política de cancelaciones y reembolsos (decidida por el propietario, noviembre 2026).

- Cancelar: reembolso completo hasta que empiece la preparación. Si el cliente eligió una hora,
  además nunca después de 15 minutos antes de esa hora (lo que ocurra primero). Con «lo antes posible»
  no hay corte por hora: la recogida es ~15 min después de pagar y el corte cerraría la cancelación al instante.
- Pedido no recogido: se guarda hasta el cierre del día de su recogida; después no se reembolsa.
- Bebida que sale mal: el cliente elige rehacerla o el reembolso de esa bebida (lo hace el mostrador).
"""
import horario

CANCEL_CUTOFF_MINUTES = 15


def paid(row):
    return row['payment_state'] in (None, 'simulado', 'pagado')


def cancel_deadline(row):
    if not row['pickup_at'] or row['pickup_kind'] != 'hora':
        return None
    return row['pickup_at'] - CANCEL_CUTOFF_MINUTES * 60_000


def can_cancel(row, now_ms):
    deadline = cancel_deadline(row)
    return (paid(row) and not row['refund_blocks_pickup'] and row['cancelled_at'] is None
            and row['preparing_at'] is None and row['ready_at'] is None and row['delivered_at'] is None
            and (deadline is None or now_ms < deadline))


def expired(row, now_ms):
    """No recogido: pasó el cierre del día de su recogida sin entregarse."""
    if row['delivered_at'] is not None or row['refund_blocks_pickup'] or not row['pickup_at']:
        return False
    closing = horario.closing_ms(row['pickup_at'])
    return closing is not None and now_ms >= closing


def refundable(row):
    return max(0, (row['total_amount'] or 0) - (row['refunded'] or 0))
