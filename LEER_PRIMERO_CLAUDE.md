# AURUM Specialty Coffee V11.5 · Contexto para Claude

Estado del proyecto: 6 de noviembre de 2026 (V10.11: cliente, aviso, recurrencia y textos legales). Este documento resume las decisiones actuales del propietario. El ZIP incluye el código local y capturas de la experiencia vigente.

## Qué estamos preparando

Una página de AURUM con carta, bolsa de varias bebidas, confirmación y QR para recoger el pedido, y un mostrador que usa únicamente el propietario. La identidad combina granate, crema, verde botella, dorado, tipografía editorial y la cabra de AURUM. Las fotos de las bebidas y escenas son espacios provisionales para reemplazar.

La prioridad actual es concluir la experiencia del usuario. Sigue siendo una demo local; no se ha publicado ni recibe pedidos, pagos o inscripciones reales desde Internet.

## Decisiones vigentes

- **AURUM CLUB se conserva como concepto de comunidad y lista de interés.** El propietario aprecia los nombres Member / Reserve / Private, pero decidió posponer su lanzamiento. No mostrar niveles, numeración de membresía, cupo Founding, primeros 100, puntos, beneficios prometidos o pases activos. La sección actual invita a compartir el ritual y solo recoge nombre y email de prueba.
- **Wallet se implementará (Apple y Google) como pase de utilidad:** QR de retiro, aviso de pedido listo y repetir el último ritual. Se espera la respuesta de Apple antes de desarrollarlo. **Los textos ya están en versión de lanzamiento** (V10.15): «Únete y guárdanos en tu Wallet», bienvenida del Club con «Añadir a Apple Wallet / Google Wallet» y lo mismo en el comprobante. En la demo esos botones solo explican qué harán (`wallet-demo.js`). Antes de publicar: conectar los botones a los pases reales y sustituirlos por los distintivos oficiales de Apple y Google, que exigen sus guías de marca. **No anunciar descuentos ni beneficios hasta que el propietario defina uno concreto** (qué, condiciones, vigencia). El Club promete solo ser de los primeros en conocer nuevas bebidas, eventos «y lo que preparamos para los miembros» (V10.16). **Canal de esas novedades: email, decidido por el propietario (V10.17).** Al unirse, la persona acepta el aviso «Al unirte aceptas recibir emails…»; se guarda `email_consent_version` (`interes_local.EMAIL_CONSENT_VERSION`) y hay columna `unsubscribed_at` para registrar bajas. Pendiente al lanzar: contratar un servicio de email (como el de SMS, tras publicar) y que cada correo cumpla CAN-SPAM: remitente veraz, asunto no engañoso, dirección postal, enlace de baja que funcione y bajas atendidas en 10 días hábiles. **No** usar SMS (el programa aceptado es solo el aviso de pedido) **ni** notificaciones del pase de Wallet para promociones: las guías de Apple piden no usar los avisos de cambio del pase para comunicación de marketing o no crítica, y Google limita a 3 avisos por pase cada 24 h. En el pase, las novedades pueden ir en un campo que se actualiza sin aviso.
- **Coffee Cart aún no se revela.** La sección pública muestra una cubierta opaca independiente en SVG. No hay una fotografía del diseño escondida detrás de una capa de CSS. El archivo anterior de esta copia era un fondo provisional y su ruta se bloqueó desde el servidor actualizado. No colocar fotos confidenciales del carrito en los recursos públicos.
- **Eventos tiene dos entradas.** «Consultar mi evento»: nombre, email y ciudad obligatorios; tipo, fecha aproximada, invitados y nota opcionales. «Prefiero conocer la apertura»: solo nombre y email. No afirmar que una consulta confirma disponibilidad, precio o reserva.
- Los tres tipos de interés se guardan en una base local y aparecen en **Club y eventos**, debajo de la cola del mostrador. No se envían emails ni SMS.
- El idioma inicial es inglés, con cambio a español que se conserva en el navegador.
- **Tamaños, ingredientes y alérgenos no están confirmados.** Mantenerlos como pendientes, sin inferir recetas o alérgenos a partir del nombre de la bebida.
- El propietario aprobó el ajuste de caída, inclinación y tamaño del cuño realista. Conservar esa animación. Debe salir después de la confirmación del servidor y antes del comprobante con QR; nunca al añadir una bebida o revisar la bolsa. Una recarga no repite el sello.

## Cliente, aviso y recurrencia (V10.11)

