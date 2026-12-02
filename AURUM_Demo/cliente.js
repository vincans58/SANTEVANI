// Datos que el cliente deja guardados en su propio navegador (ver privacidad.html §5).
(() => {
  'use strict';
  const PROFILE = 'aurum.customer.profile.v1';
  const RITUAL = 'aurum.customer.ritual.v1';
  const RECIPIENTS = 'aurum.customer.recipients.v1';
  const CART = 'aurum.customer.cart.v1';
  const LAST = 'aurum.customer.last.v1';
  const COUNT = 'aurum.customer.rituals.v1';
  const DRINKS = new Set(['mont', 'saffron', 'einsp', 'chai-mex-12', 'chai-mex-16', 'chai-coco-12', 'chai-coco-16', 'latte-12', 'latte-16', 'americano']);

  function read(key) { try { return JSON.parse(localStorage.getItem(key)); } catch { return null; } }
  function write(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } }
  function text(value, max) { return typeof value === 'string' && value.trim() && value.length <= max ? value.trim() : null; }

  function profile() {
    const p = read(PROFILE);
    const nombre = text(p?.nombre, 60), telefono = text(p?.telefono, 25);
    return nombre && telefono ? {nombre, telefono, avisos_sms: p.avisos_sms === true} : null;
  }

  function ritual() {
    const r = read(RITUAL);
    if (!r || !Array.isArray(r.items) || !r.items.length) return null;
    const items = r.items.filter(i => DRINKS.has(i?.id) && Number.isInteger(i.cantidad) && i.cantidad >= 1 && i.cantidad <= 8)
      .map(i => ({id: i.id, nombre: String(i.nombre || ''), cantidad: i.cantidad,
                  para: Array.isArray(i.para) ? i.para.slice(0, i.cantidad).map(n => String(n).slice(0, 40)) : []}));
    const nombre = text(r.nombre, 60);
    return items.length && nombre ? {nombre, items} : null;
  }

  function firstName(name) { return String(name || '').trim().split(/\s+/)[0] || ''; }

  window.AurumCliente = {
    profile,
    saveProfile(value) { write(PROFILE, value); },
    ritual,
    saveRitual(order) {
      write(RITUAL, {nombre: order.customer_name, items: order.items.map(i => ({id: i.id, nombre: i.nombre, cantidad: i.cantidad, para: i.para || []}))});
      // Número de ritual: cada pedido confirmado cuenta una sola vez.
      const seen = read(COUNT), keys = Array.isArray(seen?.keys) ? seen.keys : [], id = order.request_id || order.referencia;
      if (id && !keys.includes(id)) write(COUNT, {total: (Number(seen?.total) || 0) + 1, keys: [...keys, id].slice(-50)});
    },
    rituals() { const seen = read(COUNT); return Number.isInteger(seen?.total) ? seen.total : 0; },
    // Carga el último ritual en la bolsa, con sus nombres por bebida.
    repeat(r = ritual()) {
      if (!r) return false;
      const cart = {}, names = {};
      for (const item of r.items) {
        cart[item.id] = item.cantidad;
        // Solo se conservan nombres distintos del comprador; el resto se rellena con quien pide.
        names[item.id] = item.para.map(n => (n === r.nombre ? '' : n));
      }
      return write(CART, cart) && write(RECIPIENTS, names);
    },
    recipients() { const v = read(RECIPIENTS); return v && typeof v === 'object' ? v : {}; },
    clearRecipients() { try { localStorage.removeItem(RECIPIENTS); } catch {} },
    forget() { for (const key of [PROFILE, RITUAL, RECIPIENTS, LAST, COUNT]) { try { localStorage.removeItem(key); } catch {} } },
    firstName
  };
})();
