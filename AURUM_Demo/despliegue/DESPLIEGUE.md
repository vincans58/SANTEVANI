# Publicar Santevani en internet

El código ya está preparado. Publicar requiere decisiones y cuentas del propietario; nada de esto lo hace el código solo.

## Qué necesitas antes

1. **Dominio** (`santevani.com`) apuntando a la máquina del alojamiento.
2. **Alojamiento** con Docker y un disco persistente para `/datos` (la base de datos). Un servidor pequeño basta para el volumen inicial.
3. **Cuenta de Square** con una aplicación en developer.squareup.com. Primero con las credenciales de **Sandbox** (sin dinero real); luego con las de **Production**.
4. **Clave inicial del servidor** (`AURUM_OWNER_KEY`): `python3 -c "import secrets;print(secrets.token_urlsafe(32))"`. Solo sirve para configurar el acceso la primera vez y para cifrar el segundo factor. Guárdala en tu gestor de contraseñas.
5. **App autenticadora** en tu teléfono (Google Authenticator, Microsoft Authenticator o 1Password).
6. **Ruta privada del mostrador** (`AURUM_RUTA_MOSTRADOR`), por ejemplo `/mostrador-` seguido de letras al azar. Con ella, `/panel.html` deja de responder.

## Pasos

1. Copia `.env.ejemplo` como `.env` en el servidor y complétalo (nunca lo subas a un repositorio).
2. `despliegue/Caddyfile` ya apunta a `santevani.com`; cámbialo solo si usas otro dominio.
3. En developer.squareup.com → tu aplicación → **Webhooks → Subscriptions**, del mismo entorno que las credenciales
   (Sandbox o Production), crea la suscripción con la URL `https://santevani.com/api/square/webhook` y los eventos
   `payment.created`, `payment.updated`, `refund.created` y `refund.updated`. Copia su **Signature key** en `.env`
   (`AURUM_SQUARE_WEBHOOK_KEY`). La URL debe coincidir exactamente: la firma se calcula con ella.
4. `cd despliegue && docker compose --env-file ../.env up -d --build`
5. Abre `https://TU-DOMINIO/TU-RUTA-PRIVADA` en el dispositivo del mostrador y configura el acceso **una sola vez**:
   escribe la clave inicial, escanea el QR con tu app autenticadora, crea una contraseña de al menos 12 caracteres
   y escribe el código que muestra la app. A partir de ahí, cada dispositivo entra con contraseña + código.
6. Con Sandbox, haz un pedido con una tarjeta de prueba de Square y comprueba: pago → sello → QR → mostrador → entrega → reembolso.
   Para pasar a dinero real, cambia las tres variables de Square por las de Production (`AURUM_SQUARE_ENV=production`) y crea
   también la suscripción de webhooks en Production. Prueba con un pago real de $1 y reembólsalo.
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
- El pedido se paga en la página de pago de Square (Checkout API). Un pedido sin pago confirmado no llega al mostrador,
  no tiene QR válido y no recibe sello. Se acredita solo si coinciden la orden, la ubicación, el importe y la moneda, ya sea
  por el aviso firmado de Square o porque el servidor lo consulta a Square. Cada aviso se procesa una sola vez (event_id).
- La reserva de la franja dura 35 minutos; si no se paga, el pedido vence y su página de pago se anula.
- Si el servidor arranca sin alguna variable obligatoria, se niega a arrancar y dice cuál falta.

## Pendiente antes de abrir al público

Textos legales completos y revisados, horario y capacidad reales (`horario.py`), impuestos, datos de cada bebida,
fotos, precios reales, pases de Wallet, proveedores de SMS y email.
