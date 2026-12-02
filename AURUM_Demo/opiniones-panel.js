// Mostrador: resumen de opiniones de un toque por bebida y comentarios recientes.
(() => {
  'use strict';
  const $ = id => document.getElementById(id), inbox = $('feedback-inbox');
  if (!inbox) return;
  const labels = {volveria: 'Lo volvería a pedir', bien: 'Estuvo bien', no: 'No me convenció'};
  let enabled = false, loading = false;
  function cell(row, text, css) { const td = document.createElement('td'); td.textContent = text; if (css) td.className = css; row.append(td); }
  async function load() {
    if (!enabled || loading) return;
    loading = true;
    try {
      const response = await fetch('/api/opiniones');
      // Sin sesión del mostrador la sección no se muestra: ni siquiera su estructura.
      if (response.status === 401 || response.status === 403) { inbox.hidden = true; return; }
      if (!response.ok) throw new Error('Abre de nuevo el panel para consultar las opiniones.');
      inbox.hidden = false;
      const data = await response.json();
      $('feedback-count').textContent = data.recientes.length;
      const table = document.createElement('table'); table.className = 'feedback-table';
      table.innerHTML = '<thead><tr><th scope="col">Bebida</th><th scope="col" class="num">Volvería</th><th scope="col" class="num">Bien</th><th scope="col" class="num">No</th></tr></thead>';
      const body = document.createElement('tbody');
      for (const entry of data.resumen) {
        const row = document.createElement('tr');
        cell(row, entry.nombre); cell(row, entry.volveria, 'num'); cell(row, entry.bien, 'num'); cell(row, entry.no, 'num');
        body.append(row);
      }
      table.append(body);
      $('feedback-summary').replaceChildren(...(data.resumen.length ? [table] : []));
      $('feedback-entries').replaceChildren();
      for (const entry of data.recientes) {
        const card = document.createElement('article'); card.className = 'interest-entry';
        const meta = document.createElement('p'); meta.className = 'interest-entry-meta';
        meta.textContent = `${entry.referencia} · ${new Date(entry.fecha).toLocaleString('es-MX',{timeZone:'America/Los_Angeles'})}`;
        const title = document.createElement('h3'); title.textContent = entry.nombre || 'Cliente';
        const value = document.createElement('p'); value.className = 'feedback-entry-value'; value.textContent = labels[entry.valor];
        const drinks = document.createElement('p'); drinks.textContent = entry.bebidas;
        card.append(meta, title, value, drinks);
        if (entry.nota) { const note = document.createElement('p'); note.className = 'interest-entry-note'; note.textContent = entry.nota; card.append(note); }
        $('feedback-entries').append(card);
      }
      $('feedback-status').textContent = data.recientes.length ? 'Actualizado' : 'Todavía no hay opiniones.';
    } catch (failure) { $('feedback-status').textContent = failure.message; }
    finally { loading = false; }
  }
  inbox.addEventListener('toggle', () => { if (inbox.open) load(); });
  (async () => {
    try { enabled = (await (await fetch('/api/modo')).json()).recorrido === true; } catch {}
    if (enabled) load();
  })();
  setInterval(() => { if (inbox.open && !document.hidden) load(); }, 15000);
})();
