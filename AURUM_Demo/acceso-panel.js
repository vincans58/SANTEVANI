// Entrada al mostrador en producción: configuración inicial (clave del servidor + app autenticadora),
// inicio de sesión con contraseña y código, y gestión de dispositivos con registro de accesos.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const clock = new Intl.DateTimeFormat('es-MX', {dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Los_Angeles'});
  async function call(path, body) {
    const response = await fetch('/api/' + path, body === undefined ? {} :
      {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw Object.assign(new Error(data.mensaje || 'No se pudo completar la acción.'), {status: response.status});
    return data;
  }
  const status = text => { $('access-status').textContent = text; };
  const defaultName = () => /iPad|Tablet/i.test(navigator.userAgent) ? 'iPad del mostrador' : /iPhone|Android/i.test(navigator.userAgent) ? 'Teléfono' : 'Computadora';
  function busy(form, on) { for (const el of form.querySelectorAll('button,input')) el.disabled = on; }

  function show(configured) {
    $('owner-locked').hidden = false;
    $('access-link-note').hidden = true;
    $('access-login').hidden = !configured;
    $('access-setup').hidden = configured;
    (configured ? $('access-password') : $('setup-key')).focus();
  }
  $('access-login').addEventListener('submit', async event => {
    event.preventDefault();
    const form = event.currentTarget; busy(form, true); status('Comprobando…');
    try {
      await call('mostrador/entrar', {contrasena: $('access-password').value, codigo: $('access-code').value.trim(),
                                      dispositivo: $('access-device').value.trim() || defaultName()});
      location.reload();
    } catch (failure) {
      status(failure.message); $('access-code').value = ''; $('access-code').focus();
    } finally { busy(form, false); }
  });
  $('setup-start').addEventListener('click', async () => {
    const form = $('access-setup'); busy(form, true); status('Comprobando la clave inicial…');
    try {
      const setup = await call('mostrador/preparar', {clave_inicial: $('setup-key').value});
      $('setup-qr').src = setup.qr; $('setup-secret').textContent = setup.secreto;
      $('setup-step-key').hidden = true; $('setup-step-app').hidden = false;
      $('setup-device').value = defaultName();
      status('El código QR vence en 10 minutos.'); $('setup-password').focus();
    } catch (failure) { status(failure.message); }
    finally { busy(form, false); }
  });
  $('access-setup').addEventListener('submit', async event => {
    event.preventDefault();
    if ($('setup-step-app').hidden) return $('setup-start').click();
    if ($('setup-password').value !== $('setup-password2').value) return status('Las dos contraseñas no coinciden.');
    const form = event.currentTarget; busy(form, true); status('Activando…');
    try {
      await call('mostrador/configurar', {clave_inicial: $('setup-key').value, contrasena: $('setup-password').value,
                                          codigo: $('setup-code').value.trim(), dispositivo: $('setup-device').value.trim() || defaultName()});
      location.reload();
    } catch (failure) { status(failure.message); }
    finally { busy(form, false); }
  });

  async function loadDevices() {
    const panel = $('devices-panel'); panel.hidden = false;
    try {
      const data = await call('mostrador/dispositivos');
      $('devices-count').textContent = data.dispositivos.length;
      $('devices-list').replaceChildren(...data.dispositivos.map(device => {
        const row = document.createElement('article'); row.className = 'interest-entry device-entry';
        const name = document.createElement('h3'); name.textContent = device.nombre + (device.este ? ' · este dispositivo' : '');
        const meta = document.createElement('p'); meta.className = 'interest-entry-meta';
        meta.textContent = `Desde ${clock.format(device.desde)} · último uso ${clock.format(device.ultimo_uso)}`;
        row.append(name, meta);
        if (!device.este) {
          const revoke = document.createElement('button'); revoke.type = 'button'; revoke.className = 'order-action secondary';
          revoke.textContent = `Revocar ${device.nombre}`;
          revoke.addEventListener('click', async () => {
            revoke.disabled = true;
            try { await call('mostrador/revocar', {id: device.id}); await loadDevices(); $('devices-status').textContent = 'Dispositivo revocado.'; }
            catch (failure) { $('devices-status').textContent = failure.message; revoke.disabled = false; }
          });
          row.append(revoke);
        }
        return row;
      }));
      $('devices-audit').replaceChildren(...data.registro.map(entry => {
        const item = document.createElement('li');
        item.textContent = `${clock.format(entry.fecha)} · ${entry.evento}` + (entry.dispositivo ? ` · ${entry.dispositivo}` : '') + (entry.direccion ? ` · ${entry.direccion}` : '');
        return item;
      }));
    } catch (failure) { $('devices-status').textContent = failure.message; }
  }
  $('devices-revoke-all').addEventListener('click', async () => {
    if (!confirm('Se cerrará la sesión en todos los dispositivos, incluido este. ¿Continuar?')) return;
    try { await call('mostrador/revocar', {todos: true}); location.reload(); }
    catch (failure) { $('devices-status').textContent = failure.message; }
  });
  window.AurumAcceso = {show, loadDevices, call};
})();
