(() => {
  'use strict';
  const dictionary = {
    'Ir a las bebidas':'Skip to drinks','SANTEVANI, inicio':'SANTEVANI, home','Bebidas':'Drinks','Eventos':'Events','Inicio':'Home',
    'BEBIDAS':'DRINKS','EVENTOS':'EVENTS','INICIO':'HOME','Cambiar idioma':'Switch language','Abrir menú':'Open menu','Cerrar menú':'Close menu',
    'Navegación principal':'Main navigation','Menú móvil':'Mobile menu','Ver bebidas elegidas':'View selected drinks',
    'Explorar bebidas':'Explore drinks','EXPLORAR BEBIDAS':'EXPLORE DRINKS','Nuestras bebidas':'Our drinks',
    'Apertura visual de Santevani':'Santevani opening film','Escenas lifestyle de Santevani':'Santevani lifestyle scenes',
    'Explorar bebidas de Santevani':'Explore Santevani drinks','Navegar entre bebidas':'Browse drinks','Bebida anterior':'Previous drink','Siguiente bebida':'Next drink',
    'Bebidas; desliza a izquierda o derecha':'Drinks; swipe left or right','Posición en la colección':'Position in collection','carrusel':'carousel',
    'DESLIZA PARA DESCUBRIR':'SWIPE TO DISCOVER','Reproducir animación de apertura':'Play opening film','Pausar animación de apertura':'Pause opening film',
    'Repetir animación de apertura':'Replay opening film','Reproducir':'Play','Pausar':'Pause','Continúa el ritual.':'Continue the ritual.',
    'Esto no':'You didn’t','lo empezaste tú.':'start this.','Lo heredaste.':'You inherited it.',
    'Un mismo gesto de hospitalidad pasa entre distintas manos hasta llegar al vaso Santevani en Los Ángeles. La animación dura seis segundos. Puedes explorar las bebidas en cualquier momento.':'A gesture of hospitality passes from hand to hand, ending with an Santevani cup in Los Angeles. The film lasts six seconds. You can explore the drinks at any time.',
    'Conocer bebida':'Discover drink','Cerrar y volver a las bebidas':'Close and return to drinks','THE COLLECTION':'THE COLLECTION',
    'LA COLECCIÓN':'THE COLLECTION','SIGNATURE Nº 01':'SIGNATURE Nº 01','RECETA':'RECIPE','CANTIDAD':'QUANTITY','RECETA ORIGINAL':'ORIGINAL RECIPE',
    'Original Santevani':'Santevani original','Disminuir cantidad':'Decrease quantity','Aumentar cantidad':'Increase quantity','Añadir al pedido':'Add to order',
    'Tamaño':'Size','Ingredientes':'Ingredients','Alérgenos':'Allergens','Por definir':'To be defined','Receta por confirmar':'Recipe to be confirmed','Información por confirmar':'Information to be confirmed',
    'Chocolate intenso, espuma suave y cacao.':'Deep chocolate, soft foam and cocoa.','Azafrán, miel floral y espuma cremosa.':'Saffron, floral honey and creamy foam.',
    'Espresso intenso cubierto de crema ligera.':'Intense espresso topped with light cream.','Coco fresco, menta y notas cítricas.':'Fresh coconut, mint and citrus notes.',
    'PEDIDO DE PRUEBA · SIN COBROS':'TEST ORDER · NO CHARGE','Prueba el recorrido · Importes ficticios, sin cobros':'Try the experience · Sample prices, no charge',
    'Revisar bebidas elegidas':'Review selected drinks','Cerrar selección':'Close selection','Tus bebidas':'Your drinks','TU PEDIDO':'YOUR ORDER',
    'La colección que elegiste.':'The collection you chose.','LA SELECCIÓN':'YOUR SELECTION','TOTAL DE BEBIDAS':'TOTAL DRINKS',
    'No hay bebidas seleccionadas.':'No drinks selected yet.','Explora la colección para empezar.':'Explore the collection to begin.',
    'Empieza por descubrir una bebida.':'Start by discovering a drink.','Una bebida elegida.':'One drink selected.','Quitar':'Remove',
    'Revisar mi pedido ↗':'Review my order ↗','Ver mi pedido':'View my order','VER MI PEDIDO':'VIEW MY ORDER','Modificar selección':'Edit selection',
    'Volver a las bebidas':'Back to drinks','Bebida añadida.':'Drink added.','Total de prueba':'Test total','DEMO LOCAL · IMPORTES FICTICIOS':'LOCAL DEMO · SAMPLE PRICES',
    'Revisa las cantidades antes de continuar. Esta prueba no realiza cobros.':'Check quantities before continuing. This demo does not charge you.',
    'Experiencia local de prueba · Sin cobros.':'Local demo experience · No charge.','Prototipo visual · Sin compras ni registros activos.':'Visual prototype · No live orders or registrations.',
    'Carrito Santevani para eventos':'Santevani Coffee Cart for events','El carrito de Santevani para eventos privados.':'The Santevani coffee cart for private events.',
    'EN DESARROLLO':'IN DEVELOPMENT','Sin reservas todavía':'Bookings are not open yet','CONOCER EL COFFEE CART':'DISCOVER THE COFFEE CART',
    'Cerrar ventana':'Close window','Eventos.':'Events.','REGISTRO PRÓXIMAMENTE':'REGISTRATION COMING SOON',
    'El carrito Santevani sigue en desarrollo. La lista de espera estará disponible más adelante.':'The Santevani Coffee Cart is in development. The waiting list will open later.',
    'La lista de espera todavía no recibe correos. Compartiremos la apertura cuando el servicio esté preparado.':'The waiting list is not accepting emails yet. We will announce when bookings open.',
    'VISTA PREVIA · INSCRIPCIONES AÚN NO DISPONIBLES':'PREVIEW · REGISTRATION NOT OPEN YET','Conocer el estado de la futura lista de espera':'View the upcoming Coffee Cart service',
    'Unirse a Santevani CLUB':'Join Santevani CLUB','Unirse a Santevani CLUB ↗':'Join Santevani CLUB ↗','Tu número':'Your number','te está esperando.':'is waiting.',
    'Un número propio. Un ritual compartido. Los primeros 100 miembros de cada región formarán la edición Founding.':'A number of your own. A ritual we share. The first 100 members in each region will form the Founding edition.',
    'REGISTROS FOUNDING · DEMO LOCAL':'FOUNDING REGISTRATIONS · LOCAL DEMO','Prueba el registro local. Wallet, puntos y recompensas están pendientes de activar.':'Try local registration. Wallet, points and rewards are planned for a later stage.',
    'Presentación del Club':'Club presentation','UN NÚMERO PROPIO':'YOUR OWN NUMBER','Referencia visual · Membresía de prueba':'Visual preview · Demo membership',
    'Etapas del Club':'Club stages','Tu lugar en Santevani.':'Your place at Santevani.','Beneficios por definir.':'Benefits to be defined.','Una etapa futura del Club.':'A future chapter of the Club.',
    'Cerrar Club':'Close Club','Un lugar para ti.':'A place for you.','Prueba cómo sería unirte al Club. Usa datos de ejemplo; este registro se guarda solo en este equipo.':'Try joining the Club. Use sample details; this registration is saved only on this computer.',
    'Nombre':'Name','Teléfono':'Phone','Crear membresía de prueba ↗':'Create demo membership ↗','Sin emails, SMS ni pases de Wallet. No es una inscripción real.':'No email, SMS or Wallet pass is sent. This is a demo registration.',
    'Nivel Member · Puntos y beneficios por definir.':'Member tier · Points and benefits to be defined.','Membresía simulada. Wallet permanece en pausa.':'Demo membership. Wallet remains on hold.',
    'Seguir explorando ↗':'Keep exploring ↗','Guardando tu registro…':'Saving your registration…','Founding Member · Edición de prueba':'Founding Member · Demo edition','Membresía de prueba':'Demo membership',
    'No se pudo completar el registro local. Vuelve a intentar.':'We could not complete local registration. Please try again.',
    'Escribe un nombre de 2 a 80 caracteres.':'Enter a name between 2 and 80 characters.','Escribe un email válido.':'Enter a valid email.',
    'Escribe un teléfono válido con código de país.':'Enter a valid phone number including country code.','No encontramos ese registro de prueba.':'We could not find that demo registration.',
    'Ese contacto ya tiene un registro local. Conserva el navegador donde lo creaste.':'Those details already have a local registration. Use the browser where you created it.',
    'Volver a la carta':'Back to the menu','Volver a la carta ↗':'Back to the menu ↗','EXPERIENCIA DE PRUEBA · SIN COBROS':'DEMO EXPERIENCE · NO CHARGE',
    'Preparando tu pedido…':'Loading your order…','Volver a intentar':'Try again','Abrir la experiencia local ↗':'Open the local experience ↗',
    'Tu próximo café':'Your next coffee','empieza aquí.':'starts here.','Todavía no has elegido ninguna bebida.':'You haven’t chosen any drinks yet.','Descubrir las bebidas ↗':'Discover the drinks ↗',
    '01 / TU SELECCIÓN':'01 / YOUR SELECTION','Todo a tu gusto.':'Just the way you like it.','Revisa tus bebidas. El QR aparecerá al confirmar el pedido de prueba.':'Check your drinks. Your QR will appear after test confirmation.',
    'Tus bebidas':'Your drinks','Modificar':'Edit','Importes ficticios en USD.':'Sample prices in USD.','EL SIGUIENTE MOMENTO':'THE NEXT MOMENT','Recógelo con tu QR.':'Pick it up with your QR.',
    'Confirma tu pedido.':'Confirm your order.','Consulta aquí cuando esté listo.':'Check here to see when it is ready.','Muestra el QR en el mostrador.':'Show your QR at the counter.',
    'Esta prueba no realiza cobros ni envía pedidos reales.':'This demo does not charge you or place a real order.','Confirmar pedido de prueba':'Confirm test order',
    'Confirmar y simular pago':'Confirm & simulate payment','Confirmando tu pedido…':'Confirming your order…','02 / PEDIDO CONFIRMADO':'02 / ORDER CONFIRMED',
    'Un momento para ti.':'A moment for you.','Tu pedido está listo.':'Your order is ready.','Gracias por el momento.':'Thank you for the moment.',
    'Recibimos tu pedido de prueba. Aquí verás cuando esté listo para recoger.':'We have your test order. Check here to see when it is ready for pickup.',
    'Todo listo para recoger. Acércate al mostrador y muestra tu QR.':'Ready for pickup. Come to the counter and show your QR.',
    'Tu pedido ya fue entregado. Nos vemos en el próximo café.':'Your order has been collected. See you for the next coffee.',
    'Recibido':'Received','En preparación':'Preparing','Listo':'Ready','Entregado':'Collected','Confirmado':'Confirmed','Pendiente':'Pending',
    'Estado actualizado automáticamente':'Order status updates automatically','Entrega confirmada':'Pickup confirmed','Detalles del pedido':'Order details',
    'Elegir otro café':'Choose another coffee','SANTEVANI / RETIRO':'SANTEVANI / PICKUP','Tu código de retiro.':'Your pickup code.',
    'Muestra este QR cuando recojas tu pedido.':'Show this QR when collecting your order.','Código QR para retirar tu pedido':'QR code for order pickup',
    'Guardar QR como imagen':'Save QR image','Puedes volver a esta página para consultar tu pedido.':'Return to this page to check your order.',
    'No pudimos cargar la imagen del QR. Tu pedido sigue confirmado.':'We could not load the QR image. Your order is still confirmed.','Volver a cargar QR':'Reload QR',
    'Un ritual compartido.':'A ritual we share.','Pedido entregado':'Order collected','Gracias por compartir este momento con Santevani.':'Thank you for sharing this moment with Santevani.',
    'Demo local de Santevani · Fotografías pendientes de sustituir.':'Santevani local demo · Final photography to come.',
    'Sin conexión. Conservamos tu pedido y volveremos a consultar.':'Connection lost. Your order is saved; we will check again.',
    'Perdimos la conexión. Vuelve a intentar; tu pedido no se duplicará.':'Connection lost. Try again; your order will not be duplicated.',
    'Estás viendo una vista previa del archivo. Abre la experiencia local para revisar tus bebidas y continuar.':'This is a file preview. Open the local experience to review your drinks and continue.',
    'Esta vista previa del archivo no puede cargar pedidos. Abre la experiencia local para revisar tus bebidas.':'This file preview cannot load orders. Open the local experience to review your drinks.',
    'El enlace del pedido no es válido. Vuelve a la carta para continuar.':'This order link is not valid. Return to the menu to continue.',
    'Tus bebidas cambiaron en otra pestaña. Revísalas antes de confirmar.':'Your drinks changed in another tab. Check them before confirming.',
    'No encontramos ese pedido. Puedes volver a tus bebidas.':'We could not find that order. You can return to your drinks.',
    'Pedido de prueba confirmado':'Test order confirmed','Ver mi pedido':'View my order','PAGO DE PRUEBA SIMULADO':'SIMULATED TEST CONFIRMATION',
    'Pedido confirmado.':'Order confirmed.','El siguiente momento ya es tuyo.':'The next moment is yours.','SIN COBROS · DEMO LOCAL':'NO CHARGE · LOCAL DEMO',
    'Resumen de tu pedido':'Your order summary','TU RITUAL, CONFIRMADO':'YOUR RITUAL, CONFIRMED',
    'Selecciona una bebida y una cantidad de 1 a 8.':'Choose a drink and a quantity from 1 to 8.',
    'Elige al menos una bebida de la carta.':'Choose at least one drink from the menu.','Revisa tus bebidas.':'Check your drinks.',
    'Elige entre 1 y 8 unidades de cada bebida.':'Choose between 1 and 8 of each drink.',
    'Confirma y simula el pago.':'Confirm and simulate payment.','La confirmación todavía está pendiente. Vuelve a consultar.':'Confirmation is still pending. Please check again.',
    'El registro de prueba está disponible en la experiencia local.':'Demo registration is available in the local experience.',
    'Café de especialidad para llevar · Greater Los Angeles':'Specialty coffee to go · Greater Los Angeles',
    'EDICIÓN FOUNDING':'FOUNDING EDITION','LA COLECCIÓN DE CAFÉ':'THE COFFEE COLLECTION','SANTEVANI / EVENTOS PRIVADOS':'SANTEVANI / PRIVATE EVENTS',
    'Únete para pedir primero ↗':'Join for first access ↗','Estado del pedido':'Order status','Abrir demo local ↗':'Open local demo ↗'
  };
  Object.assign(dictionary, {
    "Un ritual.": "One ritual.",
    "Algo nuestro.": "Something shared.",
    "Un espacio para quienes encuentran algo especial en el café de cada día. Déjanos tu interés y forma parte de lo que viene.": "A place for those who find something special in their daily coffee. Share your interest and be part of what comes next.",
    "Quiero formar parte": "Count me in",
    "La comunidad empieza con un mismo ritual.": "A community begins with a shared ritual.",
    "El espíritu de Santevani CLUB": "The spirit of Santevani CLUB",
    "Un café. Un momento.": "One coffee. One moment.",
    "Algo que compartimos.": "Something we share.",
    "Mantente cerca.": "Stay close.",
    "El siguiente capítulo de Santevani empieza aquí. Guarda tu interés en formar parte de la comunidad.": "The next chapter of Santevani starts here. Share your interest in joining the community.",
    "Guardar mi interés ↗": "Save my interest ↗",
    "Demo local: usa datos de ejemplo. No se envían correos ni se activa una membresía.": "Local demo: use sample details. No emails are sent and no membership is activated.",
    "Ya estás en la lista.": "You’re on the list.",
    "Tu interés en Santevani CLUB quedó guardado en esta demo.": "Your interest in Santevani CLUB has been saved in this demo.",
    "No se ha enviado ningún correo.": "No email has been sent.",
    "Guardando tu interés…": "Saving your interest…",
    "Cubierta opaca del Coffee Cart de Santevani; diseño aún no revelado": "Opaque cover over the Santevani Coffee Cart; design yet to be revealed",
    "PRÓXIMAMENTE": "COMING SOON",
    "El ritual de Santevani, en tu próximo encuentro.": "The Santevani ritual, at your next gathering.",
    "CONSULTAR MI EVENTO": "ENQUIRE ABOUT MY EVENT",
    "Consultar mi evento": "Enquire about my event",
    "Prefiero conocer la apertura ↗": "Keep me posted on the launch ↗",
    "Las consultas no confirman una reserva.": "Enquiries do not confirm a booking.",
    "Tu próximo": "Your next",
    "encuentro.": "gathering.",
    "Cuéntanos qué imaginas. O guarda tu interés para conocer la apertura del Coffee Cart.": "Tell us what you have in mind. Or leave your details to hear about the Coffee Cart launch.",
    "Me gustaría": "I would like to",
    "Consultar por un evento": "Enquire about an event",
    "Conocer la apertura": "Hear about the launch",
    "Tu evento": "Your event",
    "Tipo de evento": "Event type",
    "Celebración privada": "Private celebration",
    "Boda": "Wedding",
    "Evento de empresa": "Corporate event",
    "Otro": "Other",
    "Fecha aproximada (opcional)": "Approximate date (optional)",
    "Ciudad o zona": "City or area",
    "Invitados (opcional)": "Guests (optional)",
    "Cuéntanos un poco más (opcional)": "Tell us a little more (optional)",
    "Guardar consulta de prueba ↗": "Save test enquiry ↗",
    "Demo local: usa datos de ejemplo. No se envía un correo ni se confirma una reserva o disponibilidad.": "Local demo: use sample details. No email is sent and no booking or availability is confirmed.",
    "Consulta guardada.": "Enquiry saved.",
    "Podrás verla en el panel interno de esta demo.": "You can view it in this demo’s internal panel.",
    "Tu interés en conocer la apertura quedó guardado en esta demo.": "Your interest in the launch has been saved in this demo.",
    "No se ha enviado ningún correo ni confirmado una reserva.": "No email has been sent and no booking has been confirmed.",
    "Crear otra consulta ↗": "Create another enquiry ↗",
    "Abre la demo local para probar este formulario.": "Open the local demo to try this form.",
    "No pudimos guardar tu consulta. Vuelve a intentar.": "We could not save your enquiry. Please try again.",
    "No encontramos esa consulta local.": "We could not find that local enquiry.",
    "Ese email ya está en esta lista local. No creamos otro registro.": "That email is already on this local list. No duplicate was created.",
    "Revisa los datos del formulario.": "Check the form details.",
    "Completa el nombre, el email y la ciudad de tu evento.": "Enter your name, email and event city.",
    "Elige una consulta o una lista de interés.": "Choose an enquiry or an interest list.",
    "Revisa el tipo de evento.": "Check the event type.",
    "Revisa la fecha de tu evento.": "Check your event date.",
    "Revisa la cantidad de invitados.": "Check the number of guests.",
    "Demo local · Sin cobros, reservas ni envío de correos.": "Local demo · No charges, bookings or emails."
});
  Object.assign(dictionary,{"Descubrir Santevani CLUB ↗":"Discover Santevani CLUB ↗"});
  // ritual-1: datos del cliente, destinatarios, aviso SMS, recurrencia, Wallet y páginas legales.
  Object.assign(dictionary, {
    '¿A nombre de quién?':'Who is it for?','Tu nombre':'Your name','Teléfono':'Phone',
    'Para identificar tu pedido. Solo te escribimos si lo aceptas abajo.':'To identify your order. We only text you if you agree below.',
    'Quiero recibir un SMS de Santevani cuando mi pedido esté listo. Un mensaje por pedido. Pueden aplicarse tarifas de mensajes y datos. Responde STOP para cancelar o HELP para ayuda. No es condición para comprar.':'Text me when my Santevani order is ready. One message per order. Msg & data rates may apply. Reply STOP to cancel or HELP for help. Consent is not a condition of purchase.',
    'Términos de SMS':'SMS terms','Privacidad':'Privacy','Términos':'Terms',
    'Te avisamos por SMS si lo activas; también lo ves aquí.':'We text you if you opt in; you can also check here.',
    'Muestra el QR al recoger.':'Show your QR at pickup.',
    'Olvidar mis datos en este dispositivo':'Forget my details on this device',
    'Tus datos se borraron de este dispositivo.':'Your details were removed from this device.',
    '¿Alguna bebida es para otra persona?':'Is any drink for someone else?',
    'Escribe un nombre por bebida. Lo que dejes vacío irá a tu nombre.':'Add a name for each drink. Anything left blank goes under your name.',
    'Escribe tu nombre como quieres que te llamemos.':'Enter your name as you’d like us to call you.',
    'Escribe un teléfono de EE. UU. de 10 dígitos.':'Enter a 10-digit US phone number.',
    'Revisa tu nombre y tu teléfono.':'Check your name and phone number.',
    'Revisa para quién es cada bebida.':'Check who each drink is for.','Revisa el nombre de cada bebida.':'Check the name on each drink.',
    'Escribe tu nombre y tu teléfono para confirmar el pedido.':'Enter your name and phone number to confirm the order.',
    'Indica si quieres recibir el aviso por SMS.':'Tell us whether you want a text notice.',
    'Para':'For','Tu ritual,':'Your ritual,','Un momento para ti,':'A moment for you,','Gracias por el momento,':'Thank you for the moment,',
    ', tu pedido está listo.':', your order is ready.',
    'Pedido confirmado. El siguiente momento ya es tuyo.':'Order confirmed. The next moment is yours.',
    'Te enviamos el aviso por SMS. Muestra tu QR al recoger.':'We sent you a text. Show your QR at pickup.',
    'Todo listo. Muestra tu QR al recogerlo.':'All set. Show your QR at pickup.',
    'Recibimos tu pedido de prueba. Te avisaremos por SMS cuando esté listo; también lo verás aquí.':'We have your test order. We’ll text you when it’s ready; you’ll also see it here.',
    'Repetir este ritual':'Repeat this ritual',
    'Próximamente: guarda este código en Apple Wallet o Google Wallet y recibe el aviso en tu pantalla de bloqueo.':'Coming soon: save this code to Apple Wallet or Google Wallet and get the notice on your lock screen.',
    'Hola de nuevo,':'Welcome back,','Tu último ritual:':'Your last ritual:','Repetir mi ritual':'Repeat my ritual','No soy yo':'Not me',
    'Próximamente en Apple Wallet y Google Wallet':'Coming soon to Apple Wallet and Google Wallet',
    'Tu código de retiro, siempre a mano.':'Your pickup code, always at hand.',
    'El aviso cuando tu pedido esté listo.':'A notice when your order is ready.',
    'Tu último ritual, a un toque.':'Your last ritual, one tap away.',
    'Usaremos tus datos solo para escribirte sobre Santevani CLUB.':'We’ll only use your details to write to you about Santevani CLUB.',
    'Usaremos tus datos solo para responder tu consulta o avisarte de la apertura.':'We’ll only use your details to reply to your enquiry or tell you about the launch.',
    'Política de privacidad':'Privacy policy',
    'En preparación':'Preparing',', tu ritual se está preparando.':', your ritual is being prepared.',
    'Ya estamos preparando tu pedido. Te avisaremos por SMS cuando esté listo.':'We’re preparing your order. We’ll text you when it’s ready.',
    'Ya estamos preparando tu pedido. Aquí verás cuando esté listo.':'We’re preparing your order. You’ll see here when it’s ready.',
    'Estoy aquí':'I’m here','Tócalo al llegar al punto de recogida y avisamos al mostrador.':'Tap it when you reach the pickup point and we’ll let the counter know.',
    'Avisamos al mostrador que llegaste. Ya vamos con tu pedido.':'We told the counter you’re here. Your order is on its way.',
    'Avisamos al mostrador que llegaste. Te lo entregamos en cuanto esté listo.':'We told the counter you’re here. We’ll hand it over as soon as it’s ready.',
    'Avisamos al mostrador que llegaste.':'We told the counter you’re here.','El mostrador ya sabe que llegaste.':'The counter already knows you’re here.',
    'Este pedido ya fue entregado.':'This order was already picked up.','Este pedido fue cancelado.':'This order was cancelled.',
    'Últimos detalles.':'Final details.','¿Cuándo lo recoges?':'When will you pick it up?','Lo antes posible':'As soon as possible',
    'Elegir hora':'Choose a time','Hoy o mañana, en franjas de 15 minutos':'Today or tomorrow, in 15-minute windows',
    'Hora de recogida':'Pickup time','Calculando…':'Calculating…','¿A nombre de quién?':'Who is it for?',
    'Hoy':'Today','Mañana':'Tomorrow','hacia las':'around','completo':'full','Recogida':'Pickup',
    'No pudimos cargar los horarios.':'We couldn’t load pickup times.','Sin horarios disponibles por ahora':'No pickup times available right now',
    'Por ahora no hay horarios disponibles.':'No pickup times are available right now.',
    'Por ahora no hay horarios disponibles. Elige otra hora.':'No pickup times are available right now. Choose another time.',
    'Ese horario ya no está disponible. Elige otro.':'That time is no longer available. Choose another.',
    'Ese horario se llenó. Elige otro.':'That time just filled up. Choose another.',
    'Elige cuándo recoges tu pedido.':'Choose when you’ll pick up your order.','Elige una hora de la lista.':'Choose a time from the list.',
    'Añadir a Calendario':'Add to Calendar',
    '¿Cómo estuvo tu':'How was your','¿Cómo estuvo tu ritual?':'How was your ritual?',
    'Lo volvería a pedir':'I’d order it again','Estuvo bien':'It was fine','No me convenció':'Not for me',
    '¿Qué podríamos mejorar? (opcional)':'What could we improve? (optional)','Enviar':'Send',
    'Gracias. Lo tomamos en cuenta para tu próximo ritual.':'Thank you. We’ll keep it in mind for your next ritual.',
    'Ya recibimos tu opinión. Gracias.':'We already have your feedback. Thank you.',
    'Podrás opinar cuando recojas tu pedido.':'You can share feedback once you pick up your order.',
    'Elige una de las tres opciones.':'Choose one of the three options.','Revisa tu comentario (máximo 500 caracteres).':'Check your comment (500 characters max).',
    'Ahora no':'Not now',
    'ahora':'now',', tu ritual está listo. Muestra tu QR al recoger.':', your ritual is ready. Show your QR at pickup.',
    'Miembro':'Member','A nombre de':'Name','Pedido':'Order','Recogida':'Pickup','Listo':'Ready','Hoy · 9:30':'Today · 9:30',
    'Tu último ritual':'Your last ritual','Muestra este código al recoger':'Show this code at pickup',
    'Así se verá en tu Wallet · Vista de ejemplo':'How it will look in your Wallet · Sample view','Código QR de ejemplo':'Sample QR code',
    'Únete y guárdanos en tu Wallet':'Join and keep us in your Wallet',
    'Al unirte recibes tu pase de Santevani CLUB para Apple Wallet o Google Wallet.':'When you join, you get your Santevani CLUB pass for Apple Wallet or Google Wallet.',
    'Tu pase de Santevani CLUB, en tu Wallet':'Your Santevani CLUB pass, in your Wallet',
    'Ya eres parte de Santevani CLUB.':'You’re part of Santevani CLUB.',
    'Guarda tu pase en Wallet: tu código de retiro, el aviso cuando tu pedido esté listo y tu último ritual, siempre a mano.':'Save your pass to Wallet: your pickup code, a notice when your order is ready, and your last ritual, always at hand.',
    'Añadir a Apple Wallet':'Add to Apple Wallet','Añadir a Google Wallet':'Add to Google Wallet','Añadir el pase a Wallet':'Add the pass to Wallet',
    'Demo: no se envía ningún correo ni se genera un pase real.':'Demo: no email is sent and no real pass is created.',
    'Guarda este código en tu Wallet y recibe el aviso en tu pantalla de bloqueo.':'Save this code to your Wallet and get the notice on your lock screen.',
    'Demo: al lanzamiento, este botón añade tu pase a Apple Wallet.':'Demo: at launch, this button adds your pass to Apple Wallet.',
    'Demo: al lanzamiento, este botón añade tu pase a Google Wallet.':'Demo: at launch, this button adds your pass to Google Wallet.',
    'Un espacio para quienes encuentran algo especial en el café de cada día. Únete y lleva tu ritual contigo.':'A place for those who find something special in their daily coffee. Join and carry your ritual with you.',
    'Únete con tu nombre y tu email. Al instante recibes tu pase para Wallet.':'Join with your name and email. You get your Wallet pass right away.',
    'Unirme a Santevani CLUB ↗':'Join Santevani CLUB ↗',
    'Uniéndote a Santevani CLUB…':'Joining Santevani CLUB…',
    'Tu pase de miembro, en tu Wallet':'Your member pass, in your Wallet',
    'Solicitar acceso':'Request access',
    'Al solicitar tu acceso recibes al instante tu pase de miembro para Apple Wallet o Google Wallet.':'When you request access, you instantly get your member pass for Apple Wallet or Google Wallet.',
    'Solicita tu acceso con tu nombre y tu email. Al instante recibes tu pase de miembro.':'Request access with your name and email. You get your member pass instantly.',
    'Solicitar acceso ↗':'Request access ↗',
    'Al solicitar tu acceso aceptas recibir emails de Santevani CLUB con novedades.':'By requesting access, you agree to receive emails from Santevani CLUB with news.',
    'Te damos la bienvenida a SANTEVANI.':'Welcome to SANTEVANI.',
    'Tu número de miembro:':'Your member number:',
    'Guarda tu pase de miembro en tu Wallet.':'Save your member pass to your Wallet.',
    'Tu pase de miembro estará disponible muy pronto.':'Your member pass will be available very soon.',
    'Si ya habías solicitado tu acceso, tu pase sigue en tu Wallet.':'If you had already requested access, your pass is still in your Wallet.',
    ', tu pase de miembro ya está en tu Wallet.':', your member pass is now in your Wallet.',
    'Número':'Number',
    'Desde':'Since',
    'DIC 2026':'DEC 2026',
    'Tu código de miembro':'Your member code',
    'Solicitando tu acceso…':'Requesting your access…',
    'Ser de los primeros en conocer nuevas bebidas, eventos y lo que preparamos para los miembros.':'Be among the first to hear about new drinks, events, and what we’re preparing for members.',
    'Te escribiremos primero con nuevas bebidas, eventos y lo que preparemos para los miembros.':'We’ll write to you first about new drinks, events, and what we prepare for members.',
    'Te escribiremos por email primero con nuevas bebidas, eventos y lo que preparemos para los miembros.':'We’ll email you first about new drinks, events, and what we prepare for members.',
    'Al unirte aceptas recibir emails de Santevani CLUB con novedades. Puedes darte de baja desde cualquier correo.':'By joining, you agree to receive Santevani CLUB emails with news. You can unsubscribe from any email.',
    'Revisa tus bebidas. Tu QR aparecerá al confirmar el pago.':'Check your drinks. Your QR will appear once payment is confirmed.',
    'Total':'Total','Importes en USD.':'Prices in USD.','Paga de forma segura con Square.':'Pay securely with Square.',
    'Santevani no recibe ni guarda los datos de tu tarjeta.':'Santevani never receives or stores your card details.',
    'Ir al pago seguro':'Go to secure checkout','PAGO CONFIRMADO':'PAYMENT CONFIRMED','Santevani Specialty Coffee ·':'Santevani Specialty Coffee ·',
    'Recibimos tu pedido. Aquí verás cuando esté listo para recoger.':'We have your order. You’ll see here when it’s ready for pickup.',
    'Recibimos tu pedido. Te avisaremos por SMS cuando esté listo; también lo verás aquí.':'We have your order. We’ll text you when it’s ready; you’ll also see it here.',
    'Pide, paga y recoge con tu QR.':'Order, pay, and pick up with your QR.','PAGO SEGURO CON SQUARE':'SECURE PAYMENT WITH SQUARE',
    'Revisa las cantidades antes de continuar.':'Check quantities before continuing.','Santevani Specialty Coffee · California':'Santevani Specialty Coffee · California',
    'Te responderemos por email.':'We’ll reply by email.','Enviar consulta ↗':'Send enquiry ↗',
    'Confirmando tu pago…':'Confirming your payment…','Esperamos la confirmación de Square. No cierres esta página.':'Waiting for Square to confirm. Please keep this page open.',
    'Te llevamos al pago seguro de Square.':'Taking you to Square’s secure checkout.','Saliste del pago. Tus bebidas siguen aquí.':'You left checkout. Your drinks are still here.',
    'Tu sesión de pago venció. Vuelve a confirmar tu pedido.':'Your checkout session expired. Please confirm your order again.',
    'No pudimos abrir el pago. Vuelve a intentar en un momento.':'We couldn’t open checkout. Please try again shortly.','Tu pago aún no se confirma.':'Your payment isn’t confirmed yet.',
    'Espresso · chocolate oscuro · crema Santevani':'Espresso · dark chocolate · Santevani cream',
    'Espresso · azafrán natural · miel de azahar · leche':'Espresso · natural saffron · orange blossom honey · milk',
    'Espresso · café frío · crema Santevani':'Espresso · iced coffee · Santevani cream',
    'Dos interpretaciones de nuestro chai especiado.':'Two takes on our spiced chai.',
    'Canela · toque de cacao':'Cinnamon · a touch of cocoa','Coco · especias':'Coconut · spices',
    'Espresso · leche':'Espresso · milk','Espresso · agua':'Espresso · water','Versión':'Version','Tamaño':'Size',
    'Espresso, chocolate oscuro, leche 2 %, crema Santevani (crema, leche y vainilla), hielo. Nibs de cacao opcionales.':'Espresso, dark chocolate, 2% milk, Santevani cream (cream, milk and vanilla), ice. Optional cacao nibs.',
    'Espresso, infusión de azafrán natural, miel de azahar, leche 2 %, hielo.':'Espresso, natural saffron infusion, orange blossom honey, 2% milk, ice.',
    'Espresso, agua fría, hielo, crema Santevani (crema, leche y vainilla).':'Espresso, cold water, ice, Santevani cream (cream, milk and vanilla).',
    'Concentrado de chai especiado, leche 2 %, chocolate, canela, hielo.':'Spiced chai concentrate, 2% milk, chocolate, cinnamon, ice.',
    'Concentrado de chai especiado, leche de coco sin azúcar, leche 2 %, hielo.':'Spiced chai concentrate, unsweetened coconut milk, 2% milk, ice.',
    'Espresso, leche 2 %, hielo.':'Espresso, 2% milk, ice.','Espresso y agua.':'Espresso and water.',
    'Leche · en verificación':'Milk · being verified','Leche, coco · en verificación':'Milk, coconut · being verified',
    'Ninguno en la receta · en verificación':'None in the recipe · being verified',
    'Cancelar pedido':'Cancel order','Pedido cancelado.':'Order cancelled.','Tu pedido no se recogió.':'Your order was not picked up.',
    'Te devolvimos el importe completo. Puede tardar de 5 a 10 días hábiles en verse en tu tarjeta.':'We refunded the full amount. It can take 5 to 10 business days to show on your card.',
    'Te devolvimos el importe completo (simulado en la demo).':'We refunded the full amount (simulated in the demo).',
    'Lo guardamos hasta el cierre del día, como indican nuestros términos.':'We kept it until closing, as our terms state.',
    'Puedes cancelar con reembolso completo hasta las':'You can cancel for a full refund until','o hasta que empecemos a prepararlo.':'or until we start preparing it.',
    'Puedes cancelar con reembolso completo hasta que empecemos a prepararlo.':'You can cancel for a full refund until we start preparing it.',
    '¿Cancelar tu pedido? Te devolvemos el importe completo.':'Cancel your order? We’ll refund the full amount.',
    'Este pedido ya está cancelado.':'This order is already cancelled.','Ya empezamos a preparar tu pedido; ya no se puede cancelar.':'We’ve started preparing your order; it can no longer be cancelled.',
    'Faltan menos de 15 minutos para tu recogida; ya no se puede cancelar.':'Your pickup is less than 15 minutes away; it can no longer be cancelled.',
    'Avisar por SMS':'Send text notice','Sin aviso por SMS · consultará su comprobante':'No text notice · they will check their receipt'
  });
  const reverse = new Map(Object.entries(dictionary).map(([es,en])=>[en,es]));
  let lang='en';
  try { lang=localStorage.getItem('aurum.language')==='es'?'es':'en'; } catch {}
  function text(value) {
    const canonical=reverse.get(value)||value;
    let output=lang==='en'?(dictionary[canonical]||value):canonical;
    const rules=lang==='en'?[
      [/^Elegir (.+)$/,'Choose $1'],[/^Revisar (\d+) bebidas? elegidas?$/,(_,n)=>`Review ${n} selected ${Number(n)===1?'drink':'drinks'}`],
      [/^(\d+) bebidas elegidas\.$/,'$1 drinks selected.'],[/^Cantidad de (.+)$/,'Quantity of $1'],[/^Cantidad (\d+)$/,'Quantity $1'],
      [/^Quitar una unidad de (.+)$/,'Remove one $1'],[/^Añadir una unidad de (.+)$/,'Add one $1'],[/^Eliminar (.+) de la selección$/,'Remove $1 from selection'],
      [/^(\d+) BEBIDAS?$/,(_,n)=>`${n} ${Number(n)===1?'DRINK':'DRINKS'}`],[/^(.+) · fotografía pendiente$/,'$1 · photo placeholder'],
      [/^(.+) · RECETA ORIGINAL$/,'$1 · ORIGINAL RECIPE'],[/^(.+) · Receta original$/,'$1 · Original recipe'],
      [/^(.+) USD · importe de prueba$/,'$1 USD · sample price'],[/^FOUNDING · (\d+) DE 100 · DEMO LOCAL$/,'FOUNDING · $1 OF 100 · LOCAL DEMO']
    ]:[
      [/^Choose (.+)$/,'Elegir $1'],[/^Review (\d+) selected drinks?$/,(_,n)=>`Revisar ${n} ${Number(n)===1?'bebida elegida':'bebidas elegidas'}`],
      [/^(\d+) drinks selected\.$/,'$1 bebidas elegidas.'],[/^Quantity of (.+)$/,'Cantidad de $1'],[/^Quantity (\d+)$/,'Cantidad $1'],
      [/^Remove one (.+)$/,'Quitar una unidad de $1'],[/^Add one (.+)$/,'Añadir una unidad de $1'],[/^Remove (.+) from selection$/,'Eliminar $1 de la selección'],
      [/^(\d+) DRINKS?$/,(_,n)=>`${n} ${Number(n)===1?'BEBIDA':'BEBIDAS'}`],[/^(.+) · photo placeholder$/,'$1 · fotografía pendiente'],
      [/^(.+) · ORIGINAL RECIPE$/,'$1 · RECETA ORIGINAL'],[/^(.+) · Original recipe$/,'$1 · Receta original'],
      [/^(.+) USD · sample price$/,'$1 USD · importe de prueba'],[/^FOUNDING · (\d+) OF 100 · LOCAL DEMO$/,'FOUNDING · $1 DE 100 · DEMO LOCAL']
    ];
    for (const [pattern,replacement] of rules) if(pattern.test(output)) return output.replace(pattern,replacement);
    return output;
  }
  function translate(root=document.body) {
    if (!root || !root.isConnected || root.closest?.('[data-no-translate],script,style')) return;
    if (root.nodeType===Node.TEXT_NODE) {
      if (root.parentElement?.closest('[data-no-translate],script,style')) return;
      const original=root.nodeValue,trimmed=original.trim(),translated=text(trimmed);
      if(trimmed && translated!==trimmed) root.nodeValue=original.replace(trimmed,translated);
      return;
    }
    for (const el of [root,...root.querySelectorAll('*')]) {
      if(el.closest('[data-no-translate],script,style'))continue;
      for(const attribute of ['aria-label','aria-roledescription','placeholder','title','alt']) {
        if(!el.hasAttribute(attribute))continue;
        const old=el.getAttribute(attribute),next=text(old);if(old!==next)el.setAttribute(attribute,next);
      }
    }
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    let node;while((node=walker.nextNode()))translate(node);
  }
  function buttons() {
    document.querySelectorAll('.language-toggle').forEach(button=>{
      const label=lang==='en'?'ES':'EN';
      if(button.textContent!==label)button.textContent=label;
      const aria=lang==='en'?'Ver la página en español':'View the page in English';
      if(button.getAttribute('aria-label')!==aria)button.setAttribute('aria-label',aria);
      button.lang=lang==='en'?'es':'en';
    });
  }
  function set(next) {
    lang=next==='es'?'es':'en';
    try{localStorage.setItem('aurum.language',lang);}catch{}
    document.documentElement.lang=lang;translate();buttons();
    if(document.body.classList.contains('customer-page'))document.title=lang==='en'?'Your order · Santevani Specialty Coffee':'Tu pedido · Santevani Specialty Coffee';
    dispatchEvent(new CustomEvent('aurum:language',{detail:{lang}}));
  }
  window.AurumI18n={get lang(){return lang;},t:text,set,translate};
  document.documentElement.lang=lang;
  if(document.body.classList.contains('customer-page'))document.title=lang==='en'?'Your order · Santevani Specialty Coffee':'Tu pedido · Santevani Specialty Coffee';
  document.addEventListener('click',event=>{if(event.target.closest('.language-toggle'))set(lang==='en'?'es':'en');});
  let frame;
  new MutationObserver(records=>{
    if(frame)return;
    frame=requestAnimationFrame(()=>{frame=null;translate();buttons();});
  }).observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['aria-label','title','alt','placeholder']});
  translate();buttons();
})();
