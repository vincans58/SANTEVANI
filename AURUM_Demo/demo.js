'use strict';

const $ = id => document.getElementById(id);
const clock = new Intl.DateTimeFormat('es', {dateStyle: 'short', timeStyle: 'medium', timeZone: 'America/Los_Angeles'});

async function api(path, data) {
  const options = data instanceof Blob
    ? {method: 'POST', body: data}
    : data === undefined ? {} : {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
    };
  let response;
  try {
    response = await fetch('/api/' + path, options);
  } catch {
    throw new Error('No se pudo conectar con el servidor local.');
  }
  if (!response.headers.get('Content-Type')?.startsWith('application/json')) {
    throw new Error('El servidor local no pudo completar la acción.');
  }
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.mensaje);
    error.status = response.status;
    throw error;
  }
  return result;
}

async function task(control, message, action) {
  control.disabled = true;
  try {
    await action();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    control.disabled = false;
  }
}

function orderTitle(order) {
  return `Pedido ${order.referencia || '#' + order.id} · ` + (order.items
    ? `${order.cantidad} ${order.cantidad === 1 ? 'bebida' : 'bebidas'}` : `${order.pickup_quantity ?? order.cantidad} × ${order.bebida}`);
}

const money = new Intl.NumberFormat('es-US', {style: 'currency', currency: 'USD'});
function refundSummary(order) {
  return [
    order.refunded && 'Reembolsado: ' + money.format(order.refunded / 100),
    order.refund_pending && 'Reembolso en trámite: ' + money.format(order.refund_pending / 100),
    order.refund_failed && 'Reembolso fallido o cancelado: ' + money.format(order.refund_failed / 100)
  ].filter(Boolean).join(' · ');
}

