# Publicar AURUM en internet

El código ya está preparado. Publicar requiere decisiones y cuentas del propietario; nada de esto lo hace el código solo.

## Qué necesitas antes

1. **Dominio** (por ejemplo `aurum.coffee`) apuntando a la máquina del alojamiento.
2. **Alojamiento** con Docker y un disco persistente para `/datos` (la base de datos). Un servidor pequeño basta para el volumen inicial.
3. **Cuenta de Stripe a nombre de AURUM**, verificada. Primero con claves `sk_test_` para probar; luego `sk_live_`.
4. **Clave inicial del servidor** (`AURUM_OWNER_KEY`): `python3 -c "import secrets;print(secrets.token_urlsafe(32))"`. Solo sirve para configurar el acceso la primera vez y para cifrar el segundo factor. Guárdala en tu gestor de contraseñas.
5. **App autenticadora** en tu teléfono (Google Authenticator, Microsoft Authenticator o 1Password).
6. **Ruta privada del mostrador** (`AURUM_RUTA_MOSTRADOR`), por ejemplo `/mostrador-` seguido de letras al azar. Con ella, `/panel.html` deja de responder.

## Pasos

1. Copia `.env.ejemplo` como `.env` en el servidor y complétalo (nunca lo subas a un repositorio).
2. En `despliegue/Caddyfile`, cambia `aurum.example` por tu dominio.
3. En Stripe → Desarrolladores → Webhooks, crea el endpoint `https://TU-DOMINIO/api/stripe/webhook` con los eventos
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired` y `charge.refunded`.
   Copia su secreto (`whsec_…`) en `.env`.
4. `cd despliegue && docker compose --env-file ../.env up -d --build`
5. Abre `https://TU-DOMINIO/TU-RUTA-PRIVADA` en el dispositivo del mostrador y configura el acceso **una sola vez**:
   escribe la clave inicial, escanea el QR con tu app autenticadora, crea una contraseña de al menos 12 caracteres
   y escribe el código que muestra la app. A partir de ahí, cada dispositivo entra con contraseña + código.
6. Haz un pedido real con una tarjeta de prueba de Stripe (modo `sk_test_`) y comprueba: pago → sello → QR → mostrador → entrega.
7. Programa `python3 despliegue/respaldo.py /datos /respaldos` cada día y guarda los respaldos fuera del servidor.

## Qué hace el modo producción

- Solo atiende el dominio configurado; exige HTTPS (la pone Caddy) y envía cabeceras de seguridad.
- **Acceso al mostrador con dos factores:** contraseña (guardada con scrypt) y código de 6 dígitos de una app autenticadora
  (cada código sirve una sola vez). El secreto de la app se guarda cifrado; una copia robada de la base de datos no basta para entrar.
- **Una sesión por dispositivo**, con nombre: dura 7 días y se cierra sola tras 24 h sin uso. En «Dispositivos con acceso»
  se revoca uno o se cierra la sesión en todos. Cookie `__Host-` con HttpOnly, Secure y SameSite=Strict.
- **Bloqueo por intentos:** 5 intentos fallidos por dirección (o 25 en total) en 15 minutos bloquean nuevos intentos durante 15 minutos.
- **Registro de accesos:** inicios, salidas, revocaciones e intentos fallidos, visible en el mostrador.
- **Si pierdes el teléfono o la contraseña:** desde el servidor, `docker compose run --rm aurum python3 servidor.py /datos 8770 --restablecer-acceso`
  borra el acceso y las sesiones; vuelve a configurarlo con la clave inicial. Si cambias `AURUM_OWNER_KEY`, también hay que restablecer.
- La bolsa se paga con Stripe Checkout. Un pedido sin pago confirmado por el webhook firmado no llega al mostrador,
  no tiene QR válido y no recibe sello. El importe y la sesión se comparan antes de acreditar.
- Si el servidor arranca sin alguna variable obligatoria, se niega a arrancar y dice cuál falta.

## Pendiente antes de abrir al público

Textos legales completos y revisados, horario y capacidad reales (`horario.py`), impuestos, datos de cada bebida,
fotos, pases de Wallet (según la respuesta de Apple), proveedores de SMS y email.
