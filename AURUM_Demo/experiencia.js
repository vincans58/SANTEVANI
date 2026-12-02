(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const CART = 'aurum.customer.cart.v1', PENDING = 'aurum.customer.pending.v1', LAST = 'aurum.customer.last.v1';
  const money = new Intl.NumberFormat('es-US',{style:'currency',currency:'USD'});
  history.scrollRestoration = 'manual';
  const time = new Intl.DateTimeFormat('es',{dateStyle:'short',timeStyle:'short',timeZone:'America/Los_Angeles'});
  let catalog, activeKey, draft, closed = false, busy = false, reading = false, presentingSeal = false, lastLines = '';
  const t=value=>window.AurumI18n?.t(value)||value;
  function read(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } }
  function cartItems() {
    const cart = read(CART, {});
    return Object.keys(catalog).filter(id=>Number.isInteger(cart?.[id])&&cart[id]>=1&&cart[id]<=8)
      .map(id=>({id,cantidad:cart[id]}));
  }
  function error(message, preview = false) {
    $('customer-error-text').textContent = message;
    $('customer-error').hidden = false;
    $('customer-retry').hidden = preview;
    $('customer-open-local').hidden = !preview;
    if (preview) {
      $('customer-open-local').href = 'http://127.0.0.1:8773/experiencia.html' + location.hash;
      document.querySelector('.customer-brand').href = 'http://127.0.0.1:8773/';
      document.querySelector('.customer-header>a:last-child').href = 'http://127.0.0.1:8773/#bebidas';
    }
  }
  async function request(path, data) {
    let response;
    try {
      response = await fetch('/api/experiencia/'+path, data === undefined ? {} : {
        method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)
      });
    } catch { throw new Error('Perdimos la conexión. Vuelve a intentar; tu pedido no se duplicará.'); }
    if (!response.headers.get('Content-Type')?.startsWith('application/json')) {
      const failure = new Error('Esta vista previa del archivo no puede cargar pedidos. Abre la experiencia local para revisar tus bebidas.');
      failure.preview = true;
      throw failure;
    }
    const result = await response.json();
    if (!response.ok) throw Object.assign(new Error(result.mensaje || 'No pudimos completar la acción.'), {schedule: result.horario === true, expired: result.pago_vencido === true});
    return result;
  }
  // Hora de recogida. Siempre en hora de California, aunque el teléfono del cliente tenga otra zona.
  const ZONE = 'America/Los_Angeles';
  const locale = () => (window.AurumI18n?.lang === 'en' ? 'en-US' : 'es-MX');
  const clock = ms => new Intl.DateTimeFormat(locale(), {hour: 'numeric', minute: '2-digit', timeZone: ZONE}).format(ms);
  const dayKey = ms => new Intl.DateTimeFormat('en-CA', {timeZone: ZONE}).format(ms);
  function dayLabel(ms) {
    const today = dayKey(Date.now()), tomorrow = dayKey(Date.now() + 86400000), day = dayKey(ms);
    if (day === today) return t('Hoy');
    if (day === tomorrow) return t('Mañana');
    return new Intl.DateTimeFormat(locale(), {weekday: 'long', timeZone: ZONE}).format(ms);
  }
  let schedule = null, scheduleFor = 0;
  async function loadSchedule(quantity) {
    try {
      schedule = await request('horarios?cantidad=' + quantity);
      scheduleFor = quantity;
    } catch { schedule = null; }
    renderSchedule();
  }
  function renderSchedule() {
    const asap = $('pickup-asap'), select = $('pickup-slot'), error = $('pickup-error');
    const previous = select.value;
    select.replaceChildren();
    if (!schedule) { asap.textContent = t('No pudimos cargar los horarios.'); return; }
    const soonest = schedule.pronto;
    asap.textContent = soonest ? `${dayLabel(soonest.estimado)}, ${t('hacia las')} ${clock(soonest.estimado)}` : t('Sin horarios disponibles por ahora');
    const groups = new Map();
    for (const slot of schedule.franjas) {
      const label = dayLabel(slot.inicio);
      if (!groups.has(label)) { const group = document.createElement('optgroup'); group.label = label; groups.set(label, group); select.append(group); }
      const option = document.createElement('option');
      option.value = slot.inicio; option.disabled = !slot.disponible;
      option.textContent = `${clock(slot.inicio)} – ${clock(slot.fin)}` + (slot.disponible ? '' : ` · ${t('completo')}`);
      groups.get(label).append(option);
    }
    const firstFree = schedule.franjas.find(slot => slot.disponible);
    if (previous && schedule.franjas.some(slot => String(slot.inicio) === previous && slot.disponible)) select.value = previous;
    else if (firstFree) select.value = String(firstFree.inicio);
    const pickHour = document.querySelector('input[name=recogida][value=hora]');
    pickHour.disabled = !firstFree;
    document.querySelector('input[name=recogida][value=pronto]').disabled = !soonest;
    if (!soonest && firstFree) pickHour.checked = true;
    toggleSlot();
    // Fuera de horario: se avisa antes de confirmar y se dice para cuándo quedaría el pedido.
    const closedNote = $('pickup-closed');
    closedNote.hidden = schedule.abierto !== false || !soonest;
    if (!closedNote.hidden) closedNote.textContent = `${t('Ahora estamos cerrados. Tu pedido quedaría para')} ${dayLabel(soonest.estimado).toLowerCase()}, ${t('hacia las')} ${clock(soonest.estimado)}`.replace(/\.?$/, '.');
    error.hidden = Boolean(soonest || firstFree);
    if (!soonest && !firstFree) error.textContent = t('Por ahora no hay horarios disponibles.');
  }
  function toggleSlot() {
    const chooseHour = document.querySelector('input[name=recogida][value=hora]').checked;
    $('pickup-slot').hidden = !chooseHour;
    document.querySelector('.pickup-slot-label').hidden = !chooseHour;
  }
  function pickupChoice() {
    const chooseHour = document.querySelector('input[name=recogida][value=hora]').checked;
    return chooseHour ? {tipo: 'hora', inicio: Number($('pickup-slot').value)} : {tipo: 'pronto'};
  }
  function pickupText(order) {
    if (!order.pickup_at) return '';
    return order.pickup_kind === 'hora'
      ? `${t('Recogida')}: ${dayLabel(order.pickup_at)}, ${clock(order.pickup_at)} – ${clock(order.pickup_end)}`
      : `${t('Lo antes posible')}: ${dayLabel(order.pickup_at).toLowerCase()}, ${t('hacia las')} ${clock(order.pickup_at)}`;
  }
  const Cliente = window.AurumCliente;
  function named(parts) {
    // Partes de texto traducibles y el nombre propio, que nunca se traduce.
    const fragment = document.createDocumentFragment();
    for (const part of parts) {
      if (part && typeof part === 'object') {
        const span = document.createElement('span'); span.dataset.noTranslate = ''; span.textContent = part.name;
        fragment.append(span);
      } else fragment.append(document.createTextNode(part));
    }
    return fragment;
  }
  function setNamed(element, parts) {
    const key = JSON.stringify(parts);
    if (element.dataset.parts === key) return;
    element.dataset.parts = key; element.replaceChildren(named(parts));
  }
  function itemsIn(container, items, buyer) {
    container.replaceChildren();
    for (const item of items) {
      const row = document.createElement('article'); row.className = 'customer-item';
      const image = document.createElement('img'); image.src = item.foto; image.alt = ''; image.width = 58; image.height = 68;
      const detail = document.createElement('div');
      const title = document.createElement('h3'); title.textContent = item.nombre;
      const count = document.createElement('p'); count.textContent = (item.tamano ? `${item.tamano} · ` : '') + `${item.cantidad} × ${money.format(item.precio/100)} · Receta original`;
      const total = document.createElement('strong'); total.textContent = money.format(item.precio * item.cantidad/100);
      detail.append(title,count);
      if (buyer && Array.isArray(item.para) && item.para.some(name => name !== buyer)) {
        const who = document.createElement('p'); who.className = 'customer-item-for';
        who.append(document.createTextNode('Para'), document.createTextNode(' '));
        const names = document.createElement('span'); names.dataset.noTranslate = ''; names.textContent = item.para.join(' · ');
        who.append(names); detail.append(who);
      }
      row.append(image,detail,total); container.append(row);
    }
  }
  function review() {
    const lines = cartItems();
    draft = lines;
    $('customer-review').hidden = !lines.length;
    $('customer-empty').hidden = Boolean(lines.length);
    $('customer-receipt').hidden = true;
    if (!lines.length) return;
    const items = lines.map(line=>({...catalog[line.id],...line}));
    itemsIn($('review-items'),items);
    recipientFields(lines);
    fillProfile();
    const quantity = lines.reduce((sum, line) => sum + line.cantidad, 0);
    if (!schedule || scheduleFor !== quantity) loadSchedule(quantity);
    reviewTotal = items.reduce((sum,item)=>sum+item.precio*item.cantidad,0);
    $('review-total').textContent = money.format(reviewTotal/100);
    confirmLabel();
  }
  let reviewTotal = 0;
  function confirmLabel() {
    // El botón lleva el total, igual que el de añadir.
    const base = window.AURUM_LIVE ? 'Ir al pago seguro' : 'Confirmar y simular pago';
    $('customer-confirm').textContent = reviewTotal ? `${t(base)} · ${money.format(reviewTotal/100)}` : t(base);
  }
  addEventListener('aurum:live', confirmLabel);
  addEventListener('aurum:language', confirmLabel);
  function showFeedback(order, closed) {
    const box = $('customer-feedback');
    box.hidden = !closed || !order.customer_name;
    if (box.hidden) return;
    const kinds = order.items || [];
    const title = kinds.length === 1 ? ['¿Cómo estuvo tu', ' ', {name: kinds[0].nombre}, '?'] : ['¿Cómo estuvo tu ritual?'];
    setNamed($('feedback-title'), title);
    const answered = Boolean(order.feedback_value);
    box.querySelector('.feedback-options').hidden = answered || !$('feedback-note-box').hidden;
    if (answered) {
      $('feedback-note-box').hidden = true;
      $('feedback-thanks').hidden = false;
      if (!$('feedback-thanks').textContent) $('feedback-thanks').textContent = 'Gracias. Lo tomamos en cuenta para tu próximo ritual.';
    }
  }
  async function sendFeedback(value, note = '') {
    const buttons = [...document.querySelectorAll('#customer-feedback button')];
    buttons.forEach(button => { button.disabled = true; });
    try {
      const result = await request('opinion', {clave: activeKey, valor: value, nota: note});
      $('feedback-thanks').textContent = result.mensaje;
      $('feedback-note-box').hidden = true;
      receipt({...lastResult, pedido: result.pedido});
    } catch (failure) { $('feedback-thanks').hidden = false; $('feedback-thanks').textContent = failure.message; }
    finally { buttons.forEach(button => { button.disabled = false; }); }
  }
  function buyerName() { return $('customer-name').value.trim(); }
  function recipientFields(lines) {
    const saved = Cliente.recipients(), box = $('recipient-fields');
    const previous = Object.fromEntries([...box.querySelectorAll('input')].map(i=>[i.name,i.value]));
    box.replaceChildren();
    let prefilled = false;
    for (const line of lines) {
      for (let unit = 0; unit < line.cantidad; unit++) {
        const id = `para-${line.id}-${unit}`;
        const label = document.createElement('label'); label.className = 'recipient-row'; label.htmlFor = id;
        const drink = document.createElement('span'); drink.textContent = catalog[line.id].nombre + (line.cantidad > 1 ? ` · ${unit+1}` : '');
        const input = document.createElement('input'); input.id = id; input.name = id; input.maxLength = 40; input.autocomplete = 'off';
        input.dataset.drink = line.id; input.dataset.unit = unit; input.placeholder = buyerName() || t('Tu nombre');
        input.value = previous[id] ?? saved?.[line.id]?.[unit] ?? '';
        if (input.value) prefilled = true;
        label.append(drink, input); box.append(label);
      }
    }
    if (prefilled) $('customer-recipients').open = true;
  }
  function recipientsFor(id, quantity) {
    return Array.from({length: quantity}, (_, unit) => $(`para-${id}-${unit}`)?.value.trim() || '');
  }
  let profileFilled = false, shownOrder = null;
  function fillProfile() {
    const saved = Cliente.profile();
    $('customer-forget').hidden = !saved;
    if (profileFilled || !saved) return;
    profileFilled = true;
    if (!$('customer-name').value) $('customer-name').value = saved.nombre;
    if (!$('customer-phone').value) $('customer-phone').value = saved.telefono;
    $('customer-sms').checked = saved.avisos_sms;
    refreshPlaceholders();
  }
  function refreshPlaceholders() {
    for (const input of $('recipient-fields').querySelectorAll('input')) input.placeholder = buyerName() || t('Tu nombre');
  }
  function fieldError(field, message) {
    const box = $(field.id + '-error');
    box.textContent = message; box.hidden = !message;
    field.toggleAttribute('aria-invalid', Boolean(message));
  }
  function validCustomer() {
    const name = $('customer-name'), phone = $('customer-phone');
    let digits = phone.value.replace(/\D/g,''); if (digits.length === 11 && digits[0] === '1') digits = digits.slice(1);
    const nameOk = /^\p{L}[\p{L} '’.\-]{0,59}$/u.test(name.value.trim().replace(/\s+/g,' '));
    const phoneOk = /^[2-9]\d{2}[2-9]\d{6}$/.test(digits);
    fieldError(name, nameOk ? '' : t('Escribe tu nombre como quieres que te llamemos.'));
    fieldError(phone, phoneOk ? '' : t('Escribe un teléfono de EE. UU. de 10 dígitos.'));
    if (!nameOk) name.focus(); else if (!phoneOk) phone.focus();
    return nameOk && phoneOk;
  }
  let lastResult = null;
  function receipt(result) {
    lastResult = result;
    const waiting = awaitingPayment(result.pedido);
    wasAwaiting = wasAwaiting || waiting;
    document.querySelector('.customer-pickup')?.toggleAttribute('hidden', waiting);
    if (waiting) {
      $('customer-review').hidden = $('customer-empty').hidden = true;
      $('customer-receipt').hidden = false;
      delete $('customer-receipt-title').dataset.parts;
      $('customer-receipt-title').textContent = 'Confirmando tu pago…';
      $('customer-state-copy').textContent = 'Esperamos la confirmación de Square. No cierres esta página.';
      return;
    }
    const order = result.pedido;
    closed = order.delivered_at !== null;
    $('customer-review').hidden = $('customer-empty').hidden = true;
    $('customer-receipt').hidden = false;
    $('customer-order-ref').textContent = order.referencia;
    $('customer-qr-ref').textContent = order.referencia;
    $('customer-state').textContent = order.estado;
    $('customer-state').dataset.state = order.estado;
    const ready = order.ready_at !== null;
    const preparing = !ready && order.preparing_at != null;
    const cancelled = order.cancelled_at != null, expired = Boolean(order.vencido);
    const first = Cliente.firstName(order.customer_name);
    const title = !first ? [closed ? 'Gracias por el momento.' : ready ? 'Tu pedido está listo.' : 'Un momento para ti.']
      : closed ? ['Gracias por el momento,', ' ', {name: first}, '.']
      : ready ? [{name: first}, ', tu pedido está listo.']
      : preparing ? [{name: first}, ', tu ritual se está preparando.'] : ['Un momento para ti,', ' ', {name: first}, '.'];
    const description = closed ? 'Tu pedido ya fue entregado. Nos vemos en el próximo café.'
      : ready ? (order.notice_at ? 'Te enviamos el aviso por SMS. Muestra tu QR al recoger.' : 'Todo listo. Muestra tu QR al recogerlo.')
      : preparing ? (order.sms_consent ? 'Ya estamos preparando tu pedido. Te avisaremos por SMS cuando esté listo.' : 'Ya estamos preparando tu pedido. Aquí verás cuando esté listo.')
      : order.sms_consent ? 'Recibimos tu pedido de prueba. Te avisaremos por SMS cuando esté listo; también lo verás aquí.'
      : 'Recibimos tu pedido de prueba. Aquí verás cuando esté listo para recoger.';
    if (cancelled || expired) {
      // Cancelado por el cliente o no recogido: sin QR ni llegada.
      setNamed($('customer-receipt-title'), [cancelled ? 'Pedido cancelado.' : 'Tu pedido no se recogió.']);
      const note = cancelled ? (window.AURUM_LIVE ? 'Te devolvimos el importe completo. Puede tardar de 5 a 10 días hábiles en verse en tu tarjeta.' : 'Te devolvimos el importe completo (simulado en la demo).')
        : 'Lo guardamos hasta el cierre del día, como indican nuestros términos.';
      if ($('customer-state-copy').textContent !== t(note)) $('customer-state-copy').textContent = note;
      document.querySelector('.customer-pickup')?.toggleAttribute('hidden', true);
      $('customer-cancel').hidden = true; $('customer-arrival').hidden = true; $('customer-feedback').hidden = true;
      $('customer-repeat').hidden = !order.customer_name;
      shownOrder = order;
      return;
    }
    document.querySelector('.customer-pickup')?.toggleAttribute('hidden', false);
    $('customer-cancel').hidden = !order.puede_cancelar;
    if (order.puede_cancelar) {
      const note = order.cancelar_hasta ? `${t('Puedes cancelar con reembolso completo hasta las')} ${clock(order.cancelar_hasta)} ${t('o hasta que empecemos a prepararlo.')}`
        : t('Puedes cancelar con reembolso completo hasta que empecemos a prepararlo.');
      if ($('customer-cancel-note').textContent !== note) $('customer-cancel-note').textContent = note;
    }
    setNamed($('customer-receipt-title'), title);
    if ($('customer-state-copy').textContent !== t(description)) $('customer-state-copy').textContent = description;
    $('customer-repeat').hidden = !closed || !order.customer_name;
    const when = pickupText(order);
    $('customer-pickup-when').hidden = !when || closed;
    if ($('customer-pickup-when').textContent !== when) $('customer-pickup-when').textContent = when;
    $('customer-calendar').hidden = !when || closed;
    if (when) { $('customer-calendar').href = `/api/experiencia/calendario/${activeKey}.ics`; $('customer-calendar').download = `aurum-${order.referencia}.ics`; }
    showFeedback(order, closed);
    shownOrder = order;
    const step = closed ? 4 : ready ? 3 : preparing ? 2 : 1;
    // «Estoy aquí»: visible hasta la entrega; después de tocarlo confirma la hora en que avisamos.
    $('customer-arrival').hidden = closed || !order.customer_name;
    $('customer-arrived').hidden = order.arrived_at != null;
    const arrivalCopy = order.arrived_at == null ? 'Tócalo al llegar al punto de recogida y avisamos al mostrador.'
      : ready ? 'Avisamos al mostrador que llegaste. Ya vamos con tu pedido.'
      : 'Avisamos al mostrador que llegaste. Te lo entregamos en cuanto esté listo.';
    if ($('customer-arrived').dataset.confirm !== 'true' && $('customer-arrival-copy').textContent !== t(arrivalCopy)) $('customer-arrival-copy').textContent = arrivalCopy;
    for (const item of $('customer-progress').children) {
      const number = Number(item.dataset.step);
      if (number === step) item.setAttribute('aria-current','step'); else item.removeAttribute('aria-current');
      item.toggleAttribute('data-done',number < step);
    }
    const content = JSON.stringify(order.items);
    if (lastLines !== content) { itemsIn($('receipt-items'),order.items,order.customer_name); lastLines = content; }
    $('customer-total').textContent = money.format(result.total/100);
    $('customer-created').textContent = time.format(order.created_at);
    $('customer-ready').textContent = ready ? time.format(order.ready_at) : 'Pendiente';
    $('customer-delivered').textContent = closed ? time.format(order.delivered_at) : 'Pendiente';
    if ($('customer-qr').dataset.path !== result.qr) {
      $('customer-qr').dataset.path = result.qr;
      $('customer-qr').src = result.qr;
    }
    $('customer-download').href = result.qr;
    $('customer-download').download = 'SANTEVANI-'+order.referencia+'.png';
    $('customer-code').hidden = closed;
    $('customer-collected').hidden = !closed;
    $('customer-qr-title').textContent = closed ? 'Un ritual compartido.' : 'Tu código de retiro.';
    $('customer-qr-copy').hidden = closed;
    $('customer-qr-note').hidden = closed;
    document.querySelector('.customer-wallet-soon').hidden = closed;
    $('customer-sync').removeAttribute('data-offline');
    $('customer-sync').textContent = closed ? 'Entrega confirmada' : 'Estado actualizado automáticamente';
    $('customer-error').hidden = true;
  }
  let wasAwaiting = false;
  async function refresh() {
    if (!activeKey || reading || presentingSeal) return;
    const key = activeKey; reading = true;
    try {
      const result = await request('estado',{clave:key});
      if (key !== activeKey) return;
      if (wasAwaiting && !awaitingPayment(result.pedido) && result.pedido.payment_state === 'pagado') {
        // Square acaba de confirmar: ahora sí, sello, bolsa vacía y comprobante.
        wasAwaiting = false;
        const pending = read(PENDING, null) || {clave: key, items: []};
        await complete(result, {...pending, clave: key}, true);
        return;
      }
      receipt(result);
      const order = result.pedido;
      if (order.ready_at != null && order.delivered_at == null && !order.refund_blocks_pickup && !order.cancelled_at)
        await playSeal(key, order.customer_name, 'listo');
    } catch (failure) {
      $('customer-sync').dataset.offline = 'true';
      $('customer-sync').textContent = 'Sin conexión. Conservamos tu pedido y volveremos a consultar.';
      error(failure.message);
    } finally { reading = false; }
  }
  async function boot() {
    $('customer-error').hidden = true;
    $('customer-loading').hidden = false;
    try {
      if (location.protocol === 'file:') {
        error('Estás viendo una vista previa del archivo. Abre la experiencia local para revisar tus bebidas y continuar.', true);
        return;
      }
      catalog = await request('catalogo');
      const key = new URLSearchParams(location.hash.slice(1)).get('pedido');
      if (key) {
        if (!/^[0-9a-f-]{36}$/.test(key)) throw new Error('El enlace del pedido no es válido. Vuelve a la carta para continuar.');
        activeKey = key;
        await refresh();
      } else {
        activeKey = null;
        const pending = read(PENDING,null);
        const cancelled = location.hash === '#cancelado';
        if (cancelled) {
          history.replaceState(null, '', location.pathname);
          review();
          $('customer-submit-status').textContent = t('Saliste del pago. Tus bebidas siguen aquí.');
          return;
        }
        if (pending?.clave && JSON.stringify(pending.items) === JSON.stringify(cartItems())) {
          // Recuperar solo si ya existe: abrir la revisión nunca crea un pedido.
          try {
            const recovered = await request('estado',{clave:pending.clave});
            await complete(recovered,pending,false);
            return;
          } catch { /* El intento puede seguir sin confirmar. Se conserva su clave al reintentar. */ }
        }
        review();
      }
    } catch (failure) { error(failure.message, Boolean(failure.preview)); }
    finally { $('customer-loading').hidden = true; scrollTo(0,0); }
  }
  async function playSeal(key, name, kind = 'confirmado') {
    // Dos momentos con sello de lacre: al confirmar el pedido y cuando está listo para recoger.
    const ready = kind === 'listo';
    const seen = (ready ? 'aurum.order.ready.' : 'aurum.order.seal.') + key;
    const store = ready ? localStorage : sessionStorage;
    try { if(store.getItem(seen)) return; } catch {}
    const first = Cliente.firstName(name);
    if (ready) {
      setNamed($('seal-title'), first ? ['Tu ritual te espera,', ' ', {name: first}, '.'] : ['Tu ritual te espera.']);
      $('seal-sub').textContent = t('Ya puedes recogerlo. Muestra tu QR al llegar.');
    } else if (first) {
      setNamed($('seal-title'), ['Tu ritual,', ' ', {name: first}, '.']);
      $('seal-sub').textContent = 'Pedido confirmado. El siguiente momento ya es tuyo.';
    }
    $('customer-seal').querySelector('form button').textContent = t(ready ? 'Ver mi código' : 'Ver mi pedido');
    presentingSeal=true;
    const seal=$('customer-seal');
    seal.dataset.phase='pressing';
    const impression=()=>{seal.dataset.phase='imprinted';};
    seal.querySelector('.aurum-seal-stamp').addEventListener('animationend',impression,{once:true});
    try {
      const images=[...seal.querySelectorAll('img[data-src]')];
      const loading=Promise.all(images.map(img=>{img.src=img.dataset.src;return img.decode().catch(()=>{});}));
      await Promise.race([loading,new Promise(resolve=>setTimeout(resolve,1500))]);
      await new Promise(resolve=>{
        const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
        seal.addEventListener('close',()=>{clearTimeout(timer);resolve();},{once:true});
        seal.showModal();
        if(reduced)impression();
        try { store.setItem(seen,'1'); } catch {}
        const timer=setTimeout(()=>seal.close(),reduced?1200:3650);
      });
    } finally { presentingSeal=false; }
  }
  const awaitingPayment = order => order?.payment_state === 'pendiente';
  async function complete(result, pending, animate) {
    if(!result.pedido || !['simulada','square'].includes(result.confirmacion)) throw new Error(t('La confirmación todavía está pendiente. Vuelve a consultar.'));
    activeKey = pending.clave;
    history.replaceState(null,'',location.pathname+'#pedido='+activeKey);
    if (awaitingPayment(result.pedido)) { receipt(result); return; }  // el sello y el QR llegan cuando Square confirma
    localStorage.setItem(LAST,activeKey);
    if (JSON.stringify(cartItems()) === JSON.stringify(pending.items)) localStorage.setItem(CART,'{}');
    localStorage.removeItem(PENDING);
    scrollTo(0,0);
    if (result.pedido.customer_name) {
      if (pending.cliente) Cliente.saveProfile(pending.cliente);
      Cliente.saveRitual(result.pedido);
      Cliente.clearRecipients();
    }
    if(animate) await playSeal(pending.clave, result.pedido.customer_name);
    receipt(result);
    $('customer-receipt-title').focus({preventScroll:true});
  }
  $('customer-confirm').addEventListener('click',async()=>{
    if (busy) return;
    if (JSON.stringify(draft) !== JSON.stringify(cartItems())) {
      review(); $('customer-submit-status').textContent = 'Tus bebidas cambiaron en otra pestaña. Revísalas antes de confirmar.'; return;
    }
    if (!validCustomer()) { $('customer-submit-status').textContent = t('Revisa tu nombre y tu teléfono.'); return; }
    busy = true; $('customer-confirm').disabled = true;
    $('customer-submit-status').textContent = 'Confirmando tu pedido…';
    try {
      let pending = read(PENDING,null);
      if (!pending?.clave || JSON.stringify(pending.items) !== JSON.stringify(draft)) {
        pending = {clave:crypto.randomUUID(),items:draft};
      }
      pending.cliente = {nombre: buyerName(), telefono: $('customer-phone').value.trim(),
                         avisos_sms: $('customer-sms').checked, idioma: window.AurumI18n?.lang || 'es'};
      pending.para = Object.fromEntries(draft.map(line => [line.id, recipientsFor(line.id, line.cantidad)]));
      localStorage.setItem(PENDING,JSON.stringify(pending));
      pending.recogida = pickupChoice();
      const result = await request('registrar',{clave: pending.clave, cliente: pending.cliente, recogida: pending.recogida,
        items: draft.map(line => ({...line, para: pending.para[line.id]}))});
      if (result.pago_url) {
        $('customer-submit-status').textContent = t('Te llevamos al pago seguro de Square.');
        location.href = result.pago_url;
        return;
      }
      await complete(result,pending,true);
      $('customer-submit-status').textContent = '';
    } catch (failure) {
      if (failure.expired) localStorage.removeItem(PENDING);  // el siguiente intento crea un pedido nuevo
      $('customer-submit-status').textContent = failure.message;
      if (failure.schedule) {
        // La franja se llenó o venció mientras el cliente decidía: se recargan las opciones.
        $('pickup-error').textContent = failure.message; $('pickup-error').hidden = false;
        await loadSchedule(scheduleFor || 1);
      }
    }
    finally { busy = false; $('customer-confirm').disabled = false; }
  });
  $('customer-retry').addEventListener('click',boot);
  for (const radio of document.querySelectorAll('input[name=recogida]')) radio.addEventListener('change', () => { toggleSlot(); $('pickup-error').hidden = true; });
  $('pickup-slot').addEventListener('change', () => { $('pickup-error').hidden = true; });
  // Las franjas avanzan con el reloj: se recalculan cada minuto mientras se revisa el pedido.
  setInterval(() => { if (!$('customer-review').hidden && scheduleFor) loadSchedule(scheduleFor); }, 60000);
  for (const button of document.querySelectorAll('#customer-feedback .feedback-options button')) {
    button.addEventListener('click', () => {
      if (button.dataset.valor === 'no') {
        document.querySelector('#customer-feedback .feedback-options').hidden = true;
        $('feedback-note-box').hidden = false; $('feedback-note').focus();
      } else sendFeedback(button.dataset.valor);
    });
  }
  $('feedback-send').addEventListener('click', () => sendFeedback('no', $('feedback-note').value));
  $('customer-cancel-btn').addEventListener('click', async () => {
    if (!activeKey || !confirm(t('¿Cancelar tu pedido? Te devolvemos el importe completo.'))) return;
    $('customer-cancel-btn').disabled = true;
    try { const result = await request('cancelar', {clave: activeKey}); receipt({...lastResult, pedido: result.pedido}); $('customer-sync').textContent = result.mensaje; }
    catch (failure) { $('customer-cancel-note').textContent = failure.message; }
    finally { $('customer-cancel-btn').disabled = false; }
  });
  let arrivalTimer = null;
  function resetArrival() {
    const button = $('customer-arrived');
    if (button.dataset.confirm !== 'true') return;
    button.dataset.confirm = ''; button.textContent = t('Estoy aquí');
    $('customer-arrival-copy').textContent = t('Tócalo al llegar al punto de recogida y avisamos al mostrador.');
  }
  $('customer-arrived').addEventListener('click',async()=>{
    if (!activeKey) return;
    const button = $('customer-arrived');
    if (button.dataset.confirm !== 'true') {
      // Primer toque: se confirma antes de avisar al mostrador, para que nadie avise por error.
      button.dataset.confirm = 'true'; button.textContent = t('Sí, ya estoy aquí');
      $('customer-arrival-copy').textContent = t('¿Ya estás en el punto de recogida? Toca de nuevo para avisar al mostrador.');
      clearTimeout(arrivalTimer); arrivalTimer = setTimeout(resetArrival, 6000);
      return;
    }
    clearTimeout(arrivalTimer); button.dataset.confirm = ''; button.textContent = t('Estoy aquí');
    $('customer-arrived').disabled = true;
    try { receipt(await request('llegue',{clave:activeKey})); }
    catch (failure) { $('customer-arrival-copy').textContent = failure.message; }
    finally { $('customer-arrived').disabled = false; }
  });
  function clearFormStatus(){ if($('customer-submit-status').textContent===t('Revisa tu nombre y tu teléfono.')) $('customer-submit-status').textContent=''; }
  $('customer-name').addEventListener('input',()=>{refreshPlaceholders(); if($('customer-name').hasAttribute('aria-invalid')) fieldError($('customer-name'),''); clearFormStatus();});
  $('customer-phone').addEventListener('input',()=>{if($('customer-phone').hasAttribute('aria-invalid')) fieldError($('customer-phone'),''); clearFormStatus();});
  $('customer-details').addEventListener('submit',event=>{event.preventDefault(); $('customer-confirm').click();});
  $('customer-forget').addEventListener('click',()=>{
    Cliente.forget(); profileFilled = true;
    $('customer-name').value = ''; $('customer-phone').value = ''; $('customer-sms').checked = false;
    $('customer-forget').hidden = true; refreshPlaceholders();
    $('customer-submit-status').textContent = t('Tus datos se borraron de este dispositivo.');
  });
  $('customer-repeat').addEventListener('click',()=>{
    if (!shownOrder) return;
    const again = {nombre: shownOrder.customer_name, items: shownOrder.items.map(i=>({id:i.id, cantidad:i.cantidad, para:i.para||[]}))};
    if (Cliente.repeat(again)) location.href = '/experiencia.html';
  });
  // Al volver de la página de pago, el QR puede pedirse antes de que el pago quede registrado:
  // se reintenta solo unas veces antes de mostrar el aviso.
  let qrTries=0;
  $('customer-qr').addEventListener('error',()=>{
    if(qrTries<8){qrTries+=1;setTimeout(()=>{const path=$('customer-qr').dataset.path;if(path)$('customer-qr').src=path+'?reintento='+Date.now();},2500);return;}
    $('customer-qr-error').hidden=false;
  });
  $('customer-qr').addEventListener('load',()=>{qrTries=0;$('customer-qr-error').hidden=true;});
  $('customer-qr-retry').addEventListener('click',()=>{
    $('customer-qr').src=$('customer-qr').dataset.path+'?reintento='+Date.now();
  });
  addEventListener('storage',e=>{if(e.key===CART && catalog && !activeKey && !busy) review();});
  addEventListener('visibilitychange',()=>{if(!document.hidden && activeKey && !closed) refresh();});
  setInterval(()=>{if(!document.hidden && activeKey && !closed) refresh();},2000);
  boot();
})();
