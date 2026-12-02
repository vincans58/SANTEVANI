"""Copia de seguridad en caliente de la base de datos (sin detener el servidor).

Uso: python3 despliegue/respaldo.py /datos /respaldos   → crea /respaldos/pedidos-AAAAMMDD-HHMM.sqlite3
Conserva los últimos 30. Programarlo cada día (cron o el planificador del alojamiento).
"""
import sqlite3, sys, time
from pathlib import Path

source = Path(sys.argv[1]) / 'pedidos.sqlite3'
target_dir = Path(sys.argv[2]); target_dir.mkdir(parents=True, exist_ok=True)
target = target_dir / time.strftime('pedidos-%Y%m%d-%H%M.sqlite3')
with sqlite3.connect(source) as live, sqlite3.connect(target) as copy:
    live.backup(copy)
for old in sorted(target_dir.glob('pedidos-*.sqlite3'))[:-30]:
    old.unlink()
print(target)
