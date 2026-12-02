# SANTEVANI · Primer piloto con Stripe Checkout

La web de Santevani muestra la carta y la bolsa. Stripe Checkout aloja el pago por adelantado. Santevani confirma el pedido, muestra el sello y emite el QR de retiro. El barista opera desde el panel de Santevani.

## Flujo del piloto

1. La persona revisa su bolsa y pulsa **Pagar pedido**. El servidor comprueba disponibilidad y calcula el importe a partir del catálogo de prueba. Guarda un intento pendiente con las bebidas, cantidades, moneda e importe. Crea una sesión de Checkout vinculada a ese intento y reutiliza la misma sesión abierta al reintentar.
2. Stripe envía una notificación firmada al servidor. El servidor valida la firma, el entorno, la sesión, el importe, la moneda y el estado pagado. Registra un solo pedido por sesión, incluso si la notificación llega más de una vez. Atiende también los pagos de confirmación diferida. La pantalla de regreso consulta el estado y puede mostrar **Confirmando pago**.
3. Tras confirmar el pago, el pedido aparece automáticamente en tu mostrador y el cliente ve el sello y el QR. Tocas **Listo** al terminar la bebida. Santevani registra la hora y prepara un aviso para el cliente. Al entregar, escaneas el QR y el panel registra la entrega. Ambos tiempos se pueden consultar en el historial. El aviso en Apple Wallet requiere activar el servicio de actualizaciones y APNs. El comprobante web muestra el estado al actualizarse automáticamente.
4. El encargado hace los reembolsos manualmente desde Stripe. Santevani mantiene separados el estado de preparación y el estado del dinero. Si se cancela todo el pedido, lo retira de la cola e invalida su QR antes de iniciar la devolución. Si se devuelve una bebida, el encargado ajusta la selección de preparación y el QR sigue válido para lo que resta. Un reembolso parcial por cortesía puede conservar la selección completa. El importe del reembolso por sí solo no identifica qué bebida se cancela.

## Casos de aceptación

- Pago aprobado con tarjeta de prueba. Hay un solo pedido, un solo QR y una entrada en la cola.
- Pago rechazado, Checkout abandonado o confirmación pendiente. No se emite QR ni se envía el pedido a preparación.
- El cliente paga y cierra la pestaña. La notificación de Stripe registra el pedido. El regreso a la web y los reintentos no lo duplican.
- Cancelación total antes de entregar. El panel deja de ofrecer el pedido para preparar o entregar, el QR queda inválido y se distingue si Stripe inició, completó o rechazó la devolución.
- Devolución parcial. El panel muestra el importe devuelto y las bebidas que siguen pendientes. Una notificación repetida no vuelve a descontar el importe ni las bebidas.
- Un QR válido registra la entrega desde la sesión del panel. Un QR desconocido no modifica la cola. Si se vuelve a escanear un pedido entregado, se conserva la hora original.

La primera prueba requiere un sandbox aislado, un catálogo ficticio y credenciales de prueba restringidas guardadas en el servidor. El piloto local está conectado al sandbox Santevani en el puerto 8771 mediante Stripe CLI. Se verificó la creación de una sesión real de prueba y el registro de un solo pedido con QR mediante notificaciones firmadas simuladas. Se completó un pago alojado en Stripe Sandbox y se confirmó su entrega en el panel. La versión actual admite una bebida por pedido, con cantidad de 1 a 8, y precios ficticios. El comprobante muestra el sello al confirmar un pedido nuevo y permite consultar su estado. Se probó la sincronización de devoluciones con notificaciones firmadas simuladas. El reembolso parcial informa el importe y mantiene el QR. Tras un reembolso parcial confirmado, el panel permite ajustar la cantidad para retirar antes de entregar el pedido. El comprobante conserva la cantidad comprada y muestra la cantidad de retiro por separado. Los precios definitivos, impuestos, política de cancelación, autenticación real del personal y despliegue se revisan antes de producción.

[Stripe Checkout y confirmación de pagos](https://docs.stripe.com/checkout/fulfillment) · [Reembolsos](https://docs.stripe.com/refunds) · [Sandboxes](https://docs.stripe.com/sandboxes)


## Probar en este equipo

Abre [pedido de prueba](http://127.0.0.1:8771/pedido.html), elige una bebida y pulsa **Pagar en Stripe · prueba**. Usa la tarjeta de prueba `4242 4242 4242 4242`, una fecha futura y cualquier CVC de tres dígitos. Al volver, muestra el QR desde el comprobante. En el [panel de prueba](http://127.0.0.1:8771/panel.html), usa un lector configurado como teclado con Enter al final o pulsa **Activar cámara** y muestra el QR desde otra pantalla al entregar. **Cargar imagen** también permite probar la lectura. El pedido pasa a **Pedidos cerrados**, donde se puede consultar el tiempo total. El piloto usa una base de datos separada de la demo del puerto 8770.

El ZIP contiene el código. El perfil autorizado de Stripe CLI y el secreto de firma se mantienen fuera del ZIP. Para ejecutar el piloto en otra instalación, el servidor requiere `AURUM_STRIPE_CLI` con un ejecutable que invoque el perfil del sandbox y `AURUM_STRIPE_WEBHOOK_SECRET` con el secreto del receptor de Stripe CLI. El receptor debe reenviar los eventos `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed` y `checkout.session.expired`, `refund.created`, `refund.updated` y `refund.failed` a `/api/stripe/webhook`.
