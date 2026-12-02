"""Límites contra abuso: pedidos falsos, registros masivos y bots.

Siempre activos en producción. En la demo local solo si AURUM_LIMITES=1 (para no estorbar las pruebas).
Las cifras están pensadas para personas reales: nadie necesita crear 7 pedidos en 10 minutos.
"""
import os
import time

# acción → lista de (máximo, ventana en segundos, alcance). alcance: 'direccion' o 'total'.
RULES = {
    'pedido':   [(6, 10 * 60, 'direccion'), (30, 24 * 3600, 'direccion'), (300, 3600, 'total')],
    'registro': [(5, 3600, 'direccion'), (20, 24 * 3600, 'direccion'), (200, 24 * 3600, 'total')],
    'cliente':  [(30, 10 * 60, 'direccion')],   # «Estoy aquí» y opinión: idempotentes, límite holgado
}
PENDING_PER_ADDRESS = 2      # pagos abiertos a la vez por dirección (nadie necesita más)
PENDING_SHARE = 0.5          # los pedidos sin pagar nunca retienen más de la mitad de una franja


class LimitError(Exception):
    def __init__(self, message, retry_after):
        super().__init__(message)
        self.retry_after = retry_after


def enabled(production):
    return production or os.environ.get('AURUM_LIMITES') == '1'


def initialize(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS rate_events (action TEXT NOT NULL, address TEXT NOT NULL, at INTEGER NOT NULL)')
    conn.execute('CREATE INDEX IF NOT EXISTS rate_events_lookup ON rate_events(action, address, at)')


def check(conn, action, address):
    """Registra el intento y lanza LimitError si supera alguno de los límites de la acción."""
    now = int(time.time())
    longest = max(window for _, window, _ in RULES[action])
    conn.execute('DELETE FROM rate_events WHERE action = ? AND at <= ?', (action, now - longest))
    for limit, window, scope in RULES[action]:
        if scope == 'direccion':
            count, oldest = conn.execute('SELECT COUNT(*), MIN(at) FROM rate_events WHERE action = ? AND address = ? AND at > ?',
                                         (action, address, now - window)).fetchone()
        else:
            count, oldest = conn.execute('SELECT COUNT(*), MIN(at) FROM rate_events WHERE action = ? AND at > ?',
                                         (action, now - window)).fetchone()
        if count >= limit:
            wait = max(60, (oldest or now) + window - now)
            minutes = -(-wait // 60)
            raise LimitError(f'Demasiados intentos seguidos. Vuelve a intentarlo en {minutes} min.', wait)
    conn.execute('INSERT INTO rate_events(action, address, at) VALUES (?,?,?)', (action, address, now))


def check_pending(conn, address, now_ms, hold_ms):
    open_payments = conn.execute("SELECT COUNT(*) FROM orders WHERE payment_state = 'pendiente' AND buyer_address = ? AND created_at > ?",
                                 (address, now_ms - hold_ms)).fetchone()[0]
    if open_payments >= PENDING_PER_ADDRESS:
        raise LimitError('Ya tienes un pago abierto. Termínalo o espera unos minutos antes de iniciar otro.', 300)
