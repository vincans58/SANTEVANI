// Textos según el modo del servidor. En producción (pago real con Square) se reemplazan los avisos
// de demostración por los textos de la tienda real; en la demo no cambia nada.
(() => {
  'use strict';
  const LIVE = {
    'EXPERIENCIA DE PRUEBA · SIN COBROS': '',
    'Revisa tus bebidas. El QR aparecerá al confirmar el pedido de prueba.': 'Revisa tus bebidas. Tu QR aparecerá al confirmar el pago.',
    'Total de prueba': 'Total',
    'Importes ficticios en USD.': 'Importes en USD.',
    'Confirma y simula el pago.': 'Paga de forma segura con Square.',
    'Esta prueba no realiza cobros ni envía pedidos reales.': 'Santevani no recibe ni guarda los datos de tu tarjeta.',
    'Confirmar y simular pago': 'Ir al pago seguro',
    'PAGO DE PRUEBA SIMULADO': 'PAGO CONFIRMADO',
    'SIN COBROS · DEMO LOCAL': 'PAGO CONFIRMADO',
    'Demo local de Santevani · Fotografías pendientes de sustituir.': 'Santevani Specialty Coffee ·',
    'Recibimos tu pedido de prueba. Aquí verás cuando esté listo para recoger.': 'Recibimos tu pedido. Aquí verás cuando esté listo para recoger.',
    'Recibimos tu pedido de prueba. Te avisaremos por SMS cuando esté listo; también lo verás aquí.': 'Recibimos tu pedido. Te avisaremos por SMS cuando esté listo; también lo verás aquí.',
    'Prueba el recorrido · Importes ficticios, sin cobros': 'Pide, paga y recoge con tu QR.',
    'PEDIDO DE PRUEBA · SIN COBROS': 'PAGO SEGURO CON SQUARE',
    'Revisa las cantidades antes de continuar. Esta prueba no realiza cobros.': 'Revisa las cantidades antes de continuar.',
    'Experiencia local de prueba · Sin cobros.': 'Santevani Specialty Coffee · California',
    'Demo local · Sin cobros, reservas ni envío de correos.': 'Santevani Specialty Coffee · California',
    'Demo local: usa datos de ejemplo. No se envían correos ni se activa una membresía.': '',
    'Demo local: usa datos de ejemplo. No se envía un correo ni se confirma una reserva o disponibilidad.': '',
    'Demo: no se envía ningún correo ni se genera un pase real.': '',
    'Podrás verla en el panel interno de esta demo.': 'Te responderemos por email.',
    'Guardar consulta de prueba ↗': 'Enviar consulta ↗',
    'DEMO LOCAL · IMPORTES FICTICIOS': 'PRECIOS DE MUESTRA'
  };
  // Los textos pueden estar en inglés (idioma.js traduce al cargar): se busca su forma en español
  // y el reemplazo se escribe en el idioma activo.
  const i18n = () => window.AurumI18n;
  const canonical = value => (i18n()?.es ? i18n().es(value) : value);
  const shown = value => (value && i18n()?.t ? i18n().t(value) : value);
  function apply(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const hits = [];
    while (walker.nextNode()) { const value = canonical(walker.currentNode.nodeValue.trim()); if (value in LIVE) hits.push(walker.currentNode); }
    for (const node of hits) {
      const next = shown(LIVE[canonical(node.nodeValue.trim())]);
      node.nodeValue = next;
      const holder = node.parentElement;
      if (!next && holder && !holder.textContent.trim()) holder.hidden = true;
    }
  }
  fetch('/api/modo').then(r => r.ok ? r.json() : {}).then(mode => {
    if (mode.pago !== 'square') return;
    window.AURUM_LIVE = true;
    dispatchEvent(new Event('aurum:live'));
    document.documentElement.classList.add('aurum-live');
    if (!mode.sms) {
      const consent = document.getElementById('customer-sms');
      if (consent) { consent.checked = false; consent.closest('label').hidden = true; }
      LIVE['Para identificar tu pedido. Solo te escribimos si lo aceptas abajo.'] = 'Para identificar tu pedido al recogerlo.';
      LIVE['Te avisamos por SMS si lo activas; también lo ves aquí.'] = 'Aquí verás cuando esté listo.';
    }
    apply(document.body);
    new MutationObserver(changes => {
      for (const change of changes) for (const node of change.addedNodes)
        if (node.nodeType === 1) apply(node); else if (node.nodeType === 3 && node.parentElement) apply(node.parentElement);
    }).observe(document.body, {childList: true, subtree: true, characterData: false});
  }).catch(() => {});
})();
