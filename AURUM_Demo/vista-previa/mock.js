// Servidor simulado de AURUM para la vista previa publicada.
// Replica las reglas de servidor.py, clientes.py, avisos.py e interes_local.py,
// guardando los datos en este navegador. No hay red ni datos compartidos entre dispositivos.
const AurumMock = (() => {
  'use strict';
  const KEY = 'aurum.preview.db.v1';
  // Copia del catálogo de experiencia_pedidos.py (menú V4). Regenerar si cambia el servidor.
  const CATALOG = {
      "mont": {
          "producto": "mont",
          "nombre": "Mont Blanc",
          "tamano": "12 oz",
          "precio": 550,
          "foto": "assets/foto-mont-blanc.jpg",
          "descripcion": "Espresso · chocolate oscuro · crema AURUM",
          "ingredientes": "Espresso, chocolate oscuro, leche 2 %, crema AURUM (crema, leche y vainilla), hielo. Nibs de cacao opcionales.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "saffron": {
          "producto": "saffron",
          "nombre": "Saffron Latte",
          "tamano": "12 oz",
          "precio": 650,
          "foto": "assets/foto-saffron-latte.jpg",
          "descripcion": "Espresso · azafrán natural · miel de azahar · leche",
          "ingredientes": "Espresso, infusión de azafrán natural, miel de azahar, leche 2 %, hielo.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "einsp": {
          "producto": "einsp",
          "nombre": "Einspanner",
          "tamano": "12 oz",
          "precio": 550,
          "foto": "assets/foto-einspanner.jpg",
          "descripcion": "Espresso · café frío · crema AURUM",
          "ingredientes": "Espresso, agua fría, hielo, crema AURUM (crema, leche y vainilla).",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "chai-mex-12": {
          "producto": "chai",
          "nombre": "Masala Chai Mexican",
          "tamano": "12 oz",
          "precio": 500,
          "foto": "assets/foto-masala-chai.jpg",
          "descripcion": "Canela · toque de cacao",
          "ingredientes": "Concentrado de chai especiado, leche 2 %, chocolate, canela, hielo.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "chai-mex-16": {
          "producto": "chai",
          "nombre": "Masala Chai Mexican",
          "tamano": "16 oz",
          "precio": 575,
          "foto": "assets/foto-masala-chai.jpg",
          "descripcion": "Canela · toque de cacao",
          "ingredientes": "Concentrado de chai especiado, leche 2 %, chocolate, canela, hielo.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "chai-coco-12": {
          "producto": "chai",
          "nombre": "Masala Chai Coconut",
          "tamano": "12 oz",
          "precio": 500,
          "foto": "assets/foto-masala-chai.jpg",
          "descripcion": "Coco · especias",
          "ingredientes": "Concentrado de chai especiado, leche de coco sin azúcar, leche 2 %, hielo.",
          "alergenos": "Leche, coco",
          "alergenos_verificados": false
      },
      "chai-coco-16": {
          "producto": "chai",
          "nombre": "Masala Chai Coconut",
          "tamano": "16 oz",
          "precio": 575,
          "foto": "assets/foto-masala-chai.jpg",
          "descripcion": "Coco · especias",
          "ingredientes": "Concentrado de chai especiado, leche de coco sin azúcar, leche 2 %, hielo.",
          "alergenos": "Leche, coco",
          "alergenos_verificados": false
      },
      "latte-12": {
          "producto": "latte",
          "nombre": "Iced Latte",
          "tamano": "12 oz",
          "precio": 475,
          "foto": "assets/foto-iced-latte.jpg",
          "descripcion": "Espresso · leche",
          "ingredientes": "Espresso, leche 2 %, hielo.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "latte-16": {
          "producto": "latte",
          "nombre": "Iced Latte",
          "tamano": "16 oz",
          "precio": 550,
          "foto": "assets/foto-iced-latte.jpg",
          "descripcion": "Espresso · leche",
          "ingredientes": "Espresso, leche 2 %, hielo.",
          "alergenos": "Leche",
          "alergenos_verificados": false
      },
      "americano": {
          "producto": "americano",
          "nombre": "Americano",
          "tamano": "12 oz",
          "precio": 375,
          "foto": "assets/foto-americano.jpg",
          "descripcion": "Espresso · agua",
          "ingredientes": "Espresso y agua.",
          "alergenos": "Ninguno en la receta",
          "alergenos_verificados": false
      }
  };
  const NAME = /^\p{L}(?:[\p{L} '’.\-])*$/u;
  const TEMPLATES = {
    es: 'AURUM: {nombre}, tu pedido {ref} te espera. Muestra tu QR al recogerlo. Responde STOP para no recibir avisos.',
    en: 'AURUM: {nombre}, your order {ref} is ready. Show your QR at pickup. Reply STOP to opt out.'
  };

  function load() {
    try { const db = JSON.parse(localStorage.getItem(KEY)); if (db && Array.isArray(db.orders)) return db; } catch {}
    return {orders: [], notices: [], interest: [], seq: {order: 0, interest: 0}};
  }
  function save(db) { localStorage.setItem(KEY, JSON.stringify(db)); }
  const now = () => Date.now();
  class InputError extends Error {}
  const reply = (status, body) => ({status, body});

  function cleanName(value, limit, message) {
    if (typeof value !== 'string') throw new InputError(message);
    const text = value.split(/\s+/).filter(Boolean).join(' ').normalize('NFC');
    if (text.length < 1 || text.length > limit || !NAME.test(text)) throw new InputError(message);
    return text;
  }
  function usPhone(value) {
    const message = 'Escribe un teléfono de EE. UU. de 10 dígitos.';
    if (typeof value !== 'string' || value.length > 25 || /[^\d\s()+.\-]/.test(value)) throw new InputError(message);
    let digits = value.replace(/\D/g, '');
    if (digits.length === 11 && digits[0] === '1') digits = digits.slice(1);
    if (!/^[2-9]\d{2}[2-9]\d{6}$/.test(digits)) throw new InputError(message);
    return '+1' + digits;
  }
  function customer(data) {
    const raw = data.cliente;
    if (!raw || typeof raw !== 'object') throw new InputError('Escribe tu nombre y tu teléfono para confirmar el pedido.');
    const nombre = cleanName(raw.nombre, 60, 'Escribe tu nombre como quieres que te llamemos.');
    const telefono = usPhone(raw.telefono);
    if (typeof raw.avisos_sms !== 'boolean') throw new InputError('Indica si quieres recibir el aviso por SMS.');
    return {nombre, telefono, avisos_sms: raw.avisos_sms, idioma: raw.idioma === 'en' ? 'en' : 'es'};
  }
  function recipients(line, quantity, buyer) {
    const names = line.para ?? [];
    if (!Array.isArray(names) || names.length > quantity) throw new InputError('Revisa para quién es cada bebida.');
    return Array.from({length: quantity}, (_, i) => {
      const value = i < names.length ? names[i] : '';
      return typeof value === 'string' && !value.trim() ? buyer : cleanName(value, 40, 'Revisa el nombre de cada bebida.');
    });
  }
  function items(data, buyer) {
    const lines = data.items;
    if (!Array.isArray(lines) || lines.length < 1 || lines.length > 10) throw new InputError('Elige al menos una bebida de la carta.');
    const seen = new Set();
    return lines.map(line => {
      if (!line || typeof line !== 'object' || !CATALOG[line.id] || seen.has(line.id)) throw new InputError('Revisa las bebidas de tu bolsa.');
      if (!Number.isInteger(line.cantidad) || line.cantidad < 1 || line.cantidad > 8) throw new InputError('Elige entre 1 y 8 unidades de cada bebida.');
      seen.add(line.id);
      return {id: line.id, cantidad: line.cantidad, para: recipients(line, line.cantidad, buyer), ...CATALOG[line.id]};
    });
  }
  const HOURS = [7 * 60, 19 * 60], SLOT = 15, LEAD = 15, CAPACITY = 8, DAYS_AHEAD = 1, ROUND = 5, ZONE = 'America/Los_Angeles';
  function laParts(ms) {
    const parts = Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone: ZONE, hourCycle: 'h23', year: 'numeric', month: '2-digit',
      day: '2-digit', hour: '2-digit', minute: '2-digit'}).formatToParts(ms).map(p => [p.type, p.value]));
    return {y: +parts.year, m: +parts.month, d: +parts.day, minutes: +parts.hour * 60 + +parts.minute};
  }
  function laTime(y, m, d, minutes) {
    // Instante UTC de una hora local de California; dos ajustes cubren el cambio de horario de verano.
    const target = Date.UTC(y, m - 1, d) + minutes * 60000;
    let guess = target;
    for (let i = 0; i < 2; i++) { const p = laParts(guess); guess -= (Date.UTC(p.y, p.m - 1, p.d) + p.minutes * 60000) - target; }
    return guess;
  }
  function scheduleOptions(db, quantity, nowMs) {
    const used = {};
    for (const o of db.orders) if (o.pickup_slot != null) used[o.pickup_slot] = (used[o.pickup_slot] || 0) + o.cantidad;
    let earliest = nowMs + LEAD * 60000; const e = laParts(earliest); earliest += ((ROUND - e.minutes % ROUND) % ROUND) * 60000;
    earliest = Math.floor(earliest / 60000) * 60000;
    const slots = []; let soonest = null; const today = laParts(nowMs);
    for (let offset = 0; offset <= DAYS_AHEAD; offset++) {
      const base = new Date(Date.UTC(today.y, today.m - 1, today.d + offset));
      for (let minute = HOURS[0]; minute + SLOT <= HOURS[1]; minute += SLOT) {
        const start = laTime(base.getUTCFullYear(), base.getUTCMonth() + 1, base.getUTCDate(), minute), end = start + SLOT * 60000;
        if (end <= earliest) continue;
        const fits = CAPACITY - (used[start] || 0) >= quantity;
        if (start >= earliest) slots.push({inicio: start, fin: end, disponible: fits});
        if (!soonest && fits) soonest = {estimado: Math.max(earliest, start), franja: start};
      }
    }
    return {zona: ZONE, franja_minutos: SLOT, pronto: soonest, franjas: slots};
  }
  function choosePickup(db, data, quantity, nowMs) {
    const request = data.recogida || {tipo: 'pronto'};
    if (!request || !['pronto', 'hora'].includes(request.tipo)) throw new InputError('Elige cuándo recoges tu pedido.');
    const current = scheduleOptions(db, quantity, nowMs);
    if (request.tipo === 'pronto') {
      if (!current.pronto) throw Object.assign(new InputError('Por ahora no hay horarios disponibles. Elige otra hora.'), {schedule: true});
      return ['pronto', current.pronto.estimado, current.pronto.estimado + 10 * 60000, current.pronto.franja];
    }
    if (!Number.isInteger(request.inicio)) throw new InputError('Elige una hora de la lista.');
    const slot = current.franjas.find(s => s.inicio === request.inicio);
    if (!slot) throw Object.assign(new InputError('Ese horario ya no está disponible. Elige otro.'), {schedule: true});
    if (!slot.disponible) throw Object.assign(new InputError('Ese horario se llenó. Elige otro.'), {schedule: true});
    return ['hora', slot.inicio, slot.fin, slot.inicio];
  }
  const masked = phone => phone ? '•••• ' + phone.slice(-4) : null;
  const formatted = phone => phone ? `(${phone.slice(2, 5)}) ${phone.slice(5, 8)}-${phone.slice(8)}` : null;
  const reference = order => 'A-' + String(order.id).padStart(4, '0');
  const firstName = name => String(name || '').trim().split(/\s+/)[0] || '';
  const CANCEL_CUTOFF = 15 * 60000;
  const isPaid = o => o.payment_state == null || ['simulado', 'pagado'].includes(o.payment_state);
  const cancelDeadline = o => o.pickup_at && o.pickup_kind === 'hora' ? o.pickup_at - CANCEL_CUTOFF : null;
  function canCancel(o, t) {
    const deadline = cancelDeadline(o);
    return isPaid(o) && !o.refund_blocks_pickup && o.cancelled_at == null && o.preparing_at == null && o.ready_at == null
      && o.delivered_at == null && (deadline == null || t < deadline);
  }
  function closingOf(ms) { const p = laParts(ms); return laTime(p.y, p.m, p.d, HOURS[1]); }
  function expired(o, t) { return o.delivered_at == null && !o.refund_blocks_pickup && o.pickup_at != null && t >= closingOf(o.pickup_at); }
  function state(o) {
    if (o.cancelled_at != null) return 'Cancelado';
    if (expired(o, now())) return 'No recogido';
    return o.delivered_at != null ? 'Entregado' : o.ready_at != null ? 'Listo' : o.preparing_at != null ? 'En preparación' : 'Recibido';
  }
  function snapshot(o, staff = false) {
    const out = {
      id: o.id, bebida: o.bebida, cantidad: o.cantidad, created_at: o.created_at, preparing_at: o.preparing_at,
      ready_at: o.ready_at, delivered_at: o.delivered_at, arrived_at: o.arrived_at, notice_at: o.notice_at,
      refunded: 0, refund_pending: 0, refund_failed: 0, refund_blocks_pickup: 0, pickup_quantity: null,
      items: o.items, total: o.total_amount, customer_name: o.customer_name, customer_language: o.customer_language,
      sms_consent: Boolean(o.sms_consent), sms_consent_at: o.sms_consent_at, referencia: reference(o), estado: state(o),
      pickup_kind: o.pickup_kind, pickup_at: o.pickup_at, pickup_end: o.pickup_end, feedback_value: o.feedback_value || null,
      cancelled_at: o.cancelled_at ?? null, puede_cancelar: canCancel(o, now()), cancelar_hasta: cancelDeadline(o), vencido: expired(o, now())
    };
    out.refunded = o.refunded || 0; out.refund_blocks_pickup = o.refund_blocks_pickup ? 1 : 0;
    if (staff) Object.assign(out, {telefono: formatted(o.customer_phone), canal_aviso: o.sms_consent ? 'manual' : null,
                                   notice_channel: o.notice_channel, _token: o.token});
    else out.telefono = masked(o.customer_phone);
    return out;
  }
  const token = () => Array.from(crypto.getRandomValues(new Uint8Array(24)), b =>
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'[b % 64]).join('');
  const uuid = value => typeof value === 'string' && /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value) ? value.toLowerCase() : null;
  const customerReply = (o, status, mensaje) => reply(status, {pedido: snapshot(o), total: o.total_amount, confirmacion: 'simulada',
                                                              qr: `/api/qr/${o.token}.png`, mensaje});

  const routes = {
    'GET /api/modo': () => reply(200, {stripe: false, recorrido: true, propietario: false,
                                       precios: {'Mont Blanc': 550, 'Espresso': 350, 'Flat White': 500}}),
    'GET /api/experiencia/catalogo': () => reply(200, CATALOG),
    'POST /api/experiencia/registrar': (db, data) => {
      const key = uuid(data.clave); if (!key) throw new InputError('Solicitud inválida.');
      const existing = db.orders.find(o => o.request_id === key);
      if (existing) return customerReply(existing, 200, 'Pedido recuperado.');
      const buyer = customer(data), lines = items(data, buyer.nombre), created = now();
      const [pickup_kind, pickup_at, pickup_end, pickup_slot] = choosePickup(db, data, lines.reduce((n, l) => n + l.cantidad, 0), created);
      const order = {
        id: ++db.seq.order, request_id: key, token: token(), created_at: created,
        bebida: lines.length === 1 ? lines[0].nombre : `${lines.length} bebidas diferentes`,
        cantidad: lines.reduce((n, l) => n + l.cantidad, 0), items: lines,
        total_amount: lines.reduce((n, l) => n + l.precio * l.cantidad, 0),
        customer_name: buyer.nombre, customer_phone: buyer.telefono, customer_language: buyer.idioma,
        sms_consent: buyer.avisos_sms ? 1 : 0, sms_consent_at: buyer.avisos_sms ? created : null,
        sms_consent_version: buyer.avisos_sms ? 'sms-aviso-v1' : null,
        preparing_at: null, ready_at: null, delivered_at: null, arrived_at: null, notice_at: null, notice_channel: null,
        pickup_kind, pickup_at, pickup_end, pickup_slot, feedback_value: null, feedback_note: null, feedback_at: null
      };
      db.orders.push(order);
      return customerReply(order, 201, 'Pedido de prueba confirmado.');
    },
    'POST /api/experiencia/estado': (db, data) => {
      const order = db.orders.find(o => o.request_id === uuid(data.clave));
      return order ? customerReply(order, 200, 'Pedido recuperado.') : reply(404, {mensaje: 'No encontramos ese pedido. Puedes volver a tu bolsa.'});
    },
    'POST /api/experiencia/llegue': (db, data) => {
      const order = db.orders.find(o => o.request_id === uuid(data.clave));
      if (!order) return reply(404, {mensaje: 'No encontramos ese pedido.'});
      if (order.delivered_at != null) return reply(409, {mensaje: 'Este pedido ya fue entregado.'});
      const first = order.arrived_at == null;
      if (first) order.arrived_at = Math.max(now(), order.created_at);
      return customerReply(order, 200, first ? 'Avisamos al mostrador que llegaste.' : 'El mostrador ya sabe que llegaste.');
    },
    'GET /api/experiencia/horarios': (db, data, url) => {
      const quantity = Math.min(Math.max(parseInt(new URL(url, 'https://aurum.local/').searchParams.get('cantidad') || '1', 10) || 1, 1), 32);
      return reply(200, scheduleOptions(db, quantity, now()));
    },
    'POST /api/experiencia/opinion': (db, data) => {
      const order = db.orders.find(o => o.request_id === uuid(data.clave));
      if (!['volveria', 'bien', 'no'].includes(data.valor)) throw new InputError('Elige una de las tres opciones.');
      const note = data.nota ?? '';
      if (typeof note !== 'string' || note.length > 500) throw new InputError('Revisa tu comentario (máximo 500 caracteres).');
      if (!order) return reply(404, {mensaje: 'No encontramos ese pedido.'});
      if (order.delivered_at == null) return reply(409, {mensaje: 'Podrás opinar cuando recojas tu pedido.'});
      let mensaje = 'Ya recibimos tu opinión. Gracias.';
      if (!order.feedback_value) { Object.assign(order, {feedback_value: data.valor, feedback_note: note.trim() || null, feedback_at: now()}); mensaje = 'Gracias. Lo tomamos en cuenta para tu próximo ritual.'; }
      return reply(200, {pedido: snapshot(order), mensaje});
    },
    'GET /api/opiniones': db => {
      const summary = {}, recent = [];
      for (const o of [...db.orders].filter(o => o.feedback_value).sort((a, b) => b.feedback_at - a.feedback_at)) {
        for (const item of o.items) {
          const entry = summary[item.id] ??= {id: item.id, nombre: item.nombre, volveria: 0, bien: 0, no: 0};
          entry[o.feedback_value]++;
        }
        recent.push({referencia: reference(o), nombre: o.customer_name, valor: o.feedback_value, nota: o.feedback_note,
                     fecha: o.feedback_at, bebidas: o.items.map(i => `${i.cantidad} × ${i.nombre}`).join(', ')});
      }
      return reply(200, {resumen: Object.values(summary).sort((a, b) => b.volveria - a.volveria || a.nombre.localeCompare(b.nombre)), recientes: recent.slice(0, 30)});
    },
    'POST /api/experiencia/cancelar': (db, data) => {
      const order = db.orders.find(o => o.request_id === uuid(data.clave));
      if (!order) return reply(404, {mensaje: 'No encontramos ese pedido.'});
      if (!canCancel(order, now())) {
        const mensaje = order.cancelled_at != null ? 'Este pedido ya está cancelado.'
          : (order.preparing_at != null || order.ready_at != null || order.delivered_at != null) ? 'Ya empezamos a preparar tu pedido; ya no se puede cancelar.'
          : 'Faltan menos de 15 minutos para tu recogida; ya no se puede cancelar.';
        return reply(409, {mensaje});
      }
      const amount = order.total_amount - (order.refunded || 0);
      Object.assign(order, {cancelled_at: now(), refunded: (order.refunded || 0) + amount, refund_blocks_pickup: 1});
      return reply(200, {pedido: snapshot(order), mensaje: `Cancelamos tu pedido. En la demo, el reembolso de $${(amount / 100).toFixed(2)} es simulado.`});
    },
    'POST /api/reembolsar': (db, data) => {
      const order = db.orders.find(o => o.id === data.id);
      if (!order || order.cancelled_at != null) return reply(409, {mensaje: 'Este pedido no admite reembolsos.'});
      const item = order.items[data.linea];
      if (!item) return reply(400, {mensaje: 'Bebida inválida.'});
      const done = item.reembolsadas || 0;
      if (done >= item.cantidad) return reply(409, {mensaje: `Ya se reembolsaron todas las unidades de ${item.nombre}.`});
      if (item.precio > order.total_amount - (order.refunded || 0)) return reply(409, {mensaje: 'El importe supera lo que queda por reembolsar.'});
      item.reembolsadas = done + 1; order.refunded = (order.refunded || 0) + item.precio;
      if (order.refunded >= order.total_amount && order.delivered_at == null) order.refund_blocks_pickup = 1;
      return reply(200, {pedido: snapshot(order, true), mensaje: `Reembolso de $${(item.precio / 100).toFixed(2)} por ${item.nombre} (simulado en la demo).`});
    },
    'GET /api/pedidos': db => reply(200, [...db.orders].sort((a, b) => b.id - a.id).map(o => snapshot(o, true))),
    'POST /api/preparar': (db, data) => {
      const order = db.orders.find(o => o.id === data.id);
      if (!order) return reply(404, {mensaje: 'Pedido desconocido.'});
      if (order.ready_at != null || order.delivered_at != null) return reply(409, {mensaje: 'La preparación ya concluyó.'});
      order.preparing_at ??= now();
      return reply(200, {pedido: snapshot(order, true), mensaje: 'Pedido en preparación.'});
    },
    'POST /api/listo': (db, data) => {
      const order = db.orders.find(o => o.id === data.id);
      if (!order) return reply(404, {mensaje: 'Pedido desconocido.'});
      if (order.ready_at == null) {
        if (order.delivered_at != null) return reply(409, {mensaje: 'La preparación ya concluyó.'});
        order.ready_at = Math.max(now(), order.preparing_at || 0, order.created_at);
      }
      return reply(200, {pedido: snapshot(order, true), mensaje: 'Pedido marcado como Listo. El estado se actualiza en la página del pedido.'});
    },
    'POST /api/entrega-directa': (db, data) => {
      const order = db.orders.find(o => o.token === data.token);
      if (!order) return reply(404, {mensaje: 'QR desconocido.'});
      if (order.delivered_at != null) return reply(200, {pedido: snapshot(order, true), mensaje: 'Este pedido ya fue entregado.'});
      if (order.refund_blocks_pickup) return reply(409, {mensaje: 'Este pedido fue cancelado.'});
      if (order.ready_at == null) return reply(409, {mensaje: 'El pedido aún no está listo.'});
      order.delivered_at = Math.max(now(), order.ready_at);
      return reply(200, {pedido: snapshot(order, true), mensaje: 'Entrega confirmada.'});
    },
    'POST /api/avisar': (db, data) => {
      const order = db.orders.find(o => o.id === data.id);
      if (!order) return reply(404, {mensaje: 'Pedido desconocido.'});
      if (order.ready_at == null || order.delivered_at != null) return reply(409, {mensaje: 'Solo se avisa cuando el pedido está listo y sin entregar.'});
      if (!order.sms_consent) return reply(409, {mensaje: 'Este cliente no aceptó avisos por SMS. Consultará su comprobante.'});
      const first = firstName(order.customer_name);
      const text = (TEMPLATES[order.customer_language] || TEMPLATES.es).replace('{nombre}', first).replace('{ref}', reference(order));
      order.notice_at = now(); order.notice_channel = 'manual';
      db.notices.push({order_id: order.id, channel: 'manual', message: text, created_at: order.notice_at});
      return reply(200, {canal: 'manual', mensaje_sms: text, segmentos: 1,
                         enlace: `sms:${order.customer_phone}?&body=` + encodeURIComponent(text),
                         mensaje: `Vista previa: en el teléfono del mostrador se abriría Mensajes para avisar a ${first}.`});
    },
    'GET /api/interes/disponible': () => reply(200, {simulado: true}),
    'POST /api/interes/registrar': (db, data) => {
      const key = uuid(data.clave); if (!key) throw new InputError('Solicitud inválida.');
      const existing = db.interest.find(r => r.request_id === key);
      if (existing) return reply(200, confirmation(existing));
      if (!['club', 'consulta', 'espera'].includes(data.tipo)) throw new InputError('Elige una consulta o una lista de interés.');
      const text = (v, max) => { if (v == null) return ''; if (typeof v !== 'string' || v.trim().length > max) throw new InputError('Revisa los datos del formulario.'); return v.trim(); };
      const nombre = text(data.nombre, 80), email = text(data.email, 254).toLowerCase();
      if (nombre.length < 2) throw new InputError('Escribe un nombre de 2 a 80 caracteres.');
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new InputError('Escribe un email válido.');
      const row = {request_id: key, tipo: data.tipo, nombre, email, evento: '', fecha: '', ciudad: '', invitados: null, nota: '', created_at: now()};
      if (data.tipo === 'consulta') {
        row.evento = text(data.evento, 40); row.fecha = text(data.fecha, 10); row.ciudad = text(data.ciudad, 120); row.nota = text(data.nota, 1000);
        if (!row.ciudad) throw new InputError('Completa el nombre, el email y la ciudad de tu evento.');
        if (data.invitados != null && !(Number.isInteger(data.invitados) && data.invitados >= 1 && data.invitados <= 100000)) throw new InputError('Revisa la cantidad de invitados.');
        row.invitados = data.invitados ?? null;
      } else if (db.interest.some(r => r.tipo === data.tipo && r.email === email)) {
        return reply(409, {mensaje: 'Ese email ya está en esta lista local. No creamos otro registro.'});
      }
      row.id = ++db.seq.interest; db.interest.push(row);
      return reply(201, confirmation(row));
    },
    'POST /api/interes/estado': (db, data) => {
      const row = db.interest.find(r => r.request_id === uuid(data.clave));
      return row ? reply(200, confirmation(row)) : reply(404, {mensaje: 'No encontramos esa consulta local.'});
    },
    'GET /api/interes': db => reply(200, [...db.interest].sort((a, b) => b.id - a.id).map(({request_id, ...r}) => r))
  };
  function confirmation(row) {
    return {referencia: (row.tipo === 'club' ? 'CLB-' : 'EVT-') + String(row.id).padStart(4, '0'), tipo: row.tipo, created_at: row.created_at, simulado: true};
  }

  function handle(url, method, body) {
    const path = new URL(url, 'https://aurum.local/').pathname;
    const route = routes[`${method.toUpperCase()} ${path}`];
    if (!route) return reply(404, {mensaje: 'Acción no disponible en la vista previa.'});
    let data = {};
    if (method.toUpperCase() === 'POST') {
      try { data = JSON.parse(body || '{}'); } catch { return reply(400, {mensaje: 'Solicitud inválida.'}); }
      if (!data || typeof data !== 'object') return reply(400, {mensaje: 'Solicitud inválida.'});
    }
    const db = load();
    try { const result = route(db, data, url); save(db); return result; }
    catch (error) {
      if (error instanceof InputError) return reply(error.schedule ? 409 : 400, error.schedule ? {mensaje: error.message, horario: true} : {mensaje: error.message});
      return reply(400, {mensaje: 'Solicitud inválida.'});
    }
  }
  function tokenFromQR(path) { const m = /\/api\/qr\/([A-Za-z0-9_-]{24})\.png/.exec(path || ''); return m ? m[1] : null; }
  function calendar(key) {
    const order = load().orders.find(o => o.request_id === uuid(key));
    if (!order || !order.pickup_at) return '';
    const stamp = ms => new Date(ms).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
    const es = order.customer_language !== 'en', summary = (es ? 'Recoger tu ritual AURUM · ' : 'Pick up your AURUM ritual · ') + reference(order);
    const text = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//AURUM Specialty Coffee//Recogida//ES', 'BEGIN:VEVENT', `UID:${order.request_id}@aurum`,
      `DTSTAMP:${stamp(order.created_at)}`, `DTSTART:${stamp(order.pickup_at)}`, `DTEND:${stamp(order.pickup_end)}`, `SUMMARY:${summary}`,
      `DESCRIPTION:${es ? 'Muestra tu QR al recoger.' : 'Show your QR at pickup.'}`, 'BEGIN:VALARM', 'TRIGGER:-PT10M', 'ACTION:DISPLAY',
      `DESCRIPTION:${summary}`, 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n');
    return 'data:text/calendar;charset=utf-8,' + encodeURIComponent(text);
  }
  return {handle, tokenFromQR, calendar, reset() { localStorage.removeItem(KEY); }, CATALOG};
})();
