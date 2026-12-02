# Santevani Specialty Coffee V10.10 · Pedidos simulados

## SANTEVANI CLUB y Coffee Cart · versión actual del 6 de noviembre

**SANTEVANI CLUB se presenta como comunidad y lista de interés.** Se retiraron de la experiencia pública Member / Reserve / Private, la numeración, el contador Founding y la promesa de primeros 100. Los niveles se conservan como una idea futura; no están lanzados. No se activan puntos, recompensas ni Wallet. El formulario actual solo pide nombre y email. Guarda un interés de demostración, no una membresía.

**Coffee Cart tiene consulta y lista de apertura.** «Consultar mi evento» abre nombre, email y ciudad obligatorios, con tipo, fecha, invitados y nota opcionales. «Prefiero conocer la apertura» solo pide nombre y email. Cambiar entre opciones oculta y desactiva los campos que no hacen falta. Las confirmaciones no prometen reserva, precio, disponibilidad ni envío de correo.

Las tres clases de registro se guardan en `interest_requests` de SQLite. El panel local muestra **Club y eventos**, bajo la cola de pedidos. La consulta de contactos exige la sesión del mostrador; los endpoints públicos solo devuelven referencia, tipo y hora, nunca datos de contacto. Cada envío lógico usa un UUID que conserva el resultado y la hora al reintentar, incluso en concurrencia. Club y lista de apertura evitan repetir el mismo email. Una consulta nueva de evento se crea con «Crear otra consulta». No hay conexión de correo ni recepción pública: usa datos ficticios para probar.

Se conserva la base anterior, incluidos pedidos y los antiguos registros simulados del Club. Esos registros antiguos no se convierten automáticamente en inscripciones a la nueva lista. `club_local.py` y las rutas `/api/club/*` son compatibilidad de la demo previa; la página actual usa `invitaciones.js` y `/api/interes/*`.

La imagen del carrito se sustituye por **`assets/coffee-cart-cubierto.svg`**, una cubierta gráfica opaca independiente. No hay una fotografía del diseño cargada debajo. La ruta antigua `assets/foto-carrito-eventos.jpg` se rechaza desde el servidor actualizado, aunque el archivo de origen de esta copia era un fondo provisional. No colocar fotos confidenciales del carrito en `assets/`: cuando se revele, se sustituirá expresamente la cubierta.

El idioma inicial es inglés. **ES / EN** cambia la página pública, las fichas, la bolsa, los formularios y el comprobante. Se conserva la preferencia en el navegador. Tamaños, ingredientes y alérgenos siguen pendientes por decisión del propietario. Las demás fotos mantienen sus espacios provisionales y los importes son ficticios.

Se mantiene **revisión → confirmar y simular pago → confirmación del servidor → sello de la cabra → comprobante con QR**. El sello no sale al añadir a la bolsa, revisar, fallar la solicitud o recargar el comprobante. La bolsa completa aún no está conectada a Stripe. Wallet continúa en pausa.

Se probaron registro y recuperación de interés del Club, consulta de evento y lista de apertura; aparición de los tres en el panel, cambio entre formularios, inglés/español, validaciones, permisos, rechazo de otra procedencia, duplicados y reintentos concurrentes. El recorrido de pedidos y QR sigue pasando sus pruebas. Los pedidos existentes conservaron sus datos y horas.

El proyecto sigue local. Para publicar los formularios habrá que autorizar alojamiento y recepción de solicitudes, elegir cómo responderlas y conectar el correo si se desea. No se han realizado esas conexiones ni ningún despliegue.

## Experiencia del cliente · versión actual del 6 de noviembre