- El pedido exige nombre y teléfono de EE. UU. La casilla de SMS va desmarcada por defecto; se guarda fecha y versión del texto aceptado (`clientes.CONSENT_VERSION`). Si cambia la redacción de la casilla, subir esa versión.
- Cada unidad puede llevar el nombre de otra persona («¿Para quién?»); lo vacío toma el nombre del comprador. Se ve en comprobante y mostrador.
- `avisos.py` decide el canal: Wallet si el cliente tiene el pase (cuando exista), SMS automático si hay proveedor (`AURUM_SMS_PROVIDER`), si no manual. Hoy solo funciona el manual: el mostrador abre Mensajes con el texto escrito. Sin consentimiento no hay aviso.
- Sello y comprobante usan el primer nombre. En la portada, quien vuelve en el mismo dispositivo ve su último ritual y puede repetirlo con los mismos nombres. Hay «Olvidar mis datos en este dispositivo».
- **En preparación (V10.12):** el mostrador tiene «Empezar preparación»; el comprobante muestra cuatro pasos (Recibido, En preparación, Listo, Entregado) y «Ana, tu ritual se está preparando».
- **Estoy aquí (V10.12):** botón en el comprobante hasta la entrega. Escribe `arrived_at` una sola vez (`/api/experiencia/llegue`). En el mostrador el ticket muestra «Ana llegó · hora» y quienes llegaron suben al principio de la cola, por hora de llegada.
- **Hora de recogida (V10.13):** sin lugar y sin opción de lugar (eventos y colaboraciones variables). El cliente elige «Lo antes posible» o una franja de 15 min de hoy o mañana. Horario, capacidad por franja, tiempo mínimo y días en `horario.py` (valores de demostración: 7:00–19:00, 8 bebidas por franja). El servidor revalida la franja al confirmar; si se llenó, la página recarga las opciones. Todas las horas se muestran en hora de California. El comprobante ofrece «Añadir a Calendario» (.ics sin lugar).
- **Mostrador (V10.13):** cada ticket muestra arriba la hora de recogida; la cola va primero por llegada y luego por hora; los pedidos con hora a más de 30 min pasan a «Programados más tarde».
- **Opinión de un toque (V10.13):** al entregar, el comprobante pregunta «¿Cómo estuvo tu Mont Blanc?» (volvería / bien / no + nota opcional). Si no respondió, la bienvenida de la portada pregunta una vez. Una opinión por pedido. El mostrador tiene «Opiniones» con resumen por bebida. No se pregunta por SMS: el programa aceptado es un mensaje por pedido.
- **Portabilidad (V10.13):** el QR se genera con `segno` (Python puro, `requirements.txt`) y se lee en el navegador (BarcodeDetector o `jsqr.js`). Ya no hay Swift; corre en macOS, Windows y Linux.
- **Pase de ejemplo en el Club (V10.14):** la sección del Club muestra cómo se verá el pase de utilidad en Wallet (aviso en pantalla de bloqueo, nombre, pedido, recogida, último ritual y QR), rotulado «Vista de ejemplo». Toma el nombre y el último ritual de quien vuelve en el mismo dispositivo. Sin logos de Apple ni Google y sin número de miembro.
- **Vista previa publicada:** `vista-previa/build.py` empaqueta la demo en un HTML con el servidor simulado en `mock.js`. Cualquier regla nueva del servidor debe replicarse en `mock.js`.
- El nombre en el vaso se escribe a mano a partir del ticket; no se imprime para no competir con el logo.
- La base guarda `modalidad` y `direccion_json` para la futura entrega a domicilio; no tienen pantalla.
- No contratar proveedor de SMS hasta tener servidor publicado, punto de recogida y fecha de lanzamiento.

## Privacidad y términos

`privacidad.html` y `terminos.html` (bilingües) cubren CalOPPA (incluida la declaración sobre «Do Not Track») y los requisitos de operadoras para SMS. No hay banner de cookies porque el sitio no usa analítica, publicidad ni rastreadores; si se añaden, actualizar la política y pedir consentimiento. Los datos entre corchetes los completa el propietario y un abogado debe revisarlo antes de publicar.

## Modo producción (V11.0)