if ($('register')) {
  const form = $('register');
  const keyName = 'aurum.demo.draft.v1';
  const lastReceiptKey = 'aurum.stripe.last-receipt.v1';
  let stripeMode = false;
  let walkthrough = false;
  let receiptPending = false;
  let confirmationTimer;
  let draft = JSON.parse(sessionStorage.getItem(keyName) || 'null');
  function setDraft(value) {
    draft = value;
    sessionStorage.setItem(keyName, JSON.stringify(value));
    form.elements.bebida.disabled = form.elements.cantidad.disabled = Boolean(value);
    $('new-order').hidden = !value;
    form.querySelector('button').textContent = stripeMode
      ? (value ? 'Continuar con Stripe' : 'Pagar en Stripe · prueba')
      : (value ? 'Repetir registro' : walkthrough ? 'Confirmar pedido de prueba' : 'Registrar pedido simulado');
    if (value) {
      form.elements.bebida.value = value.bebida;
      form.elements.cantidad.value = value.cantidad;
    }
  }
  async function register(checkStatus = false) {
    const key = draft.clave;
    const result = await api(stripeMode
      ? (checkStatus ? 'stripe/estado' : 'stripe/iniciar') : 'registrar', draft);
    if (draft?.clave !== key) return;
    if (result.checkout) {
      location.assign(result.checkout);
      return;
    }
    if (!result.pedido) {
      $('notice').textContent = result.mensaje;
      if (!result.cerrado) {
        confirmationTimer = setTimeout(() => task(submit, $('notice'), () => register(true)), 1800);
      }
      return;
    }
    const order = result.pedido;
    const reference = order.referencia || '#' + order.id;
    $('receipt-title').textContent = `Pedido ${reference}`;
    $('receipt-state').textContent = order.estado;
    const pickupQuantity = order.pickup_quantity ?? order.cantidad;
    const readyMessage = order.estado === 'Listo'
      ? (pickupQuantity === 1 ? 'Tu bebida está lista. Muestra el QR al recoger.' : 'Tu pedido está listo. Muestra el QR al recoger.')
      : '';
    if ($('receipt-ready').textContent !== readyMessage) $('receipt-ready').textContent = readyMessage;
    $('receipt-ready').hidden = !readyMessage;
    receiptPending = order.delivered_at === null && !order.refund_blocks_pickup;
    $('receipt-detail').textContent = (stripeMode ? 'Pago de prueba confirmado · ' : walkthrough ? 'Pedido de prueba · ' : 'Registrado · ') +
      clock.format(order.created_at);
    $('receipt-item').textContent = `${order.cantidad} × ${order.bebida}`;
    $('receipt-total').textContent = result.total == null ? '' : money.format(result.total / 100);
    const pickup = order.pickup_quantity;
    $('receipt-adjustment').hidden = !pickup || pickup === order.cantidad || Boolean(order.refund_blocks_pickup);
    $('receipt-adjustment').textContent = pickup ? `Cantidad para retirar: ${pickup} de ${order.cantidad}` : '';
    const refunds = refundSummary(order);
    $('receipt-refunds').textContent = refunds;
    $('receipt-refunds').hidden = !refunds;
    $('receipt-refresh').hidden = !stripeMode;
    $('receipt-pickup').hidden = !result.qr;
    $('wallet-pass').hidden = !result.wallet;
    if (result.wallet) $('wallet-pass').href = result.wallet;
    else $('wallet-pass').removeAttribute('href');
    if (result.qr) {
      $('qr').src = result.qr;
      $('download').href = result.qr;
      $('download').download = `aurum-pedido-${order.id}.png`;
    }
    $('pickup-pass').dataset.state = order.estado;
    $('pass-reference').textContent = reference;
    $('pass-code-reference').textContent = reference;
    $('pass-state').textContent = order.estado === 'Listo' ? 'Listo para recoger'
      : order.refund_blocks_pickup ? 'Cancelado' : order.estado;
    $('pass-state-label').textContent = order.estado === 'Listo' ? 'MUESTRA ESTE CÓDIGO'
      : order.delivered_at !== null ? 'PEDIDO ENTREGADO' : 'PEDIDO RECIBIDO';
    $('pass-item').textContent = `${pickupQuantity} × ${order.bebida}`;
    $('pass-instruction').textContent = order.delivered_at !== null
      ? 'Gracias por compartir este momento con Santevani.' : 'Muestra este QR al recoger.';
    $('pass-detail-reference').textContent = reference;
    $('pass-detail-item').textContent = `${pickupQuantity} × ${order.bebida}`;
    $('pass-detail-total').textContent = result.total == null ? 'Pedido simulado' : money.format(result.total / 100);
    $('pass-detail-created').textContent = clock.format(order.created_at);
    $('pass-detail-ready').textContent = order.ready_at === null ? 'Pendiente' : clock.format(order.ready_at);
    $('pass-detail-delivered').textContent = order.delivered_at === null ? 'Pendiente' : clock.format(order.delivered_at);
    $('receipt').hidden = false;
    $('receipt').closest('.layout').classList.toggle('has-paid-receipt', stripeMode || walkthrough);
    $('notice').textContent = stripeMode || walkthrough ? '' : result.mensaje;
    if (walkthrough) {
      submit.hidden = true;
      form.querySelectorAll('label').forEach(label => { label.hidden = true; });
      dispatchEvent(new CustomEvent('aurum:receipt', {detail: {pedido: order, qr: result.qr}}));
    }
    if (stripeMode) {
      localStorage.setItem(lastReceiptKey, JSON.stringify(draft));
      submit.hidden = true;
      form.querySelectorAll('label').forEach(label => { label.hidden = true; });
      if (!order.refund_blocks_pickup && order.estado === 'Recibido' &&
          sessionStorage.getItem('aurum.seal.' + key) !== 'seen') {
        sessionStorage.setItem('aurum.seal.' + key, 'seen');
        const seal = $('aurum-seal-screen');
        seal.showModal();
        const timer = setTimeout(() => seal.close(), 3650);
        seal.addEventListener('close', () => {
          clearTimeout(timer);
          $('receipt-title').focus({preventScroll: true});
        }, {once: true});
      }
    }
  }
  const submit = form.querySelector('button');
  task(submit, $('notice'), async () => {
    const modeResponse = await fetch('/api/modo');
    const mode = modeResponse.status === 404 ? {stripe: false} : await modeResponse.json();
    stripeMode = mode.stripe;
    walkthrough = Boolean(mode.recorrido);
    if (stripeMode && !draft && !sessionStorage.getItem('aurum.stripe.new-order')) {
      draft = JSON.parse(localStorage.getItem(lastReceiptKey) || 'null');
    }
    setDraft(draft);
    if (stripeMode || walkthrough) {
      $('payment-intro').textContent = stripeMode
        ? 'Sandbox de Stripe · Usa una tarjeta de prueba. Los precios son ficticios.'
        : 'Importes y pedidos de prueba. Confirma para ver tu pase de retiro.';
      for (const option of form.elements.bebida.options) {
        const drink = option.value;
        option.value = drink;
        option.textContent = drink + ' · $' + (mode.precios[drink] / 100).toFixed(2) + ' USD';
      }
    }
    if (draft && stripeMode && new URLSearchParams(location.search).get('stripe') === 'cancelado') {
      $('notice').textContent = 'Saliste de Checkout. Puedes continuar con el mismo pedido.';
    } else if (draft) {
      await register(stripeMode);
    }
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!draft) setDraft({
      clave: crypto.randomUUID(),
      bebida: form.elements.bebida.value,
      cantidad: form.elements.cantidad.valueAsNumber
    });
    clearTimeout(confirmationTimer);
    task(submit, $('notice'), register);
  });
  $('receipt-refresh').addEventListener('click', () => {
    if (!submit.disabled) task(submit, $('notice'), () => register(true));
  });
  $('pass-details-toggle').addEventListener('click', event => {
    const showDetails = $('pass-detail-view').hidden;
    $('pass-detail-view').hidden = !showDetails;
    $('pass-front').hidden = showDetails;
    event.currentTarget.setAttribute('aria-expanded', String(showDetails));
    event.currentTarget.textContent = showDetails ? 'Volver al QR ↗' : 'Ver detalles ↗';
  });
  addEventListener('aurum:order-updated', () => {
    if (walkthrough && draft && receiptPending && !submit.disabled) {
      task(submit, $('notice'), () => register(true));
    }
  });
  setInterval(() => {
    if ((stripeMode || walkthrough) && draft && receiptPending && !document.hidden && !submit.disabled) {
      task(submit, $('notice'), () => register(stripeMode));
    }
  }, $('journey-progress') ? 1500 : 5000);
  $('new-order').addEventListener('click', () => {
    if (submit.disabled) return;
    clearTimeout(confirmationTimer);
    history.replaceState(null, '', location.pathname);
    if (stripeMode) sessionStorage.setItem('aurum.stripe.new-order', '1');
    setDraft(null);
    receiptPending = false;
    $('notice').textContent = '';
    $('receipt').hidden = true;
    $('pass-front').hidden = false;
    $('pass-detail-view').hidden = true;
    $('pass-details-toggle').setAttribute('aria-expanded', 'false');
    $('pass-details-toggle').textContent = 'Ver detalles ↗';
    $('receipt').closest('.layout').classList.remove('has-paid-receipt');
    submit.hidden = false;
    form.querySelectorAll('label').forEach(label => { label.hidden = false; });
    form.elements.bebida.focus();
    if (walkthrough) dispatchEvent(new Event('aurum:receipt-cleared'));
  });
}