**Wallet está en pausa.** El recorrido principal se prueba desde [la página de Santevani](http://127.0.0.1:8773/). Esta versión reúne la carta y la bolsa con la revisión, confirmación y seguimiento del pedido, sin cobros ni conexiones externas. El recorrido anterior del pase se conserva como referencia y no es la entrada principal.

Abre la demo desde esa dirección local. La vista previa del archivo `experiencia.html` no dispone de la API de pedidos: ahora muestra **Abrir la experiencia local** para llevarte a la revisión que funciona. El servidor debe estar encendido.

1. Explora las bebidas, elige cantidades y añádelas a la bolsa. Puedes combinar las cuatro bebidas de la carta, hasta ocho unidades de cada una. Las fotos siguen como espacios provisionales.
2. Pulsa **Revisar mi pedido**. La selección se conserva al recargar y al volver con **Modificar**. Los importes son ficticios en USD.
3. Pulsa **Confirmar y simular pago** (o **Confirm & simulate payment** en inglés). El servidor calcula el importe, registra un pedido y muestra el sello aprobado. Aparecen la referencia, el resumen y el QR de retiro. Abrir o recargar esta confirmación conserva el pedido.
4. En [el mostrador local](http://127.0.0.1:8773/panel.html), pulsa **Listo**. La página del cliente se actualiza automáticamente mientras está abierta y visible.
5. Lee el QR con el lector, cámara o imagen del mostrador para entregar. La página del cliente muestra **Entregado** y deja de ofrecer el QR como acción de retiro. El historial del mostrador conserva los dos tiempos.

**Ver mi pedido**, en la cabecera de la carta, recupera el último comprobante de este navegador. Una desconexión muestra un aviso y conserva el pedido; al volver la conexión se recupera automáticamente. Si falla la imagen del QR, se ofrece **Volver a cargar QR**. El escaneo antes de Listo o de un QR desconocido no cambia el pedido. Los reintentos del registro, Listo y entrega conservan los datos originales.

Para iniciar esta versión, ejecuta `./iniciar-experiencia.sh` en la carpeta `AURUM_Demo` y abre `http://127.0.0.1:8773/`. Usa una base independiente en `.runtime-experiencia` y una sesión simulada de mostrador, exclusivamente en este equipo. El servidor de esta prueba no acepta conexiones desde otro dispositivo. La selección queda en el almacenamiento local del navegador y los pedidos en SQLite. No lleva claves, certificados ni pedidos del piloto en el ZIP.

Verificado: recorrido en navegador de carta a entrega con dos Mont Blanc y un 24K Latte, modificación y recarga de la bolsa, recuperación del comprobante, desconexión y reconexión, actualización de Listo, entrega y escaneo repetido. Se comprobó la vista de 390 px, sin desbordes, y la bolsa vacía. Las pruebas locales con base temporal verifican precios calculados en servidor, cantidades y catálogo válidos, seis registros simultáneos que crean un solo pedido, permisos del mostrador, QR prematuro y desconocido, Listo y entrega idempotentes. La cámara física queda pendiente de probar.

**Para conectar la operación real:** acordar precios e información de retiro, sustituir las fotos y conectar la bolsa de varias bebidas al pago por adelantado de Stripe con confirmación desde el servidor. El piloto previo del puerto 8771 sigue limitado a una bebida por pedido y no se amplió ni recibió pagos nuevos en este ajuste. Antes de publicar falta validar el recorrido completo con pagos y reembolsos de prueba y el acceso privado del propietario en el alojamiento elegido. Cualquier conexión o despliegue externo requiere autorización. Wallet permanece pendiente de una decisión separada.

## Recorrido visual del pedido y del pase

Abre [Recorrido del pedido y pase](http://127.0.0.1:8772/recorrido.html). Reúne la vista del cliente y tu mostrador en una sola página. Esta prueba usa su propia base de datos, importes ficticios y ninguna conexión a Stripe o Apple.

1. Elige una bebida y pulsa **Confirmar pedido de prueba**. Aparece el pase con su número y QR real.
2. En **Tu mostrador**, pulsa **Listo**. El pase cambia a **Listo para recoger** y muestra el aviso del pedido.
3. Pulsa **Escanear QR del pase**. El botón carga y decodifica la imagen visible del QR, registra la entrega y actualiza el pase. No necesitas descargar ni cargar archivos.

**Ver detalles** muestra las horas del pedido, listo y entrega. El mostrador conserva por separado el tiempo hasta listo y hasta entrega. **Crear otro pedido** permite repetir el recorrido. En teléfono puedes alternar las vistas con **Ver mi pase** e **Ir al mostrador**.

Escanear antes de Listo muestra **El pedido aún no está listo** sin registrar la entrega en este recorrido. Un QR desconocido o ilegible conserva los datos. Repetir el registro, Listo o la entrega conserva el pedido y sus horas. También se pueden probar cámara e imagen desde la opción desplegable del lector.

Si se detuvo el servidor, ejecuta `./iniciar-recorrido.sh` en la carpeta de la demo. Usa `.runtime-recorrido` como base separada; puedes cambiar el puerto con `./iniciar-recorrido.sh 8773`. Esta vista incluye una sesión simulada de mostrador y solo escucha en el equipo local.

La composición del pase usa la referencia granate, verde botella, toldo y sello dorado, con los datos vivos del pedido. Es una vista web para revisar el recorrido y el diseño. La plantilla de emisión incluye imágenes a 1×, 2× y 3×, estilo Poster Generic y alternativa Generic; Apple decide la distribución nativa según la versión de iOS. La instalación real en Wallet, sus actualizaciones y las notificaciones siguen pendientes del certificado de Santevani y una prueba en iPhone. [Diseño de pases de Apple](https://developer.apple.com/documentation/walletpasses/creating-a-poster-generic-pass).

Verificación del 5 de noviembre: recorrido en navegador, vista de teléfono de 390 px sin desbordes, QR generado y leído, aviso de Listo, detalle de horas y entrega. Pruebas locales con base temporal: QR desconocido, ilegible y prematuro, permisos de mostrador, reintentos concurrentes y conservación de horas. Se verificó además la integridad y firma del paquete con certificados de ensayo; esto no acredita instalación en Apple Wallet. La cámara física queda pendiente de probar.

## Abrir la demo

- [Pedido simulado](http://127.0.0.1:8770/pedido.html)
- [Panel interno](http://127.0.0.1:8770/panel.html)
- [Experiencia V10.10](http://127.0.0.1:8770/)

Si el servidor se detuvo, descomprime el ZIP y ejecuta `./iniciar.sh` desde la carpeta `AURUM_Demo` en Terminal. Requiere Python 3 y la dependencia de `requirements.txt` (`python3 -m pip install -r requirements.txt`). Funciona en macOS, Windows y Linux; el QR se genera en Python y se lee en el navegador del mostrador. El servidor escucha en `127.0.0.1`. Deténlo con Control+C. Si el puerto está ocupado, ejecuta `./iniciar.sh 8771` y usa ese puerto en las tres direcciones.

SQLite guarda los pedidos en `.runtime/pedidos.sqlite3` por defecto. Para iniciar otra prueba con base vacía, usa `AURUM_RUNTIME="$PWD/.otra-prueba" ./iniciar.sh 8771`. La sesión simulada del panel se emite al abrirlo. La demo se limita al equipo local y simula la autorización de personal sin pedir credenciales.

## Acceso del propietario

El mostrador conectado a Stripe se usa desde tus dispositivos autorizados. Abre el enlace privado una vez y deja el mostrador abierto en el iPad, teléfono o navegador que vayas a usar. La sesión dura siete días. Toca **Listo** al terminar la bebida y escanea el QR al entregarla. **Cerrar mostrador** retira el acceso de ese dispositivo. Guarda el enlace privado fuera de la página del cliente.

El servidor activa esta protección al recibir `AURUM_OWNER_KEY`, una clave aleatoria de al menos 43 caracteres. El enlace usa `panel.html#abrir=CLAVE_PRIVADA`. El navegador intercambia la clave por una cookie HttpOnly y retira la clave de la barra de direcciones. La clave queda en el servidor. Al rotarla, las sesiones anteriores dejan de tener acceso. La demo del puerto 8770 conserva la sesión local simulada.

## Pase del pedido para Apple Wallet

El pase corresponde al pedido y contiene el mismo token opaco del QR del comprobante. El cliente podrá pulsar **Añadir a Apple Wallet** después de confirmarse el pedido. El escaneo desde tu mostrador registra la entrega. Un reembolso total bloquea el QR aunque el cliente conserve un pase guardado.

Al tocar **Listo**, el servidor registra la hora y prepara una única solicitud de aviso en la misma transacción. Repetir la acción conserva la hora y la solicitud original. El mensaje propuesto es «Tu bebida está lista», con el número del pedido y la indicación de mostrar el QR. Para pedidos de varias bebidas usa «Tu pedido está listo». El comprobante abierto en la web consulta el estado cada cinco segundos y muestra el aviso al estar listo.

La notificación en la pantalla bloqueada del iPhone sigue pendiente. Además de la cuenta y el certificado de Apple, hay que conectar el servicio de registro y actualización de pases y el envío por APNs. El emisor actual prepara el campo `changeMessage` cuando el pedido está listo. Las solicitudes locales quedan en `wallet_ready_notices` con estado `pending_activation`. Cancelar o entregar el pedido las deja en `superseded` para evitar avisos atrasados. Una descarga nueva del pase refleja el estado actual. El pase ya guardado necesita el servicio de actualizaciones para cambiar automáticamente.

La emisión está implementada y pendiente del certificado de Santevani. Antes de habilitarla, verificar el Pass Type ID, Team ID, certificado de firma, clave privada y certificado intermedio WWDR de Apple. Instalar una prueba en un iPhone y recorrer pedido, guardado, escaneo y repetición. Los certificados de ensayo locales no acreditan compatibilidad con Apple Wallet.

Configura `AURUM_WALLET_CONFIG` con la ruta de un JSON privado, fuera de la carpeta de la web. Debe contener `pass_type_identifier`, `team_identifier`, `certificate`, `private_key` y `wwdr_certificate`. Las rutas de archivos PEM se resuelven desde ese JSON. Si la clave está cifrada, añadir `password_file` con la ruta del archivo privado de contraseña. La configuración y los certificados se validan al arrancar. El botón de Wallet se ofrece al tener el emisor configurado. Requiere autorización para configurar el emisor de Santevani y publicar una prueba privada accesible desde el iPhone.

## Sustituir las fotos

Los espacios de las escenas, la carta y el carrito tienen fondos provisionales. Guarda las fotos finales en `assets/` como JPG con los mismos nombres y recarga la página. Cada foto de bebida se reutiliza en el carrusel, la ficha y la bolsa. Los recuadros conservan su tamaño y recortan la foto para encajar. Conviene centrar el sujeto.

| Espacio | Archivo |
| --- | --- |
| Escenas, de izquierda a derecha y de arriba abajo | `foto-escena-01.jpg` a `foto-escena-04.jpg` |
| Mont Blanc | `foto-mont-blanc.jpg` |
| 24K Latte | `foto-24k-latte.jpg` |
| Einspanner | `foto-einspanner.jpg` |
| Coconut Mint Cooler | `foto-coconut-mint-cooler.jpg` |
| Coffee Cart, aún sin revelar | `coffee-cart-cubierto.svg` · mantener la cubierta |

La primera escena se oculta en pantallas pequeñas como parte de la composición original. La apertura conserva el video y sus pósteres. El sello forma parte de la confirmación original.

## Recorrido manual

1. En **Pedido simulado**, elige una bebida, registra el pedido y pulsa **Descargar QR (PNG)**. Desde la experiencia original también puedes abrir la demo con el enlace que aparece al revisar una selección. La demo usa una carta fija de prueba.
2. Abre **Panel interno** y carga el PNG antes de marcar el pedido. Debe aparecer «El pedido aún no está listo». Si el pedido se creó después de abrir el panel, pulsa **Actualizar**.
3. Pulsa **Marcar como Listo** en el pedido correspondiente. Comprueba el primer tiempo. Pulsa **Repetir marcado** y verifica que conserva la hora.
4. Carga otra vez el PNG, verifica el número de pedido y pulsa **Confirmar entrega**. Comprueba el estado **Entregado** y ambos tiempos. El panel también admite capturar una imagen de cámara.
5. Carga nuevamente el mismo PNG para ver «Este pedido ya fue entregado». Prueba `qr-desconocido.png`, incluido en el ZIP. El panel debe indicar «QR desconocido» sin modificar la cola. Un PNG o JPG sin QR debe indicar que el código no se pudo leer.
6. En la misma pestaña de pedido pulsa **Repetir registro** o recarga. Se recupera el pedido original con el mismo número, hora y QR. **Preparar otro pedido** genera una nueva clave al registrar.

Las horas las escribe el servidor local. El QR codifica solo el token aleatorio. Leer una imagen consulta el estado. Confirmar la entrega es otra acción y requiere una sesión del panel además del token.

## Inspección y verificación

Se revisaron el LEEME original, el HTML con sus scripts inline, el JavaScript externo, los recursos y el manifiesto original. Los 17 archivos de la carpeta coincidían byte por byte con el ZIP de origen. El sitio es estático y no se encontró configuración de Supabase. La copia conserva su flujo de selección y añade un enlace a la demo. El manifiesto original documenta la revisión de origen.

En el navegador se probó el registro, la descarga del PNG, su carga prematura, el marcado como Listo, la entrega tras volver a cargarlo, los tiempos separados y la recuperación del registro tras recargar. Por HTTP se comprobaron también el QR desconocido, la imagen ilegible, la entrega prematura, el rechazo de una entrega sin sesión simulada y la conservación del pedido y sus horas bajo reintentos secuenciales y concurrentes. La captura por cámara queda por probar con hardware.

## Conexión futura a Supabase de pruebas

El SQL propuesto documenta el flujo original de **Listo** y confirmación. Para conectar el mostrador actual, adaptar la preparación opcional y el escaneo directo, con un único propietario autorizado. Verificar en cada operación los permisos del propietario. Los dispositivos que dejes abiertos usarán tu sesión.

1. Con autorización, identificar el proyecto de pruebas y verificar sus ajustes de Auth, Data API y esquemas expuestos. Aplicar [supabase-propuesto.sql](supabase-propuesto.sql) como migración después de revisarlo. Dejar `aurum_private` fuera de los esquemas expuestos. El SQL propuesto todavía no se ha ejecutado contra PostgreSQL ni Supabase.
2. Crear una cuenta del propietario con Supabase Auth y autorizarla en `aurum_private.staff` mediante un rol administrativo. Mantener los secretos en el servidor. El backend de pruebas debe validar la sesión y llamar a las RPC con el JWT del personal para que se apliquen sus permisos. El flujo conectado de esta fase será de uso interno y con pedidos simulados.
3. Conectar registro a `aurum_register` con una clave UUID por intento lógico y conservarla al reintentar. Conectar la cola a `aurum_list` y las acciones a `aurum_process`. Usar el ID para `ready` y el token del QR para `scan` y `deliver`. Mostrar el resultado de la lectura y pedir confirmación separada para entregar. Las horas, los bloqueos de fila y las transiciones los gestiona PostgreSQL.
4. Probar con la sesión del propietario, sin sesión y con permisos revocados. Comprobar que las operaciones y la lectura de pedidos quedan restringidas al personal, que el acceso directo de escritura a las tablas se deniega y que un token sin sesión es insuficiente. Retirar la membresía y repetir con el mismo JWT. Probar los casos del recorrido, solicitudes concurrentes con la misma clave y dos entregas simultáneas. Comparar el ID, token y marcas de tiempo de las respuestas. Revisar los asesores de seguridad del proyecto de pruebas.

Referencias de diseño. [RLS en Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security) y [permisos de la Data API](https://supabase.com/docs/guides/api/securing-your-api).