Un solo código con dos modos (`configuracion.py`): `AURUM_MODO=demo` (por defecto, pago simulado, solo `127.0.0.1`) y `AURUM_MODO=produccion`.
- **Arranque seguro:** en producción el servidor se niega a arrancar si falta o es inválida alguna variable (dominio https, clave del mostrador, claves de Stripe) y dice cuál.
- **Dominio y seguridad:** solo atiende el host de `AURUM_PUBLIC_URL`; exige su origen en cada POST; cookies `Secure`; HSTS, `X-Frame-Options`, CSP `frame-ancestors`, `Permissions-Policy`; tiempo máximo por conexión. HTTPS lo pone Caddy (`despliegue/`).
- **Mostrador (V11.1, `acceso_mostrador.py`):** en producción se entra con contraseña (scrypt) + código TOTP de app autenticadora, de un solo uso. La primera configuración exige `AURUM_OWNER_KEY`; el secreto TOTP se guarda cifrado con Fernet (`cryptography`) con clave derivada de esa variable. Sesión por dispositivo con nombre (7 días, 24 h de inactividad), revocable una a una o todas; cookie `__Host-` Secure/HttpOnly/SameSite=Strict. Bloqueo: 5 fallos por dirección o 25 en total en 15 min. Registro de accesos. Ruta privada opcional `AURUM_RUTA_MOSTRADOR` (con ella `/panel.html` da 404). El enlace secreto antiguo (`#abrir=clave`) no existe en producción. Restablecer: `servidor.py RUNTIME PUERTO --restablecer-acceso`. Las secciones internas del panel no se muestran sin sesión. **Importante para quien edite:** los rechazos de acceso se capturan dentro de la transacción para que los intentos fallidos se guarden; si se capturan fuera, se deshacen y el bloqueo deja de funcionar (la prueba lo detecta).
- **Pago de la bolsa con Stripe Checkout** (`pago_bolsa.py`, librería oficial `stripe==16.0.0`): el pedido nace `pendiente`; el webhook firmado lo marca `pagado` solo si coinciden sesión, importe y moneda; `expirado` pide confirmar de nuevo; reembolso total bloquea la entrega. Idempotencia por pedido: reintentar no crea otro cobro. Un pedido no pagado no llega al mostrador, no tiene QR y no recibe sello; la página muestra «Confirmando tu pago…» hasta el webhook.
- **Textos:** `modo-real.js` sustituye en producción los avisos de demo por los de la tienda real.
- **Pruebas:** `pruebas/` (ver su LEEME). `stripe_falso.py` imita la API de Stripe; nada contacta a Stripe.
- **Despliegue:** `Dockerfile`, `despliegue/docker-compose.yml`, `despliegue/Caddyfile`, `.env.ejemplo`, `despliegue/respaldo.py`, `despliegue/DESPLIEGUE.md`.
- **Decisión técnica:** se mantiene el servidor HTTP de la librería estándar de Python detrás de Caddy (que maneja HTTPS, compresión y límites). Es suficiente para el volumen inicial (decenas de pedidos al día). Migrar a un framework web se hará al extraer el motor para clientes.
- **Protección contra abuso (V11.2, `limites.py`):** por dirección (huella cifrada, no la IP): 6 pedidos en 10 min y 30 al día; 2 pagos abiertos a la vez; 5 registros del Club o consultas por hora y 20 al día; 30 acciones del cliente («Estoy aquí», opinión) en 10 min. Totales globales como respaldo. Los pedidos sin pagar nunca retienen más de la mitad de una franja (`horario.PENDING_SHARE`); contrapartida aceptada: si muchos pagos abiertos se completan a la vez, una franja puede pasar su capacidad hasta en un 50 %. Trampa invisible para robots en los formularios (campo `sitio_web`). Un email repetido responde igual que uno nuevo (no revela si ya está registrado). Respuesta 429 con `Retry-After`. En la demo local, solo con `AURUM_LIMITES=1`.
- **CSS limpiado (V11.2):** 277 selectores y 273 reglas sin uso, y 32 declaraciones pisadas, eliminados (143 KB → 119 KB; `aurum-base.css` −31 %). 30 capturas en 3 tamaños idénticas antes y después. La estructura por capas (base + v110 + club…) se mantiene; reorganizarla en un sistema de diseño con variables se hará al poner las fuentes de la marca y extraer el motor. Herramientas en `pruebas/` (capturas, comparación, limpiador).
- **Error corregido (V11.3):** el acceso al mostrador respondía antes de confirmar la transacción; una petición inmediata podía ver una sesión recién cerrada todavía válida. Ahora `counter_access` guarda primero y responde después. Regla para quien edite: **una respuesta de éxito que depende de algo escrito debe enviarse fuera del bloque `with database(write=True)`**.
- **Tipografía (V11.3, decisión del propietario: «tú dime»):** titulares Cormorant Garamond, texto Montserrat (la del manual). Desire queda fuera mientras no se confirme su licencia web; Playfair Display se descartó por ser de plantilla. Ambas con licencia SIL OFL, alojadas en `assets/fuentes/` (latín, variables) y declaradas en `fuentes.css`, que carga primero en cada página. Todo el CSS usa `var(--font-display)` y `var(--font-text)`: cambiar la tipografía del sitio es cambiar esas dos variables. `size-adjust` (107 % y 95 %) conserva proporciones y saltos de línea; números de altura completa forzados (`lnum`) porque los de estilo antiguo hacían que «$5.50» se leyera «$5.5o».
- **Paleta (decisión del propietario):** manda la de la página (granate, verde oscuro, dorado), no la del manual (crema #F6E9D9, ceniza #F7F7F7, negro, rosa #E5C2BE, salvia #85A485). **Hay que actualizar el manual de marca.**
- **Carta (V11.4, decisión del propietario): menú de lanzamiento V4 completo.** Mont Blanc, Saffron Latte (antes 24K Latte), Einspanner (12 oz), Masala Chai Mexican/Coconut e Iced Latte (12 y 16 oz), Americano (12 oz, sin ficha en el V4: confirmar tamaño y si es frío). El Coconut Mint Cooler sale. Todas con hielo. Tarjetas = productos; lo que se cobra = combinación (`chai-coco-16`, `latte-12`…), misma clave en `experiencia_pedidos.py`, `coleccion.js`, `cliente.js` y `vista-previa/mock.js`.
- **Precios: de muestra** (V4 dice «por definir»): $5.50 · $6.50 · $5.50 · chai $5.00/$5.75 · latte $4.75/$5.50 · americano $3.75. **Bloquean el cobro real.**
- **Alérgenos: deducidos de las recetas de prueba** (leche en todas salvo Americano; coco en el Chai Coconut). La página muestra «en verificación» mientras `alergenos_verificados=False`. Falta confirmar con las etiquetas de Torani Dark Chocolate, TAZO Classic Chai, Monin Vanilla y Monin chocolate.
- **Cancelaciones y reembolsos (V11.5, `reembolsos.py`; decisión del propietario, la regla de cancelar la recomendé yo):**
  - Cancelar desde la página del pedido con reembolso completo hasta que empiece la preparación; si eligió hora, además hasta 15 min antes de esa hora. Con «lo antes posible» no hay corte por hora (cerraría la cancelación al instante).
  - Pedido no recogido: se guarda hasta el cierre del día de su recogida (`horario.closing_ms`); después «No recogido», sin reembolso.
  - Bebida que sale mal: el cliente elige rehacer (no se registra nada) o el reembolso de esa bebida; el mostrador reembolsa una unidad a la vez desde «Problema con una bebida». Si se reembolsa todo antes de entregar, el pedido se cierra.
  - En producción los reembolsos van a Stripe (`pago_bolsa.refund`, con clave de idempotencia); en la demo son simulados. Tabla `refunds` como registro. Términos ya redactados en ES/EN.
- **Correcciones pendientes en el documento del menú V4:** la ficha del Masala Chai Mexican no incluye el chocolate Monin (el propietario confirmó que lo lleva; falta la cantidad); el título «The First Five» lista 6 bebidas.

## Pago y alcance

El recorrido de la bolsa completa usa **pago simulado**, indicado en la pantalla. Secuencia actual: carta → bolsa → revisión → confirmar y simular pago → respuesta confirmada del servidor → sello → comprobante con QR → Listo → Entregado.

La bolsa completa ya está conectada a Stripe en modo producción (V11.0), probada con un Stripe falso local; falta probarla con la cuenta real de AURUM en modo `sk_test_`. El piloto antiguo de una bebida (`stripe_piloto.py`, vía Stripe CLI) queda solo como referencia y no se usa en producción.

Al conectar el pago real, la confirmación visual y el QR deben depender de una confirmación de pago verificada en servidor, con sus reintentos y reembolsos. La posesión de un QR nunca debe permitir modificar un pedido sin sesión de personal autorizada. Los tiempos se escriben en el servidor y se conservan al repetir acciones.

No aceptar pago al recoger. No añadir varios usuarios de personal, fidelidad, niveles, recepción pública ni producción en esta etapa. Wallet espera la respuesta de Apple. Cualquier conexión o despliegue externo requiere autorización del propietario.

## Archivos principales

| Archivo en `AURUM_Demo/` | Función |
| --- | --- |
| `index.html` | Página, Club y formularios de eventos |
| `aurum-base.css`, `aurum-v110.css`, `club.css`, `invitaciones.css` | Estilos y adaptación de tamaños |
| `coleccion.js`, `experiencia-home.js` | Carta, bolsa y navegación al pedido |
| `idioma.js` | Traducción local ES/EN |
| `clientes.py`, `avisos.py`, `cliente.js` | Datos del cliente y consentimiento, aviso de pedido listo, datos guardados en el dispositivo |
| `privacidad.html`, `terminos.html`, `legal.css` | Política de privacidad y términos de SMS y pedidos |
| `invitaciones.js` | Interés del Club, consulta de evento y lista de apertura |
| `interes_local.py` | Validación y esquema de los registros locales |
| `consultas-panel.js`, `panel.html`, `demo.js` | Mostrador y consulta de registros |
| `experiencia.html`, `experiencia.js`, `experiencia.css` | Revisión, sello y comprobante con QR |
| `experiencia_pedidos.py`, `servidor.py` | Catálogo de prueba, API y transiciones |
| `assets/coffee-cart-cubierto.svg` | Cubierta gráfica del Coffee Cart, sin imagen oculta |
| `assets/cuno-vista-superior.png`, `assets/sello-confirmacion.jpg` | Cuño y marca aprobados |
| `GUIA_DEMO.md` | Instrucciones y contexto técnico; algunas secciones posteriores describen exploraciones previas |
| `supabase-propuesto.sql` | Propuesta previa, aún no aplicada a Supabase ni PostgreSQL |

`club_local.py` y `/api/club/*` conservan compatibilidad con los registros simulados anteriores. La página actual utiliza `invitaciones.js` y `/api/interes/*`, no el antiguo registro numerado de membresías. No reactivar los niveles a partir de esos archivos históricos.

## Ejecutar la demo

En macOS, con Python 3 y las herramientas de desarrollo de Apple que incluyen `swiftc`:

```sh
cd AURUM_Demo
./iniciar-experiencia.sh
```

Abrir `http://127.0.0.1:8773/` y `http://127.0.0.1:8773/panel.html`. Si el puerto está ocupado, usar `./iniciar-experiencia.sh 8780` y sustituir el puerto en las direcciones. La API y los formularios necesitan este servidor; abrir el HTML como archivo no ofrece el recorrido completo. El generador/lector de QR usa los frameworks de macOS; no se ha preparado una alternativa para otros sistemas.

El servidor escucha solo en loopback. El mostrador inicia una sesión simulada al abrirse. Esto sirve para probar en este equipo, no acredita autenticación lista para Internet. El ZIP empieza sin datos guardados; el arranque crea `.runtime-experiencia/`. Probar con datos ficticios.

## Verificado en V10.11

- API: rechazo sin cliente, con teléfono o nombre inválidos y con más nombres que bebidas; reintento conserva el pedido original; aviso solo con pedido listo, sin entregar y con consentimiento; teléfono enmascarado para el cliente y completo en el mostrador.
- Navegador: bolsa → validación → datos y «¿Para quién?» → sello con nombre → mostrador (Listo, Avisar) → entrega por QR → bienvenida en la portada → repetir ritual con los mismos nombres. Sin errores de JavaScript. Escritorio 1280 px y teléfono 390 px, en español e inglés.
- axe (WCAG 2 A/AA) sin fallos en portada, revisión, comprobante, privacidad y términos.
- El QR se probó con un sustituto en Python en Linux; en macOS sigue usando `qr.swift`. No se probó Safari/iOS ni el envío real del SMS desde Mensajes.

## Verificado en V10.10

- En navegador: registro del interés del Club, consulta de un evento y lista de apertura; confirmación, recuperación al recargar y aparición de los tres en el panel.
- Vista estrecha de teléfono y escritorio de 1280 px, formularios sin desbordes, cambio ES/EN y campos de evento ocultos y desactivados al elegir la lista de apertura.
- Pruebas locales con base temporal: validación de datos, rechazo de consultas de contactos sin sesión, rechazo de envíos desde otra procedencia, seis solicitudes simultáneas con una sola alta, reintentos con referencia y hora originales, duplicados de email en listas y cubierta sin fotografía subyacente.
- Regresión de pedidos: precios calculados por el servidor, QR desconocido y prematuro, permisos, registro concurrente, Listo y entrega repetidos sin cambiar horas.
- Los cuatro pedidos que existían al iniciar este ajuste se conservaron. No se incluyen en el paquete.
- No se ha probado la cámara física, recepción de correo, pago real de la bolsa completa ni instalación de Wallet.

## Contenido del ZIP

`AURUM_Demo/` contiene fuentes y recursos. `Vistas/` contiene capturas actuales sin datos personales. `LEER_PRIMERO_CLAUDE.md` es este contexto y `Verificacion.json` resume las comprobaciones. No se incluyen bases de datos, claves, certificados privados, sesiones, pedidos ni contactos guardados.

El siguiente trabajo debe partir de estas decisiones vigentes y de las capturas incluidas, manteniendo la revisión en local hasta contar con autorización para conectar servicios externos.