if ($('orders')) {
  const scanStatus = $('scan-status');
  const queueStatus = $('queue-status');
  const scannerInput = $('scanner-input');
  const activeOrders = $('orders');
  const closedOrders = $('closed-orders');
  const refreshButton = $('refresh');
  const staffLayout = $('staff-layout');
  // Todas las horas del mostrador en hora de California, igual que las ve el cliente.
  const ZONE = 'America/Los_Angeles';
  const shortClock = new Intl.DateTimeFormat('es', {hour: '2-digit', minute: '2-digit', timeZone: ZONE});
  const dayKey = ms => new Intl.DateTimeFormat('en-CA', {timeZone: ZONE}).format(ms);
  let candidate = null;
  let stream = null;
  let counterMode = false;
  let walkthrough = false;
  let ownerProtected = false;
  let cameraTimer;
  let lastCameraOrder = null, lastCameraToken = null;
  let reading = false;
  let lastQueue = '';
  let refreshNumber = 0;

  function elapsed(start, end) {
    if (end === null) return 'Pendiente';
    const seconds = Math.floor((end - start) / 1000);
    return `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
  }

  async function refresh() {
    const requested = ++refreshNumber;
    let orders;
    try {
      orders = await api('pedidos');
    } catch (error) {
      if (!ownerProtected || error.status !== 401) throw error;
      location.reload();
      return;
    }
    const queue = JSON.stringify(orders);
    if (requested !== refreshNumber || queue === lastQueue) return;
    lastQueue = queue;
    const expandedAdjustments = new Set(
      Array.from(activeOrders.querySelectorAll('.ticket-adjustment[open]'),
        details => details.closest('article').dataset.orderId)
    );
    activeOrders.replaceChildren();
    closedOrders.replaceChildren();
    for (const order of orders) {
      const closed = counterMode && (order.delivered_at !== null || order.refund_blocks_pickup || order.vencido);
      const article = document.createElement('article');
      article.className = 'order-ticket';
      article.dataset.orderId = order.id;
      const top = document.createElement('div');
      top.className = 'ticket-top';
      const title = document.createElement('div');
      const reference = document.createElement('p');
      reference.className = 'ticket-ref';
      reference.textContent = `Pedido ${order.referencia || '#' + order.id} · ${shortClock.format(order.created_at)}`;
      const heading = document.createElement('h3');
      const drinks = `${order.cantidad} ${order.cantidad === 1 ? 'bebida' : 'bebidas'}`;
      // Hora de recogida, lo primero que necesita ver quien prepara.
      if (order.pickup_at && !closed) {
        const when = document.createElement('p');
        when.className = 'ticket-pickup' + (order.pickup_kind === 'hora' ? ' scheduled' : '');
        const clockText = shortClock.format(order.pickup_at);
        const sameDay = dayKey(order.pickup_at) === dayKey(Date.now());
        const tomorrow = dayKey(order.pickup_at) === dayKey(Date.now() + 86400000);
        const day = sameDay ? '' : tomorrow ? 'mañana ' : `${new Intl.DateTimeFormat('es-MX', {weekday: 'short', timeZone: ZONE}).format(order.pickup_at)} `;
        when.textContent = order.pickup_kind === 'hora'
          ? `Recoge ${day}${clockText}–${shortClock.format(order.pickup_end)}`
          : `Lo antes posible · ~${day}${clockText}`;
        article.append(when);
        article.dataset.pickup = order.pickup_at;
        article.dataset.later = order.pickup_kind === 'hora' && order.pickup_at - Date.now() > 30 * 60000 && order.ready_at === null ? '1' : '';
      }
      heading.textContent = order.items ? (order.customer_name ? `${order.customer_name} · ${drinks}` : drinks)
        : `${order.pickup_quantity ?? order.cantidad} × ${order.bebida}`;
      title.append(reference, heading);
      const state = document.createElement('span');
      state.className = 'badge';
      state.dataset.state = order.delivered_at !== null ? 'delivered'
        : order.refund_blocks_pickup ? 'blocked'
        : order.ready_at !== null ? 'ready'
        : order.preparing_at != null ? 'prep' : 'new';
      state.textContent = order.estado;
      top.append(title, state);
      article.append(top);
      if (order.items) {
        const lines = document.createElement('p');
        lines.className = 'ticket-timing';
        lines.textContent = order.items.map(item=>`${item.cantidad} × ${item.nombre}` + (item.tamano ? ` ${item.tamano}` : '') +
          (Array.isArray(item.para) && item.para.length ? ` — ${item.para.join(', ')}` : '')).join('\n');
        article.append(lines);
        if (order.customer_name) {
          const contact = document.createElement('p');
          contact.className = 'ticket-contact';
          contact.textContent = order.sms_consent
            ? `${order.telefono} · Acepta aviso por SMS` + (order.notice_at ? ` · Aviso preparado ${shortClock.format(order.notice_at)}` : '')
            : `${order.telefono} · Sin aviso por SMS · consultará su comprobante`;
          article.append(contact);
        }
        if (order.arrived_at != null && order.delivered_at === null) {
          const first = String(order.customer_name || 'El cliente').split(/\s+/)[0];
          const arrived = document.createElement('p');
          arrived.className = 'ticket-arrived';
          arrived.textContent = `${first} llegó · ${shortClock.format(order.arrived_at)}`;
          article.classList.add('order-arrived');
          article.dataset.arrived = order.arrived_at;
          article.append(arrived);
        }
      }
      if (counterMode) {
        const timing = document.createElement('p');
        timing.className = 'ticket-timing';
        const stamps = [];
        if (order.ready_at !== null) {
          stamps.push(`Listo a las ${shortClock.format(order.ready_at)} · ${elapsed(order.created_at, order.ready_at)} desde el pedido`);
        }
        if (order.delivered_at !== null) {
          stamps.push(`Entrega a las ${shortClock.format(order.delivered_at)} · ${elapsed(order.created_at, order.delivered_at)} desde el pedido`);
        } else if (order.ready_at === null && order.preparing_at != null) {
          stamps.push(`Preparación desde las ${shortClock.format(order.preparing_at)}`);
        }
        timing.textContent = stamps.join('\n');
        if (timing.textContent) article.append(timing);
      } else {
        const times = document.createElement('dl');
        for (const [label, value] of [
          ['Creado', clock.format(order.created_at)],
          ['Listo', order.ready_at === null ? 'Pendiente' : clock.format(order.ready_at)],
          ['Entregado', order.delivered_at === null ? 'Pendiente' : clock.format(order.delivered_at)],
          ['Pedido → listo', elapsed(order.created_at, order.ready_at)],
          ['Pedido → entregado', elapsed(order.created_at, order.delivered_at)]
        ]) {
          const term = document.createElement('dt');
          const detail = document.createElement('dd');
          term.textContent = label;
          detail.textContent = value;
          times.append(term, detail);
        }
        article.append(times);
      }
      const ready = document.createElement('button');
      ready.className = counterMode ? 'order-action' : 'order-action secondary';
      ready.textContent = counterMode ? 'Listo' : (order.ready_at === null ? 'Marcar como Listo' : 'Repetir marcado');
      ready.setAttribute('aria-label', `Marcar como Listo · Pedido ${order.referencia || '#' + order.id}`);
      ready.addEventListener('click', () => task(ready, queueStatus, async () => {
        const result = await api('listo', {id: order.id});
        await refresh();
        queueStatus.textContent = result.mensaje;
        if (walkthrough) dispatchEvent(new Event('aurum:order-updated'));
        if (counterMode && document.activeElement === document.body) scannerInput.elements.token.focus();
      }));
      const refunds = refundSummary(order);
      if (refunds) {
        const refund = document.createElement('p');
        refund.className = 'hint ticket-note';
        refund.textContent = refunds;
        article.append(refund);
      }
      if (order.refunded && !order.refund_blocks_pickup && order.delivered_at === null && order.cantidad > 1) {
        const current = order.pickup_quantity ?? order.cantidad;
        const suggested = order.suggested_pickup_quantity;
        async function saveQuantity(quantity) {
          const result = await api('ajustar-retiro', {id: order.id, cantidad: quantity});
          clearCandidate();
          await refresh();
          queueStatus.textContent = result.mensaje;
        }
        if (suggested && suggested < current) {
          const quick = document.createElement('button');
          quick.className = 'order-action';
          quick.textContent = `Dejar ${suggested} para retirar`;
          quick.addEventListener('click', () =>
            task(quick, queueStatus, () => saveQuantity(suggested)));
          article.append(quick);
        }
        const options = document.createElement('details');
        options.className = 'ticket-adjustment';
        options.open = expandedAdjustments.has(String(order.id));
        const summary = document.createElement('summary');
        summary.textContent = 'Ajustar cantidad de retiro';
        const adjustment = document.createElement('form');
        const label = document.createElement('label');
        label.textContent = `Cantidad para retirar (original: ${order.cantidad})`;
        const input = document.createElement('input');
        input.type = 'number';
        input.required = true;
        input.min = 1;
        input.max = order.cantidad;
        input.value = current;
        const save = document.createElement('button');
        save.className = 'secondary';
        save.textContent = 'Guardar cantidad';
        label.append(input);
        adjustment.append(label, save);
        adjustment.addEventListener('submit', event => {
          event.preventDefault();
          task(save, queueStatus, () => saveQuantity(input.valueAsNumber));
        });
        options.append(summary, adjustment);
        article.append(options);
      }
      // Empezar preparación: el cliente ve «En preparación» en su comprobante.
      if (counterMode && order.items && !order.refund_blocks_pickup && order.preparing_at == null
          && order.ready_at === null && order.delivered_at === null) {
        const start = document.createElement('button');
        start.className = 'order-action secondary';
        start.textContent = 'Empezar preparación';
        start.addEventListener('click', () => task(start, queueStatus, async () => {
          const result = await api('preparar', {id: order.id});
          await refresh();
          queueStatus.textContent = result.mensaje;
        }));
        article.append(start);
      }
      if (!order.refund_blocks_pickup &&
          (!counterMode || (order.ready_at === null && order.delivered_at === null))) {
        article.append(ready);
      }
      // Aviso de pedido listo. Hoy el canal es manual: abre Mensajes con el texto escrito.
      if (order.canal_aviso && order.ready_at !== null && order.delivered_at === null && !order.refund_blocks_pickup) {
        const notify = document.createElement('button');
        notify.className = order.notice_at ? 'order-action secondary' : 'order-action';
        const first = String(order.customer_name || '').split(/\s+/)[0];
        notify.textContent = order.notice_at ? `Volver a avisar a ${first}` : `Avisar a ${first}`;
        notify.addEventListener('click', () => task(notify, queueStatus, async () => {
          const result = await api('avisar', {id: order.id});
          queueStatus.textContent = `${result.mensaje} Texto: «${result.mensaje_sms}»`;
          if (result.canal === 'manual') location.href = result.enlace;
          await refresh();
        }));
        article.append(notify);
      }
      // Bebida que sale mal: el cliente elige rehacerla (no hay que registrar nada) o el reembolso de esa bebida.
      if (counterMode && order.items && !order.cancelled_at && (order.ready_at !== null || order.delivered_at !== null)) {
        const box = document.createElement('details'); box.className = 'ticket-refund';
        const summary = document.createElement('summary'); summary.textContent = 'Problema con una bebida';
        const hint = document.createElement('p'); hint.className = 'ticket-refund-hint';
        hint.textContent = 'El cliente elige: si prefiere, rehazla (no hace falta registrar nada) o reembolsa esa bebida.';
        box.append(summary, hint);
        order.items.forEach((item, line) => {
          const left = item.cantidad - (item.reembolsadas || 0);
          const button = document.createElement('button'); button.type = 'button'; button.className = 'order-action secondary';
          button.disabled = left <= 0;
          button.textContent = left > 0 ? `Reembolsar 1 × ${item.nombre}${item.tamano ? ' ' + item.tamano : ''} ($${(item.precio / 100).toFixed(2)})`
                                        : `${item.nombre}: todas reembolsadas`;
          button.addEventListener('click', () => {
            if (!confirm(`¿Reembolsar 1 × ${item.nombre} por $${(item.precio / 100).toFixed(2)}?`)) return;
            task(button, queueStatus, async () => { const result = await api('reembolsar', {id: order.id, linea: line}); await refresh(); queueStatus.textContent = result.mensaje; });
          });
          box.append(button);
        });
        article.append(box);
      }
      if (order.refunded > 0 && order.items) {
        const refunded = document.createElement('p'); refunded.className = 'ticket-refunded';
        refunded.textContent = (order.cancelled_at ? 'Cancelado por el cliente · reembolsado ' : 'Reembolsado ') + `$${(order.refunded / 100).toFixed(2)}`;
        article.append(refunded);
      }
      if (closed) closedOrders.append(article);
      else if (counterMode) activeOrders.prepend(article);
      else activeOrders.append(article);
    }
    // Quien ya llegó va primero en la cola, en el orden en que llegó.
    // Orden de la cola: primero quien ya llegó (por hora de llegada), luego por hora de recogida.
    const rank = ticket => [ticket.classList.contains('order-arrived') ? 0 : 1,
                            Number(ticket.dataset.arrived || ticket.dataset.pickup || 0)];
    const tickets = [...activeOrders.querySelectorAll(':scope > article')]
      .sort((a, b) => { const x = rank(a), y = rank(b); return x[0] - y[0] || x[1] - y[1]; });
    activeOrders.append(...tickets);
    const scheduledList = $('scheduled-list');
    if (scheduledList) {
      scheduledList.replaceChildren(...tickets.filter(ticket => ticket.dataset.later === '1'));
      $('scheduled-count').textContent = scheduledList.childElementCount;
      $('scheduled-orders').hidden = !scheduledList.childElementCount;
    }
    $('queue-count').textContent = activeOrders.childElementCount;
    $('queue-count').hidden = false;
    $('closed-count').textContent = closedOrders.childElementCount;
    $('order-history').hidden = !closedOrders.childElementCount;
    if (!activeOrders.childElementCount) {
      const empty = document.createElement('p');
      empty.className = 'empty-queue';
      empty.textContent = walkthrough ? 'Los próximos pedidos de prueba aparecerán aquí.'
        : counterMode ? 'Los próximos pedidos pagados aparecerán aquí.' : 'Aún no hay pedidos simulados.';
      activeOrders.append(empty);
    }
  }

  function showScan(message, tone = 'neutral', detail = '') {
    scanStatus.dataset.tone = tone;
    const title = document.createElement('strong');
    title.textContent = message;
    scanStatus.replaceChildren(title);
    if (detail) {
      const description = document.createElement('span');
      description.className = 'scan-detail';
      description.textContent = detail;
      scanStatus.append(description);
    }
  }

  function clearCandidate() {
    candidate = null;
    $('candidate').hidden = true;
  }

  async function verifyPickup(path, payload, fromCamera = false) {
    if (reading || $('deliver').disabled) return;
    reading = true;
    clearCandidate();
    const controls = [$('image'), $('capture')];
    controls.forEach(control => { control.disabled = true; });
    if (!fromCamera) showScan('Leyendo QR…');
    try {
      const result = await api(path, payload);
      if (result.detectado === false) {
        lastCameraOrder = null;
        if (!fromCamera) showScan('No se pudo leer el QR.', 'error', 'Prueba con una imagen más nítida.');
        return;
      }
      if (counterMode && result.pedido) {
        if (fromCamera && lastCameraOrder === result.pedido.id) return;
        if (fromCamera) lastCameraOrder = result.pedido.id;
        const order = result.pedido;
        showScan(result.mensaje, 'success', `${orderTitle(order)} · ${shortClock.format(order.delivered_at)}`);
        await task(refreshButton, queueStatus, refresh);
        if (walkthrough) dispatchEvent(new Event('aurum:order-updated'));
      } else {
        showScan(result.mensaje);
      }
      if (result.token) {
        candidate = result.token;
        $('candidate-detail').textContent = orderTitle(result.pedido);
        $('candidate').hidden = false;
      }
    } catch (error) {
      showScan(error.message, 'error');
    } finally {
      reading = false;
      controls.forEach(control => { control.disabled = false; });
    }
  }

  // Lectura del QR en el navegador: BarcodeDetector cuando existe (Chrome, Android, Safari reciente),
  // jsQR en los demás. Solo el código viaja al servidor.
  async function decodeQR(image) {
    const bitmap = await createImageBitmap(image);
    try {
      if ('BarcodeDetector' in window) {
        try {
          const found = await new BarcodeDetector({formats: ['qr_code']}).detect(bitmap);
          if (found.length === 1) return found[0].rawValue;
          if (found.length > 1) return null;
        } catch { /* sin soporte real: se usa jsQR */ }
      }
      const scale = Math.min(1, 1400 / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(bitmap.width * scale); canvas.height = Math.round(bitmap.height * scale);
      const context = canvas.getContext('2d', {willReadFrequently: true});
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
      return window.jsQR?.(pixels.data, pixels.width, pixels.height)?.data || null;
    } finally { bitmap.close?.(); }
  }
  async function scan(image, fromCamera = false) {
    const token = await decodeQR(image).catch(() => null);
    if (!token || !/^[A-Za-z0-9_-]{24}$/.test(token)) {
      if (!fromCamera) showScan('No se pudo leer el QR.', 'error', 'Prueba con una imagen más nítida o con el lector.');
      return;
    }
    if (fromCamera && lastCameraToken === token) return;
    if (fromCamera) lastCameraToken = token;
    return verifyPickup('entrega-directa', {token}, fromCamera);
  }

  scannerInput.addEventListener('submit', async event => {
    event.preventDefault();
    if (reading) return;
    const input = scannerInput.elements.token;
    const token = input.value.trim();
    input.value = '';
    await verifyPickup('entrega-directa', {token});
    if (document.activeElement === document.body) input.focus();
  });
  if ($('demo-scan')) {
    $('demo-scan').addEventListener('click', () => task($('demo-scan'), scanStatus, async () => {
      const response = await fetch($('qr').getAttribute('src'));
      if (!response.ok) throw new Error('No se pudo leer el QR del pase.');
      await scan(await response.blob());
    }));
    addEventListener('aurum:receipt', () => {
      $('demo-scan').disabled = reading;
      if (!refreshButton.disabled) task(refreshButton, queueStatus, refresh);
    });
    addEventListener('aurum:receipt-cleared', () => {
      $('demo-scan').disabled = true;
      scanStatus.replaceChildren();
      delete scanStatus.dataset.tone;
      queueStatus.textContent = '';
      clearCandidate();
    });
  }

  refreshButton.addEventListener('click', () => task(refreshButton, queueStatus, refresh));
  $('image').addEventListener('change', event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (file) scan(file);
  });
  $('deliver').addEventListener('click', () => task($('deliver'), scanStatus, async () => {
    const result = await api('entregar', {token: candidate});
    clearCandidate();
    showScan(result.mensaje, 'success');
    await refresh();
  }));

  function stopCamera() {
    clearInterval(cameraTimer);
    lastCameraOrder = null; lastCameraToken = null;
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
    $('video').srcObject = null;
    $('video').hidden = $('capture').hidden = true;
    $('camera').textContent = 'Activar cámara';
    if (scanStatus.dataset.tone === 'neutral') scanStatus.replaceChildren();
  }
  $('camera').addEventListener('click', () => task($('camera'), scanStatus, async () => {
    if (stream) return stopCamera();
    try {
      stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: 'environment'}}, audio: false});
      $('video').srcObject = stream;
      $('video').hidden = false;
      $('capture').hidden = counterMode;
      if (counterMode) {
        showScan('Cámara activa', 'neutral', 'Acerca el QR al momento de entregar.');
        cameraTimer = setInterval(captureFrame, 850);
      }
      $('camera').textContent = 'Detener cámara';
    } catch {
      showScan('No se pudo abrir la cámara.', 'error', 'Puedes usar el lector o cargar una imagen del QR.');
    }
  }));
  function captureFrame() {
    if (reading || document.hidden || !stream) return;
    const currentStream = stream;
    const video = $('video');
    if (!video.videoWidth) {
      showScan('Iniciando cámara…');
      return;
    }
    const canvas = document.createElement('canvas');
    const scale = Math.min(1, 1600 / video.videoWidth);
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(image => { if (image && stream === currentStream) scan(image, counterMode); }, 'image/jpeg', .9);
  }
  $('capture').addEventListener('click', captureFrame);
  addEventListener('pagehide', stopCamera);
  addEventListener('hashchange', () => {
    if (new URLSearchParams(location.hash.slice(1)).has('abrir')) location.reload();
  });
  let accessMode = 'demo';
  $('owner-logout').addEventListener('click', event =>
    task(event.currentTarget, $('panel-status'), async () => {
      await api(accessMode === 'contrasena' ? 'mostrador/salir' : 'propietario/cerrar', {});
      location.reload();
    }));
  task(refreshButton, $('panel-status'), async () => {
    const ownerKey = new URLSearchParams(location.hash.slice(1)).get('abrir');
    if (ownerKey) history.replaceState(null, '', location.pathname + location.search);
    const mode = await api('modo');
    ownerProtected = Boolean(mode.propietario);
    walkthrough = Boolean(mode.recorrido);
    counterMode = mode.stripe || walkthrough;
    if (walkthrough && document.querySelector('.staff-nav')) {
      document.querySelector('.staff-nav').href = '/';
      document.querySelector('.staff-nav').textContent = 'Ver experiencia ↗';
    }
    accessMode = mode.acceso || 'demo';
    if (mode.pago === 'stripe' || mode.pago === 'square') document.querySelector('.staff-mode').textContent = 'En vivo';
    if (accessMode === 'contrasena') {
      // Producción: contraseña + código de app autenticadora, sesión propia por dispositivo.
      const session = await api('mostrador/estado');
      if (!session.autorizado) {
        window.AurumAcceso.show(session.configurado);
        $('panel-instructions').textContent = 'Acceso reservado para el propietario.';
        return;
      }
      $('staff-session').hidden = false;
      window.AurumAcceso.loadDevices();
    } else if (ownerProtected) {
      if (ownerKey) await api('propietario/abrir', {clave: ownerKey});
      const session = await api('propietario/estado');
      if (!session.autorizado) {
        $('owner-locked').hidden = false;
        $('panel-instructions').textContent = 'Acceso reservado para el propietario.';
        return;
      }
      $('staff-session').hidden = false;
    }
    staffLayout.hidden = false;
    if (counterMode) {
      scannerInput.hidden = false;
      refreshButton.hidden = true;
      $('queue').textContent = 'Pedidos activos';
      $('queue-sync').hidden = false;
      $('panel-instructions').textContent = 'Toca Listo al terminar la bebida y escanea el QR al entregarla.';
      if (document.activeElement === document.body && !matchMedia('(pointer: coarse)').matches) {
        scannerInput.elements.token.focus({preventScroll: true});
      }
    }
    await refresh();
  });
  function refreshIfIdle() {
    const focused = document.activeElement;
    if (!staffLayout.hidden && !document.hidden && !reading && !refreshButton.disabled &&
        !(activeOrders.contains(focused) && focused.matches('input, button'))) {
      task(refreshButton, queueStatus, refresh);
    }
  }
  setInterval(() => { if (counterMode) refreshIfIdle(); }, 5000);
  document.addEventListener('visibilitychange', refreshIfIdle);
}

if ($('journey-progress')) {
  function updateJourney(step) {
    $('journey-progress').querySelectorAll('[data-step]').forEach(item => {
      const number = Number(item.dataset.step);
      if (number === step) item.setAttribute('aria-current', 'step');
      else item.removeAttribute('aria-current');
      item.toggleAttribute('data-done', number < step);
    });
  }
  addEventListener('aurum:receipt', event => {
    const order = event.detail.pedido;
    updateJourney(order.delivered_at !== null ? 4 : order.ready_at !== null ? 3 : 2);
  });
  addEventListener('aurum:receipt-cleared', () => updateJourney(1));
}
