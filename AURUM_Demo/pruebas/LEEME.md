# Pruebas automáticas

Ejecutar desde `AURUM_Demo` después de cada cambio:

| Prueba | Qué verifica | Requiere |
|---|---|---|
| `python3 pruebas/prueba_demo.py` | Pedido con cliente, horario, aviso, llegada, entrega por QR y opinión (modo demo) | Python + `requirements.txt` |
| `python3 pruebas/prueba_produccion.py` | Arranque seguro, dominio, acceso al mostrador (dos factores, código de un solo uso, bloqueo, revocación, ruta privada), pago con Stripe falso, webhook firmado, importes, vencimiento y reembolso | Python + `requirements.txt` |
| `python3 pruebas/prueba_navegador_acceso.py` | Configuración del acceso con app autenticadora, sesión, dispositivos, salida, rechazo y nuevo ingreso | Playwright |
| `python3 pruebas/prueba_navegador_produccion.py` | El cliente paga, vuelve de Stripe, ve sello y QR, y la página en inglés no deja textos sin traducir | Playwright (`pip install playwright && playwright install chromium`) |

Ninguna prueba contacta a Stripe: `stripe_falso.py` imita su API y los webhooks se firman localmente.

## Comparación visual (antes de tocar CSS o HTML)

1. Con la demo corriendo (`./iniciar-experiencia.sh`): `python3 pruebas/capturas_visuales.py /tmp/antes`
2. Haz el cambio y repite en `/tmp/despues`.
3. `python3 pruebas/comparar_capturas.py /tmp/antes /tmp/despues` → lista qué capturas cambiaron y guarda imágenes `DIFF_` con las zonas exactas.

`limpiar_css.py` es la herramienta usada en V11.2: quita selectores cuyas clases o ids no aparecen en ningún HTML/JS y declaraciones
que una regla posterior con el mismo selector exacto vuelve a definir (respeta `!important`, `@media` y respaldos como `dvh`, `env()` o prefijos).
